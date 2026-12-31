/* Keeps page scripts, runs them on the pages they match, and does what the page can't: saved values and http. (MIT) */
'use strict';
const FILES = ['shared/parser.js', 'shared/interp.js', 'shared/meta.js', 'shared/keep.js', 'shared/page-api.js', 'shared/bridge.js'].map(file => ({ file }));
let registered = [], chain = Promise.resolve();
const logs = [];

const load = async () => (await browser.storage.local.get({ scripts: [] })).scripts;
const pub = s => ({ id: s.id, name: s.name, match: s.match, exclude: s.exclude, net: s.net, run: s.run, code: s.code });

/** One registration per run time, holding only the enabled scripts. No scripts: nothing is added to any page. */
function register() {
  chain = chain.then(async () => {
    const on = (await load()).filter(s => s.enabled);
    for (const r of registered) r.unregister();
    registered = [];
    for (const run of ['start', 'end']) {
      const list = on.filter(s => s.run === run).map(pub); if (!list.length) continue;
      const code = `ThistlePage.boot(${JSON.stringify(list).replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029')}, ThistleBridge);`;
      registered.push(await browser.contentScripts.register({ matches: [...new Set(list.flatMap(s => s.match))], js: [...FILES, { code }], runAt: run === 'start' ? 'document_start' : 'document_end' }));
    }
  }).catch(e => console.error('Thistle: registering scripts', e));
  return chain;
}

async function http(m, s) {
  const u = new URL(m.url);
  if (!ThistleMeta.netAllowed(s.net, u)) return { error: `This script may not talk to ${u.hostname}.` };
  const c = new AbortController(), t = setTimeout(() => c.abort(), 30000);
  try {
    // no cookies, and a redirect to a site the script didn't list is an error
    const r = await fetch(u.href, { method: m.method, headers: m.headers, body: m.body ?? undefined, credentials: 'omit', referrerPolicy: 'no-referrer', signal: c.signal });
    if (!ThistleMeta.netAllowed(s.net, new URL(r.url))) return { error: `${u.hostname} sent this script on to ${new URL(r.url).hostname}, which it may not talk to.` };
    const text = await r.text(); if (text.length > 2e7) return { error: 'That answer is too big (over 20 MB).' };
    return { status: r.status, text, headers: Object.fromEntries(r.headers) };
  } catch (e) { return { error: e.name === 'AbortError' ? `${u.hostname} took too long to answer.` : `Can't reach ${u.hostname}: ${e.message}` }; } finally { clearTimeout(t); }
}

