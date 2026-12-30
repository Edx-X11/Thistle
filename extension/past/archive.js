/* Saves copies of pages you choose to the Internet Archive's Wayback Machine, through its Save Page Now service.
   Copies are public and permanent, so only sites you list, and new bookmarks if you ask for them, are ever sent. (MIT) */
'use strict';
const Past = (() => {
  const L = browser.storage.local, get = async (k, d) => (await L.get({ [k]: d }))[k], SAVE = 'https://web.archive.org/save', GAP = 30e3, REST = 3600e3;
  const NONE = { sites: [], bookmarks: false, days: 30 };
  const SECRET = /(^|[_\-.])(token|key|apikey|auth|session|sess|sid|pass|password|passwd|pwd|code|otp|sig|signature|jwt|state|secret|invite|reset|ticket|email|hash)([_\-.]|$)/i;

  /** Why an address must not be sent to a public archive, or '' if it may. */
  function why(href) {
    let u; try { u = new URL(href); } catch { return "That isn't a web address."; }
    if (!/^https?:$/.test(u.protocol)) return 'Only web pages can be archived.'; const h = u.hostname;
    if (!h.includes('.') || h.startsWith('[') || /^\d+(\.\d+){3}$/.test(h) || /\.(local|lan|home|internal|intranet|test|localhost|arpa|onion|corp)$/i.test(h)) return "That address only works on your own network.";
    if (u.username || u.password) return 'That address has a sign-in in it.';
    if ([...u.searchParams.keys()].some(k => SECRET.test(k))) return 'That address looks like it has something private in it.';
    if (/(^|\.)archive\.org$/i.test(h)) return "That's already in the archive.";
    return '';
  }
  const clean = href => { const u = new URL(href); u.hash = ''; return u.href; };
  const site = s => { try { const u = new URL(/^https?:/i.test(s.trim()) ? s.trim() : 'https://' + s.trim()); return why(u.href) ? '' : u.hostname.replace(/^www\./, ''); } catch { return ''; } };
  const matches = (sites, href) => { const h = new URL(href).hostname; return sites.some(s => h === s || h.endsWith('.' + s)); };

  // ---- the queue: one page at a time, at least half a minute apart, and an hour's rest when the Archive says to slow down
  let timer = null, busy = false;
  async function add(href, from) {
    if (why(href)) return false; const url = clean(href), s = { ...NONE, ...await get('past.auto', NONE) }, log = await get('past.log', []), q = await get('past.queue', []);
    if (q.some(x => x.url === url) || q.length >= 200 || log.some(x => x.url === url && x.ok && Date.now() - x.at < s.days * 86400e3)) return false;
    await L.set({ 'past.queue': [...q, { url, from, tries: 0 }] }); soon(1000); return true;
  }
  const soon = ms => { clearTimeout(timer); timer = setTimeout(go, ms); };
  async function note(x) { await L.set({ 'past.log': [{ at: Date.now(), ...x }, ...await get('past.log', [])].slice(0, 200) }); }
  async function go() {
    if (busy) return; const q = await get('past.queue', []); if (!q.length) return; const wait = await get('past.wait', 0) - Date.now(); if (wait > 0) return soon(Math.min(wait, REST));
    busy = true; let next = GAP;
    try {
      const x = q[0], r = await send(x.url), left = (await get('past.queue', [])).filter(y => y.url !== x.url);
      if (r.wait) { next = r.wait; await L.set({ 'past.wait': Date.now() + r.wait }); if (++x.tries < 5) left.push(x); else await note({ url: x.url, ok: false, text: r.text }); await L.set({ 'past.last': r.text }); }
      else { await note({ url: x.url, ok: r.ok, text: r.text, copy: r.copy }); await L.set({ 'past.last': '' }); }
      await L.set({ 'past.queue': left });
    } finally { busy = false; } soon(next);
  }
  async function send(url) {
    const k = await get('past.keys', null), s = { ...NONE, ...await get('past.auto', NONE) }, head = { Accept: 'application/json', ...(k ? { Authorization: `LOW ${k.access}:${k.secret}` } : {}) }, opt = { credentials: 'omit', referrerPolicy: 'no-referrer' };
    try {
      const r = await fetch(SAVE, { ...opt, method: 'POST', headers: { ...head, 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams({ url, skip_first_archive: '1', if_not_archived_within: `${s.days}d` }) });
      if (r.status === 401 || r.status === 403) return { wait: REST, text: k ? 'The Archive turned down your keys. Check them below.' : 'The Archive wants an account for this. Add your free keys below.' };
      if (r.status === 429 || r.status >= 500) return { wait: REST, text: 'The Archive is busy or wants us to slow down. Trying again in an hour.' };
      const j = await r.json().catch(() => null); if (!r.ok || !j) return { ok: false, text: "The Archive didn't take it." };
      if (!j.job_id) return /limit|too many/i.test(j.status_ext + j.message) ? { wait: REST, text: "That's the Archive's limit for now. Trying again in an hour." } : { ok: false, text: String(j.message || "The Archive didn't take it.").slice(0, 200) };
      for (let i = 0; i < 12; i++) {
        await new Promise(r => setTimeout(r, Past.pace)); const a = await fetch(`${SAVE}/status/${encodeURIComponent(j.job_id)}`, { ...opt, headers: head }).then(r => r.ok ? r.json() : null).catch(() => null);
        if (a && a.status === 'success' && /^\d{14}$/.test(a.timestamp)) return { ok: true, copy: `https://web.archive.org/web/${a.timestamp}/${url}` };
        if (a && a.status === 'error') return { ok: false, text: String(a.message || "The Archive couldn't load it.").slice(0, 200) };
      }
      return { ok: true, copy: `https://web.archive.org/web/${url}`, text: 'Sent. The Archive is still working on it.' };
    } catch { return { wait: 600e3, text: "Couldn't reach the Archive. Trying again in ten minutes." }; }
  }

  // ---- what gets saved by itself
  if (browser.tabs.onUpdated && browser.tabs.executeScript) browser.tabs.onUpdated.addListener(async (id, c, t) => {
    if (c.status !== 'complete' || t.incognito || !/^https?:/.test(t.url || '')) return; const s = await get('past.auto', NONE); if (!s.sites.length || !matches(s.sites, t.url) || why(t.url)) return;
    try { const [skip] = await browser.tabs.executeScript(id, { code: `!!document.querySelector('input[type=password]') || /noarchive|noindex/i.test((document.querySelector('meta[name=robots]') || {}).content || '')` }); if (!skip) await add(t.url, 'site'); } catch {} // sign-in pages, and pages that ask not to be kept
  });
  if (browser.bookmarks && browser.bookmarks.onCreated) browser.bookmarks.onCreated.addListener(async (id, b) => { if (b.url && (await get('past.auto', NONE)).bookmarks) add(b.url, 'bookmark'); });
  if (browser.alarms) { browser.alarms.create('past', { delayInMinutes: 1, periodInMinutes: 15 }); browser.alarms.onAlarm.addListener(a => { if (a.name === 'past') go(); }); }

  return { why, site, matches, add, go, pace: 6000, ops: {
    past: async () => { const k = await get('past.keys', null); return { auto: { ...NONE, ...await get('past.auto', NONE) }, queue: (await get('past.queue', [])).length, log: (await get('past.log', [])).slice(0, 50), last: await get('past.last', ''), keys: !!k }; },
    'past-auto': async m => { const sites = [...new Set(m.sites.map(site).filter(Boolean))].slice(0, 100); await L.set({ 'past.auto': { sites, bookmarks: !!m.bookmarks, days: Math.min(365, Math.max(1, m.days | 0 || 30)) } }); return sites; },
    'past-keys': async m => { await L.set({ 'past.keys': m.access && m.secret ? { access: String(m.access).trim(), secret: String(m.secret).trim() } : null, 'past.wait': 0 }); go(); },
    'past-why': m => why(m.url), 'past-clear': () => L.set({ 'past.log': [], 'past.queue': [], 'past.last': '' }),
  } };
})();
