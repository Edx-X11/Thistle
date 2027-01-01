/* The Vault: passwords encrypted with AES-256-GCM under a key made from the master password with PBKDF2-HMAC-SHA256
   (SubtleCrypto, 600,000 rounds). The key lives in memory only, can't be exported, and goes when the Vault locks. (MIT) */
'use strict';
const Vault = (() => {
  const L = browser.storage.local, sub = crypto.subtle, te = new TextEncoder(), ROUNDS = 600000, IDLE = 15 * 60e3, rnd = n => crypto.getRandomValues(new Uint8Array(n));
  const b64 = b => { let s = ''; for (const x of new Uint8Array(b)) s += String.fromCharCode(x); return btoa(s); }, unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const AAD = (r, salt) => te.encode(`thistle-vault:1:${r}:${salt}`); // the settings can't be swapped without the file failing to open
  let key = null, meta = null, items = null, timer = null, chain = Promise.resolve();
  const derive = async (pw, salt, rounds) => sub.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: rounds }, await sub.importKey('raw', te.encode(pw.normalize('NFKC')), 'PBKDF2', false, ['deriveKey']), { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
  const lock = () => { key = meta = items = null; clearTimeout(timer); return true; };
  const touch = () => { clearTimeout(timer); timer = setTimeout(lock, IDLE); };
  async function pack(k, m, data) { const iv = rnd(12); return { app: 'thistle-vault', v: 1, rounds: m.rounds, salt: m.salt, iv: b64(iv), box: b64(await sub.encrypt({ name: 'AES-GCM', iv, additionalData: AAD(m.rounds, m.salt) }, k, te.encode(JSON.stringify(data)))) }; }
  const save = () => { const k = key, m = meta, d = items; return chain = chain.catch(() => {}).then(async () => { await L.set({ vault: await pack(k, m, d) }); }); };
  const ok = f => f && f.app === 'thistle-vault' && f.v === 1 && Number.isInteger(f.rounds) && f.rounds >= 100000 && f.rounds <= 1e7 && ['salt', 'iv', 'box'].every(k => typeof f[k] === 'string');
  async function unpack(f, pw) { if (!ok(f)) throw new Error("That isn't a Thistle Vault file."); const k = await derive(pw, unb64(f.salt), f.rounds); try { return [k, JSON.parse(new TextDecoder().decode(await sub.decrypt({ name: 'AES-GCM', iv: unb64(f.iv), additionalData: AAD(f.rounds, f.salt) }, k, unb64(f.box))))]; } catch { throw new Error('That master password is wrong.'); } }
  const need = () => { if (!key) throw new Error('The Vault is locked.'); touch(); };
  const strong = pw => { if (typeof pw !== 'string' || pw.length < 12) throw new Error('Use at least 12 characters. Four or five random words work well.'); };
  const host = u => { try { const x = new URL(/^[a-z]+:\/\//i.test(u) ? u : 'https://' + u); return /^https?:$/.test(x.protocol) ? { host: x.hostname.replace(/^www\./, ''), plain: x.protocol === 'http:' } : null; } catch { return null; } };
  const tidy = e => ({ id: e.id || crypto.randomUUID(), name: String(e.name || host(e.url || '')?.host || 'Untitled').slice(0, 200), url: String(e.url || '').slice(0, 2000), user: String(e.user || '').slice(0, 500), pass: String(e.pass || '').slice(0, 2000), totp: String(e.totp || '').replace(/^otpauth:.*[?&]secret=([^&]+).*$/i, '$1').replace(/\s/g, '').slice(0, 200), note: String(e.note || '').slice(0, 10000), at: Date.now() });
  /** Does this login belong on this page? The same site or something under it, and never a secure login on an insecure page. */
  const fits = (e, href) => { const a = host(e.url), b = host(href); return !!(a && b && a.host.includes('.') && !/^[\d.]+$/.test(b.host) ? (b.host === a.host || b.host.endsWith('.' + a.host)) && (!b.plain || a.plain) : a && b && a.host === b.host && (!b.plain || a.plain)); };
  function csv(t) { const rows = [[]]; let c = '', q = false; t = t.replace(/^\ufeff/, ''); for (let i = 0; i < t.length; i++) { const x = t[i]; if (q) { if (x === '"') { if (t[i + 1] === '"') { c += '"'; i++; } else q = false; } else c += x; } else if (x === '"') q = true; else if (x === ',') { rows[rows.length - 1].push(c); c = ''; } else if (x === '\n' || x === '\r') { if (x === '\r' && t[i + 1] === '\n') i++; rows[rows.length - 1].push(c); c = ''; rows.push([]); } else c += x; } rows[rows.length - 1].push(c); return rows.filter(r => r.some(x => x.trim())); }
  /** Password exports from Chrome, Edge, Brave, Opera, Vivaldi, Firefox, Safari, Bitwarden, 1Password, LastPass and KeePassXC. */
  function fromCsv(t) {
    const [h, ...rows] = csv(t), H = (h || []).map(x => x.trim().toLowerCase()), col = (...n) => H.findIndex(x => n.includes(x)), C = { name: col('name', 'title', 'account'), url: col('url', 'login_uri', 'website', 'web site', 'location', 'hostname'), user: col('username', 'login_username', 'user name', 'login', 'login name'), pass: col('password', 'login_password'), totp: col('totp', 'login_totp', 'otpauth', 'otpsecret', 'one-time password'), note: col('note', 'notes', 'extra') };
    if (C.pass < 0 || (C.url < 0 && C.name < 0)) throw new Error("That file doesn't look like a password export: it needs a column for passwords and one for the site.");
    return rows.map(r => tidy(Object.fromEntries(Object.entries(C).map(([k, i]) => [k, i < 0 ? '' : r[i]])))).filter(e => e.pass);
  }
  const same = (a, b) => a.url === b.url && a.user === b.user && a.pass === b.pass && a.totp === b.totp;
  const publicView = e => ({ id: e.id, name: e.name, url: e.url, user: e.user, totp: !!e.totp, at: e.at });
  /** The page in front, or on a phone the page that Fill password was pressed on. */
  const activeTab = async m => m && m.for ? (await browser.tabs.query({})).filter(t => t.url === m.for).pop() : (await browser.tabs.query({ active: true, currentWindow: true }))[0];
  // these two run inside the page, only after a click in Thistle's own menu
  const FILL = (user, pass, want) => { if (location.origin !== want) return 'moved'; const vis = e => e.getClientRects().length && !e.disabled && !e.readOnly, p = [...document.querySelectorAll('input[type=password]')].filter(vis); const put = (e, v) => { e.focus(); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(e, v); e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }; const f = p[0], all = [...(f && f.form || document).querySelectorAll('input:not([type]),input[type=text],input[type=email],input[type=tel]')].filter(vis), u = f ? all.filter(e => e.compareDocumentPosition(f) & 4).pop() : all.find(e => /user|email|login/i.test(e.name + e.id + e.autocomplete)); if (u && user) put(u, user); if (f && pass) put(f, pass); return f ? 'filled' : u ? 'user' : 'none'; };
  const GRAB = () => { const f = [...document.querySelectorAll('input[type=password]')].find(e => e.value), u = f && [...(f.form || document).querySelectorAll('input:not([type]),input[type=text],input[type=email],input[type=tel]')].filter(e => e.value && e.compareDocumentPosition(f) & 4).pop(); return f ? { pass: f.value, user: u ? u.value : '', url: location.origin + '/', name: location.hostname.replace(/^www\./, '') } : null; };
  const inject = async (tab, f, ...a) => (await browser.tabs.executeScript(tab.id, { frameId: 0, code: `(${f})(${a.map(x => JSON.stringify(x)).join(',')})` }))[0];

  const ops = {
    'vault': async () => ({ made: ok((await L.get('vault')).vault), open: !!key }),
    'vault-create': async m => { if (ok((await L.get('vault')).vault)) throw new Error('There is already a Vault here.'); strong(m.pw); meta = { rounds: ROUNDS, salt: b64(rnd(16)) }; key = await derive(m.pw, unb64(meta.salt), ROUNDS); items = []; await save(); touch(); return true; },
    'vault-open': async m => { const f = (await L.get('vault')).vault, [k, d] = await unpack(f, String(m.pw)); key = k; meta = { rounds: f.rounds, salt: f.salt }; items = d; touch(); return true; },
    'vault-lock': lock,
    'vault-list': () => { need(); return items.map(publicView).sort((a, b) => a.name.localeCompare(b.name)); },
    'vault-item': m => { need(); return items.find(e => e.id === m.id) || null; },
    'vault-code': async m => { need(); const e = items.find(x => x.id === m.id); return e && e.totp ? { code: await Account.totp(e.totp, Math.floor(Date.now() / 30000)), left: 30 - Math.floor(Date.now() / 1000) % 30 } : null; },
    'vault-save': async m => { need(); const e = tidy(m.item), i = items.findIndex(x => x.id === e.id); if (i < 0) items.push(e); else items[i] = e; await save(); return e; },
    'vault-delete': async m => { need(); items = items.filter(e => e.id !== m.id); await save(); return true; },
    'vault-import': async m => { need(); const l = fromCsv(m.text).filter((e, i, a) => !items.some(x => same(x, e)) && a.findIndex(x => same(x, e)) === i); items.push(...l); await save(); return l.length; },
    'vault-backup': async () => (await L.get('vault')).vault,
    'vault-restore': async m => { const [, d] = await unpack(m.file, String(m.pw)); if (!Array.isArray(d)) throw new Error('That Vault file is damaged.'); if (key) { need(); const l = d.map(e => ({ ...tidy(e) })).filter(e => !items.some(x => same(x, e))); items = items.filter(x => !l.some(e => e.id === x.id)).concat(l); await save(); return l.length; } if (ok((await L.get('vault')).vault)) throw new Error('Open your Vault first, then add the backup to it.'); await L.set({ vault: m.file }); return ops['vault-open'](m); },
    'vault-password': async m => { need(); const f = (await L.get('vault')).vault; await unpack(f, String(m.old)); strong(m.pw); const nm = { rounds: ROUNDS, salt: b64(rnd(16)) }, k = await derive(m.pw, unb64(nm.salt), ROUNDS); meta = nm; key = k; await save(); return true; },
    'vault-here': async m => { if (!key) return null; const t = await activeTab(m); return t && t.url ? items.filter(e => fits(e, t.url)).map(publicView) : []; },
    'vault-fill': async m => { need(); const t = await activeTab(m), e = items.find(x => x.id === m.id); if (!t || !e || !fits(e, t.url)) return 'wrong site'; return inject(t, FILL, e.user, e.pass, new URL(t.url).origin); },
    'vault-grab': async m => { need(); const t = await activeTab(m), g = t && /^https?:/.test(t.url || '') ? await inject(t, GRAB) : null; if (!g) return null; const u = host(t.url), old = items.find(e => host(e.url)?.host === u.host && e.user === String(g.user)); const e = tidy({ ...(old || {}), ...g, url: new URL(t.url).origin + '/', name: old ? old.name : g.name }); if (old) items[items.indexOf(old)] = e; else items.push(e); await save(); return { ...publicView(e), updated: !!old }; },
  };
  return { ops, fromCsv, fits };
})();
