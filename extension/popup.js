'use strict';
const $ = id => document.getElementById(id), ask = m => browser.runtime.sendMessage(m);
const go = url => () => browser.tabs.create({ url: browser.runtime.getURL(url) }).then(() => close());
$('scripts').onclick = go('scripts/scripts.html'); $('feeds').onclick = go('feeds/feeds.html');
$('moods').hidden = !browser.thistleHome; $('moods').onclick = go('mood/mood.html');
$('past').onclick = async () => { const [t] = await browser.tabs.query({ active: true, currentWindow: true }), u = t && /^https?:/.test(t.url || '') ? '?url=' + encodeURIComponent(t.url) : ''; await browser.tabs.create({ url: browser.runtime.getURL('past/past.html') + u }); close(); };
$('chrome').hidden = !browser.thistleChrome; $('chrome').onclick = go('chrome/chrome.html');
$('patch').onclick = () => { if (browser.sidebarAction && browser.sidebarAction.open) { browser.sidebarAction.open(); close(); } else go('patch/patch.html')(); };
ask({ op: 'scripts' }).then(l => { const n = l.filter(s => s.enabled).length; if (l.length) $('n').textContent = `${n} of ${l.length} on`; });
const LEVELS = { light: ['Light', 'Blocks known trackers in private windows only. For when a site refuses to work.'], balanced: ['Balanced', 'Blocks trackers everywhere and keeps each site\u2019s cookies to itself.'], strict: ['Strict', 'Also makes you harder to fingerprint. Some sites break, and pages see your time zone as UTC.'] };
const btn = (text, on, f) => { const b = document.createElement('button'); b.textContent = text; b.setAttribute('aria-pressed', on); b.onclick = f; return b; };
async function draw() {
  const s = await ask({ op: 'desk' }); if (!s) return;
  $('update').hidden = !s.update; if (s.update) { $('update').textContent = `Thistle ${s.update} is out. Get it`; $('update').onclick = () => browser.tabs.create({ url: 'https://github.com/Edx-X11/Thistle/releases/latest' }); }
  $('work').hidden = !s.spaces; if (s.spaces) $('spaces').replaceChildren(...s.spaces.map(w => btn(w.name, w.id === s.space, async e => { if (e.shiftKey && w.id !== 'main') { if (confirm(`Remove ${w.name}? Its tabs move to ${s.spaces[0].name}.`)) await ask({ op: 'space-remove', id: w.id }); } else await ask({ op: 'space', id: w.id, window: s.window }); draw(); })));
  $('shield').hidden = !s.level; if (s.level) { $('levels').replaceChildren(...Object.entries(LEVELS).map(([k, [n]]) => btn(n, k === s.level, async () => { await ask({ op: 'level', level: k }); draw(); }))); $('about').textContent = LEVELS[s.level][1]; }
  $('rest').hidden = s.auto === undefined; $('auto').checked = !!s.auto;
}
$('newspace').onsubmit = async e => { e.preventDefault(); const n = $('spacename').value.trim(); if (!n) return; $('spacename').value = ''; await ask({ op: 'space-add', name: n }); draw(); };
$('auto').onchange = () => ask({ op: 'auto', on: $('auto').checked });
$('now').onclick = async () => { const n = await ask({ op: 'rest' }); $('rested').textContent = n ? `${n} ${n === 1 ? 'tab is' : 'tabs are'} resting. They reload when you go back.` : 'No idle tabs to rest.'; };
draw();
async function bar(to) { const w = browser.thistleHome && browser.thistleHome.tabs ? await browser.thistleHome.tabs(to) : null; $('tabbar').hidden = !w; if (w) $('where').replaceChildren(btn('Down the side', w === 'side', () => bar('side')), btn('Across the top', w === 'top', () => bar('top'))); }
bar();
$('vault').onclick = go('vault/vault.html');
const SAID = { filled: 'Filled in.', user: 'Filled in the username.', none: "Couldn't find a sign-in form here.", moved: 'The page changed. Try again.' };
ask({ op: 'vault-here' }).then(l => {
  if (!l) return; $('here').hidden = false;
  $('logins').replaceChildren(...l.slice(0, 6).map(e => btn(`Fill ${e.user || e.name}`, false, async () => { $('filled').textContent = SAID[await ask({ op: 'vault-fill', id: e.id }).catch(() => 'none')] || "That login isn't for this site."; })),
    btn("Save this page's login", false, async () => { const g = await ask({ op: 'vault-grab' }).catch(() => null); $('filled').textContent = g ? `${g.updated ? 'Updated' : 'Saved'} ${g.name}.` : 'Type your password on the page first, then press this.'; }));
});

// Thistle Legacy says how long it's looked after
if (browser.runtime.getBrowserInfo) browser.runtime.getBrowserInfo().then(i => { if (parseInt(i.version) < 116) { $('legacy').hidden = false; $('legacy').textContent = new Date() < new Date(2027, 2, 1) ? 'Thistle Legacy. Not supported past March 2027, though it may still get a security update now and then. Use a main build if your computer can run one.' : 'Thistle Legacy has reached end of life. It may still get a security update now and then, but please use a main build if your computer can run one.'; } });
