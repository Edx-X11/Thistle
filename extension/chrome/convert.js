/* Turns a Chrome extension into one Thistle can run: opens and checks the .crx, rewrites its manifest, packs it again. */
globalThis.ChromeConvert = (() => {
  'use strict';
  const HOST = '@chrome.thistle.etworks.xyz', enc = new TextEncoder(), dec = new TextDecoder(), LIMIT = 300 << 20;
  const u16 = (b, i) => b[i] | b[i + 1] << 8, u32 = (b, i) => (u16(b, i) | u16(b, i + 2) << 16) >>> 0;
  const join = (...parts) => { const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0)); let at = 0; for (const p of parts) { out.set(p, at); at += p.length; } return out; };
  const letters = bytes => [...bytes].map(b => String.fromCharCode(97 + (b >> 4), 97 + (b & 15))).join('');
  const sha = async b => new Uint8Array(await crypto.subtle.digest('SHA-256', b));

  /** The 32-letter ID in a Chrome Web Store address, or the ID itself. */
  const idFrom = text => (String(text).match(/(?:^|[^a-z])([a-p]{32})(?![a-z])/) || [])[1] || '';
  const store = (id, kind) => `https://clients2.google.com/service/update2/crx?response=${kind}&prodversion=150.0.0.0&acceptformat=crx3&x=${encodeURIComponent(`id=${id}&uc`)}`;

  function* fields(b) { // protocol buffer fields
    let i = 0; const num = () => { let v = 0, m = 1, c; do { if (i >= b.length) throw new Error('This file is damaged.'); c = b[i++]; v += (c & 127) * m; m *= 128; } while (c & 128); return v; };
    while (i < b.length) { const k = num(), t = k % 8, n = Math.floor(k / 8); if (t === 2) { const l = num(); yield [n, b.subarray(i, i + l)]; i += l; } else if (t === 0) num(); else if (t === 5) i += 4; else if (t === 1) i += 8; else throw new Error('This file is damaged.'); }
  }
  /** Opens a .crx, checks it is signed by the key its ID is made from, and gives back the ID and the zip inside. */
  async function open(b) {
    if (u32(b, 0) === 0x04034b50) return { id: '', zip: b, signed: false };
    if (dec.decode(b.subarray(0, 4)) !== 'Cr24') throw new Error("That isn't a Chrome extension.");
    if (u32(b, 4) !== 3) throw new Error('That extension is in a format Chrome no longer uses.');
    const end = 12 + u32(b, 8), proofs = []; let data = new Uint8Array(), raw = null;
    for (const [n, v] of fields(b.subarray(12, end))) { if (n === 2) proofs.push(Object.fromEntries(fields(v))); if (n === 10000) data = v; }
    for (const [n, v] of fields(data)) if (n === 1) raw = v;
    const zip = b.subarray(end), len = new Uint8Array(4); new DataView(len.buffer).setUint32(0, data.length, true);
    const said = join(enc.encode('CRX3 SignedData\0'), len, data, zip);
    for (const p of proofs) {
      if (!raw || letters((await sha(p[1])).subarray(0, 16)) !== letters(raw)) continue;
      const key = await crypto.subtle.importKey('spki', p[1], { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
      if (await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, p[2], said)) return { id: letters(raw), zip, signed: true };
    }
    throw new Error("That extension's signature is wrong, so it may have been changed. Thistle won't install it.");
  }

  async function unzip(b) {
    let e = b.length - 22; while (e >= 0 && u32(b, e) !== 0x06054b50) e--; if (e < 0) throw new Error('This file is damaged.');
    const files = new Map(); let at = u32(b, e + 16), total = 0;
    for (let n = u16(b, e + 10); n > 0; n--) {
      if (u32(b, at) !== 0x02014b50) throw new Error('This file is damaged.');
      const how = u16(b, at + 10), size = u32(b, at + 20), full = u32(b, at + 24), nl = u16(b, at + 28), off = u32(b, at + 42), name = dec.decode(b.subarray(at + 46, at + 46 + nl)).replace(/\\/g, '/');
      at += 46 + nl + u16(b, at + 30) + u16(b, at + 32); if (name.endsWith('/')) continue;
      if (name.startsWith('/') || name.split('/').includes('..')) throw new Error('This file is damaged.');
      if ((total += full) > LIMIT) throw new Error('That extension is too big.');
      const from = off + 30 + u16(b, off + 26) + u16(b, off + 28), body = b.subarray(from, from + size);
      if (how !== 0 && how !== 8) throw new Error('This file is packed in a way Thistle can\'t open.');
      const got = how ? new Uint8Array(await new Response(new Blob([body]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()) : body.slice();
      if (got.length !== full) throw new Error('This file is damaged.'); files.set(name, got);
    }
    return files;
  }
  const TABLE = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ n >>> 1 : n >>> 1; return n >>> 0; });
  const crc = b => { let c = ~0; for (const x of b) c = TABLE[(c ^ x) & 255] ^ c >>> 8; return ~c >>> 0; };
  function zip(files) {
    const parts = [], dir = []; let at = 0;
    for (const [name, body] of files) {
      const n = enc.encode(name), h = new DataView(new ArrayBuffer(26)); h.setUint16(0, 20, true); h.setUint16(2, 0x800, true); h.setUint16(8, 0x21, true); h.setUint32(10, crc(body), true); h.setUint32(14, body.length, true); h.setUint32(18, body.length, true); h.setUint16(22, n.length, true);
      const head = new Uint8Array(h.buffer), tail = new Uint8Array(14); new DataView(tail.buffer).setUint32(10, at, true);
      parts.push(Uint8Array.of(80, 75, 3, 4), head, n, body); dir.push(Uint8Array.of(80, 75, 1, 2, 20, 0), head, tail, n); at += 30 + n.length + body.length;
    }
    const d = join(...dir), end = new DataView(new ArrayBuffer(22)); end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.size, true); end.setUint16(10, files.size, true); end.setUint32(12, d.length, true); end.setUint32(16, at, true);
    return join(...parts, d, new Uint8Array(end.buffer));
  }

  // Chrome's background workers become background pages here; these are the few things a worker has that a page doesn't
  const HELP = `(() => { const c = globalThis.chrome, b = globalThis.browser, none = async () => {};
  globalThis.importScripts ||= () => {}; globalThis.skipWaiting ||= none;
  globalThis.clients ||= { claim: none, matchAll: async () => [], openWindow: url => b.tabs.create({ url }) };
  globalThis.registration ||= { scope: b.runtime.getURL(''), active: null, showNotification: none };
  if (!c.sidePanel && b.sidebarAction) c.sidePanel = b.sidePanel = { open: () => b.sidebarAction.open(), setOptions: async o => { if (o && o.path && o.tabId === undefined) await b.sidebarAction.setPanel({ panel: b.runtime.getURL(o.path) }); }, getOptions: async () => ({ enabled: true }), setPanelBehavior: none, getPanelBehavior: async () => ({ openPanelOnActionClick: false }) };
})();
`;
  const MISSING = { offscreen: 'hidden pages', debugger: "Chrome's debugger", tabCapture: 'recording a tab', desktopCapture: 'recording the screen', gcm: "Google's push messages", instanceID: "Google's push messages", processes: "Chrome's task manager", ttsEngine: 'its own voices', fontSettings: 'font settings', documentScan: 'scanners', vpnProvider: 'ChromeOS VPNs', platformKeys: 'ChromeOS certificates', readingList: "Chrome's reading list", userScripts: '' };
  const KEYS = /^\s*(?:(?:Alt|Ctrl|Command|MacCtrl)\s*\+\s*(?:Shift\s*\+\s*)?(?:[A-Z0-9]|Comma|Period|Home|End|PageUp|PageDown|Space|Insert|Delete|Up|Down|Left|Right)|(?:(?:Alt|Ctrl|Command|MacCtrl)\s*\+\s*)?(?:Shift\s*\+\s*)?F(?:[1-9]|1[0-2])|Media(?:NextTrack|PlayPause|PrevTrack|Stop))\s*$/;
  const beside = (from, to) => { if (to.startsWith('/')) return to.slice(1); const p = from.split('/').slice(0, -1); for (const s of to.split('/')) if (s === '..') p.pop(); else if (s !== '.') p.push(s); return p.join('/'); };

  /** Rewrites the unpacked files in place. Gives back the name, version, new ID and what may not work. */
  async function convert(files, id) {
    const at = files.get('manifest.json'); if (!at) throw new Error("There's no extension in that file.");
    const text = dec.decode(at).replace(/^\uFEFF/, ''); let m;
    try { m = JSON.parse(text); } catch { try { m = JSON.parse(text.replace(/"(?:[^"\\]|\\.)*"|\/\/[^\n]*|\/\*[^]*?\*\//g, s => s[0] === '"' ? s : '').replace(/,(\s*[}\]])/g, '$1')); } catch { throw new Error("That extension's manifest can't be read."); } }
    if (m.theme) throw new Error("That's a Chrome theme. Thistle uses its own themes and Firefox's.");
    if (m.app) throw new Error("That's a Chrome app, which only Chrome could run.");
    const notes = [], js = [...files.keys()].filter(n => /\.m?js$/i.test(n));
    id ||= letters((await sha(enc.encode(m.key || m.name || 'extension'))).subarray(0, 16));
    for (const k of ['update_url', 'key', 'differential_fingerprint', 'minimum_chrome_version', 'browser_specific_settings', 'applications']) delete m[k];
    m.browser_specific_settings = { gecko: { id: id + HOST } }; if (m.incognito === 'split') m.incognito = 'spanning';
    for (const n of [...files.keys()]) if (n.startsWith('_metadata/')) files.delete(n);
    const bg = m.background;
    if (bg && bg.service_worker) {
      const main = beside('', bg.service_worker), list = [], seen = new Set();
      const add = f => { if (seen.has(f) || !files.has(f)) return; seen.add(f); if (bg.type !== 'module') { const src = dec.decode(files.get(f)); for (const c of src.matchAll(/\bimportScripts\s*\(([^)]*)\)/g)) { const want = [...c[1].matchAll(/(["'`])([^"'`$]+)\1/g)]; if (!want.length && c[1].trim()) notes.push('It picks some of its files as it runs, so its background part may not start.'); for (const w of want) add(beside(main, w[2])); } } list.push(f); };
      add(main); if (!list.length) throw new Error("That extension's background file is missing."); files.set('thistle-help.js', enc.encode(HELP));
      m.background = { scripts: ['thistle-help.js', ...list], ...(bg.type === 'module' ? { type: 'module' } : {}) };
    } else if (bg && bg.persistent === undefined && m.manifest_version === 2) bg.persistent = true;
    if (m.side_panel && m.side_panel.default_path && !m.sidebar_action) m.sidebar_action = { default_panel: m.side_panel.default_path, default_title: m.name, open_at_install: false };
    delete m.side_panel; if (Array.isArray(m.permissions)) m.permissions = m.permissions.filter(p => p !== 'sidePanel');
    for (const c of Object.values(m.commands || {})) if (c && c.suggested_key) { for (const [k, v] of Object.entries(c.suggested_key)) if (!KEYS.test(v) || !['default', 'mac', 'linux', 'windows', 'chromeos', 'android', 'ios'].includes(k)) delete c.suggested_key[k]; if (!Object.keys(c.suggested_key).length) delete c.suggested_key; }
    const all = js.map(n => dec.decode(files.get(n))), uses = re => all.some(s => re.test(s));
    const missing = [...new Set(Object.entries(MISSING).filter(([k, v]) => v && uses(new RegExp(`\\b(?:chrome|browser)\\??\\.${k}\\b`))).map(([, v]) => v))];
    if (missing.length) notes.push(`It uses ${missing.join(', ')}, which only Chrome has, so that part won't work.`);
    if (uses(/\bidentity\??\.getAuthToken\b/)) notes.push("Signing in with your Chrome Google account won't work.");
    if ([...(m.permissions || []), ...(m.optional_permissions || [])].includes('nativeMessaging')) notes.push('It talks to a program on your computer, which may only expect Chrome.');
    files.set('manifest.json', enc.encode(JSON.stringify(m, null, 2)));
    let name = String(m.name || 'Extension'); const key = (name.match(/^__MSG_(\w+)__$/) || [])[1];
    if (key) { const f = files.get(`_locales/${m.default_locale}/messages.json`); try { const all = JSON.parse(dec.decode(f).replace(/^\uFEFF/, '')); name = all[Object.keys(all).find(k => k.toLowerCase() === key.toLowerCase())].message; } catch { name = 'Extension'; } }
    return { id: id + HOST, name, version: String(m.version || '0'), sites: [...new Set([...(m.host_permissions || []), ...(m.permissions || []).filter(p => typeof p === 'string' && /:\/\/|^<all_urls>$/.test(p)), ...(m.content_scripts || []).flatMap(c => c.matches || [])])], notes: [...new Set(notes)] };
  }
  /** Everything at once: bytes of a .crx or .zip in, an installable file and its details out. */
  async function make(bytes, wanted) {
    const o = await open(bytes); if (wanted && o.id !== wanted) throw new Error("The store sent a different extension. Nothing was installed.");
    const files = await unzip(o.zip), info = await convert(files, o.id); return { ...info, signed: o.signed, data: zip(files).buffer };
  }
  async function download(id) {
    const r = await fetch(store(id, 'redirect'), { credentials: 'omit', referrerPolicy: 'no-referrer' }), b = new Uint8Array(await r.arrayBuffer());
    if (!r.ok || b.length < 100) throw new Error("The Chrome Web Store doesn't have that extension, or won't give it out."); return b;
  }
  /** The store's newest version number, or '' if it doesn't say. */
  async function newest(id) { const r = await fetch(store(id, 'updatecheck'), { credentials: 'omit', referrerPolicy: 'no-referrer' }); return ((r.ok ? await r.text() : '').match(/<updatecheck[^>]*\sversion="([\d.]+)"/) || [])[1] || ''; }
  const newer = (a, b) => { a = a.split('.'); b = b.split('.'); for (let i = 0; i < 4; i++) { const d = (+a[i] || 0) - (+b[i] || 0); if (d) return d > 0; } return false; };
  /** Updates what came from the store. An update that wants more permissions waits for the person. */
  async function update() {
    const out = [];
    for (const x of await browser.thistleChrome.list()) { try { const id = x.id.split('@')[0], v = await newest(id); if (!v || !newer(v, x.version)) continue; const e = await make(await download(id), id); out.push({ ...x, to: e.version, done: await browser.thistleChrome.install(e.id, e.data, true) }); } catch (e) { out.push({ ...x, done: 'failed', why: String(e && e.message || e) }); } }
    return out;
  }
  return { idFrom, open, unzip, zip, convert, make, download, newest, newer, update };
})();