browser.runtime.onMessage.addListener((m, from) => m.op === 'watch-tab' ? undefined : answer(m, from)); // that one is for the Patch
async function answer(m, from) {
  const inPage = !from.url || !from.url.startsWith(browser.runtime.getURL(''));
  const scripts = await load();
  if (['http', 'store.get', 'store.set', 'store.keys', 'log'].includes(m.op)) {
    const s = scripts.find(x => x.id === m.script && x.enabled); if (!s) throw new Error('That script is off.');
    const pre = `v:${s.id}:`;
    switch (m.op) {
      case 'http': return http(m, s);
      case 'store.get': return (await browser.storage.local.get(pre + m.key))[pre + m.key] ?? null;
      case 'store.set': if (m.value === null) await browser.storage.local.remove(pre + m.key); else await browser.storage.local.set({ [pre + m.key]: String(m.value) }); return true;
      case 'store.keys': return Object.keys(await browser.storage.local.get(null)).filter(k => k.startsWith(pre)).map(k => k.slice(pre.length));
      case 'log': logs.push({ at: Date.now(), name: s.name, level: m.level, text: m.text, url: m.url }); if (logs.length > 500) logs.shift(); return true;
    }
  }
  if (inPage) throw new Error('Not from a web page.'); // the rest is for Thistle's own pages
  if (Object.hasOwn(Vault.ops, m.op)) return Vault.ops[m.op](m);
  if (Object.hasOwn(Desk.ops, m.op)) return Desk.ops[m.op](m);
  if (Object.hasOwn(Mood.ops, m.op)) return Mood.ops[m.op](m, from);
  if (Object.hasOwn(Past.ops, m.op)) return Past.ops[m.op](m);
  switch (m.op) {
    case 'scripts': return scripts;
    case 'keep': return keep(m);
    case 'keep-picture': return keepPicture(m);
    case 'logs': return logs;
    case 'clear-logs': logs.length = 0; return true;
    case 'save': {
      const meta = ThistleMeta.parse(m.code), errors = [...meta.errors];
      try { RBIS.parse(m.code); } catch (e) { errors.push(`Line ${e.line}: ${e.message}` + (e.hint ? ` ${e.hint}` : '')); }
      const old = scripts.find(s => s.id === m.id), s = { ...(old || { id: crypto.randomUUID(), enabled: false }), ...meta, code: m.code, errors, saved: Date.now() };
      if (errors.length) s.enabled = false;
      if (old) scripts[scripts.indexOf(old)] = s; else scripts.push(s);
      await browser.storage.local.set({ scripts }); await register(); return s;
    }
    case 'enable': { const s = scripts.find(x => x.id === m.id); if (!s || (m.on && s.errors.length)) return s; s.enabled = !!m.on; await browser.storage.local.set({ scripts }); await register(); return s; }
    case 'delete': { await browser.storage.local.set({ scripts: scripts.filter(s => s.id !== m.id) }); await browser.storage.local.remove(Object.keys(await browser.storage.local.get(null)).filter(k => k.startsWith(`v:${m.id}:`))); await register(); return true; }
  }
  throw new Error('Unknown request.');
}
/** Saves files made from a page, asking where. The popup that asked may be gone by the time they're written. */
async function keep(m, ask = m.files.length === 1) {
  let n = 0;
  for (const f of m.files) {
    const u = URL.createObjectURL(f.blob || new Blob([f.text], { type: f.type }));
    try { await browser.downloads.download({ url: u, filename: f.name, saveAs: ask, conflictAction: 'uniquify' }); n++; } catch (e) { if (!/cancel/i.test(e.message)) throw e; } finally { setTimeout(() => URL.revokeObjectURL(u), 60000); }
  }
  return n;
}
/** The whole page as one picture. A canvas has a largest size, so a very long page is drawn smaller, and past that it's cut. */
async function keepPicture(m) {
  const [w, h, dpr] = (await browser.tabs.executeScript(m.tab, { code: '(() => { const d = document.documentElement, b = document.body; return [Math.max(d.clientWidth, 1), Math.max(d.scrollHeight, b && getComputedStyle(b).position !== "static" ? b.scrollHeight : 0, 1), devicePixelRatio]; })()' }))[0];
  const fits = tall => Math.min(dpr, 32000 / tall, 32000 / w, Math.sqrt(12e7 / (w * tall))), tall = fits(h) >= Math.min(dpr, .5) ? h : Math.floor(Math.min(64000, 48e7 / w));
  const data = await browser.tabs.captureTab(m.tab, { format: 'png', rect: { x: 0, y: 0, width: w, height: tall }, scale: Math.min(fits(tall), dpr), resetScrollPosition: true });
  return { saved: await keep({ files: [{ name: m.name + '.png', blob: await (await fetch(data)).blob() }] }, m.ask), cut: tall < h };
}
// a short guide, the first time Thistle opens on a computer
async function welcome(tries) {
  const x = await browser.storage.local.get({ welcomed: false, scripts: [] }); if (x.welcomed) return;
  try { // the first window can still be on its way
    const [w] = (await browser.windows.getAll({ windowTypes: ['normal'], populate: true })).filter(w => !w.incognito && w.tabs.some(t => t.status === 'complete')); if (!w) throw new Error('no window yet');
    if (!x.scripts.length) { const t = await browser.tabs.create({ windowId: w.id, url: browser.runtime.getURL('welcome/welcome.html') }); await browser.tabs.get(t.id); }
    await browser.storage.local.set({ welcomed: true });
  } catch { if (tries) setTimeout(() => welcome(tries - 1), 700); }
}
if (browser.thistleHome) welcome(40);
register();
