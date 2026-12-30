/* Workspaces, protection levels, resting idle tabs and the update check. Desktop only: each part stays off where the
   browser doesn't have what it needs. (MIT) */
'use strict';
const Desk = (() => {
  const L = browser.storage.local, get = async (k, d) => (await L.get({ [k]: d }))[k];
  const hasSpaces = !!(browser.tabs.hide && browser.sessions && browser.sessions.setTabValue), hasRest = !!browser.tabs.discard, hasLevel = !!(browser.privacy && browser.privacy.websites);
  const MAIN = { id: 'main', name: 'Home' }, spaces = () => get('desk.spaces', [MAIN]);

  // ---- workspaces: every tab remembers its own, and the others are hidden
  const spaceOf = async t => (await browser.sessions.getTabValue(t.id, 'space')) || 'main', current = async w => (await browser.sessions.getWindowValue(w, 'space')) || 'main';
  let moving = false;
  async function show(id, w) {
    if (!(await spaces()).some(s => s.id === id)) return; moving = true;
    try {
      await browser.sessions.setWindowValue(w, 'space', id); const mine = [], rest = [];
      for (const t of await browser.tabs.query({ windowId: w })) if (!t.pinned) ((await spaceOf(t)) === id ? mine : rest).push(t);
      if (mine.length) { await browser.tabs.show(mine.map(t => t.id)); if (!mine.some(t => t.active)) await browser.tabs.update(mine.reduce((a, b) => (b.lastAccessed || 0) > (a.lastAccessed || 0) ? b : a).id, { active: true }); }
      else { const t = await browser.tabs.create({ windowId: w, active: true }); await browser.sessions.setTabValue(t.id, 'space', id); }
      if (rest.length && browser.thistleHome && browser.thistleHome.calm) await browser.thistleHome.calm().catch(e => console.error('Thistle workspaces:', e));
      if (rest.length) await browser.tabs.hide(rest.map(t => t.id));
    } finally { moving = false; }
    if (globalThis.moodWear) globalThis.moodWear(w);
  }
  async function add(name) { const l = await spaces(), s = { id: crypto.randomUUID(), name: String(name).slice(0, 30) }; if (l.length < 20) await L.set({ 'desk.spaces': [...l, s] }); return s; }
  async function remove(id) { if (id === 'main') return; for (const w of await browser.windows.getAll()) { for (const t of await browser.tabs.query({ windowId: w.id })) if (await spaceOf(t) === id) await browser.sessions.setTabValue(t.id, 'space', 'main'); } await L.set({ 'desk.spaces': (await spaces()).filter(s => s.id !== id) }); for (const w of await browser.windows.getAll({ windowTypes: ['normal'] })) await show(await current(w.id) === id ? 'main' : await current(w.id), w.id); }
  if (hasSpaces) {
    browser.tabs.query({}).then(async l => { for (const t of l) if (!await browser.sessions.getTabValue(t.id, 'space')) await browser.sessions.setTabValue(t.id, 'space', t.hidden ? 'main' : await current(t.windowId)); });
    browser.tabs.onCreated.addListener(async t => { if (!moving && !await browser.sessions.getTabValue(t.id, 'space')) await browser.sessions.setTabValue(t.id, 'space', await current(t.windowId)); });
    browser.tabs.onActivated.addListener(async a => { if (moving) return; const t = await browser.tabs.get(a.tabId); if (t.pinned) return; const s = await browser.sessions.getTabValue(t.id, 'space'); if (!s) return browser.sessions.setTabValue(t.id, 'space', await current(a.windowId)); /* brand new */ if (s !== await current(a.windowId)) await show(s, a.windowId); }); // jumped to a tab that lives elsewhere
  }

  // ---- protection
  const P = hasLevel && browser.privacy, set = (o, value) => o && o.set({ value }).catch(() => {});
  async function level(l) {
    if (!['light', 'balanced', 'strict'].includes(l)) return; await L.set({ 'desk.level': l }); const s = l === 'strict', w = P.websites;
    await Promise.all([set(w.trackingProtectionMode, l === 'light' ? 'private_browsing' : 'always'), set(w.cookieConfig, { behavior: 'reject_trackers_and_partition_foreign' }), set(w.resistFingerprinting, s), set(w.hyperlinkAuditingEnabled, false), set(P.network.networkPredictionEnabled, false), set(P.network.webRTCIPHandlingPolicy, s ? 'default_public_interface_only' : 'default')]);
  }
  if (hasLevel) get('desk.level', 'balanced').then(level);

  // ---- resting idle tabs
  async function rest(ms) { const now = Date.now(), own = browser.runtime.getURL(''), l = (await browser.tabs.query({})).filter(t => !t.active && !t.pinned && !t.audible && !t.discarded && !(t.url || '').startsWith(own) && !(t.sharingState && (t.sharingState.camera || t.sharingState.microphone || t.sharingState.screen)) && now - (t.lastAccessed || now) > ms); if (l.length) await browser.tabs.discard(l.map(t => t.id)); return l.length; }

  // ---- is there a newer Thistle? Asks GitHub once a day and sends nothing about you
  const newer = (a, b) => { const x = a.split('.').map(Number), y = b.split('.').map(Number); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); return false; };
  async function check() { if (Date.now() - await get('desk.checked', 0) < 86400e3) return; try { const r = await fetch('https://api.github.com/repos/Edx-X11/Thistle/releases/latest', { credentials: 'omit', referrerPolicy: 'no-referrer' }); if (!r.ok) return; const v = /^v?(\d+(?:\.\d+){1,2})$/.exec((await r.json()).tag_name || ''); await L.set({ 'desk.checked': Date.now(), 'desk.latest': v ? v[1] : '' }); badge(); } catch {} }
  async function update() { const v = await get('desk.latest', ''); return v && newer(v, browser.runtime.getManifest().version) ? v : ''; }
  async function badge() { if (browser.browserAction.setBadgeText) browser.browserAction.setBadgeText({ text: await update() ? '!' : '' }); }
  if (browser.alarms) { browser.alarms.create('desk', { periodInMinutes: 10, delayInMinutes: 1 }); browser.alarms.onAlarm.addListener(async a => { if (a.name !== 'desk') return; if (hasRest && await get('desk.auto', true)) await rest(3600e3); await check(); }); }
  badge();

  return { ops: {
    desk: async () => { const w = await (browser.windows ? browser.windows.getLastFocused() : null); return { update: await update(), window: w && w.id, spaces: hasSpaces && w ? await spaces() : null, space: hasSpaces && w ? await current(w.id) : null, level: hasLevel ? await get('desk.level', 'balanced') : null, auto: hasRest ? await get('desk.auto', true) : undefined }; },
    space: m => show(m.id, m.window), 'space-add': m => add(m.name), 'space-remove': m => remove(m.id), level: m => level(m.level), auto: m => L.set({ 'desk.auto': !!m.on }), rest: () => rest(5 * 60e3),
  }, newer };
})();
