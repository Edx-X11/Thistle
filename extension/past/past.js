'use strict';
const $ = id => document.getElementById(id), ask = m => browser.runtime.sendMessage(m), open = url => browser.tabs.create({ url });
const LUCK = [['nasa.gov', 1997], ['apple.com', 1998], ['bbc.co.uk', 1999], ['google.com', 1999], ['nintendo.com', 2001], ['newgrounds.com', 2003], ['minecraft.net', 2010], ['etworks.xyz', new Date().getFullYear()]];
const full = s => { try { return new URL(/^https?:\/\//i.test(s.trim()) ? s.trim() : 'https://' + s.trim()).href; } catch { return ''; } };
const travel = (url, stamp) => open(`https://web.archive.org/web/${stamp}/${url}`);
$('go').onsubmit = async e => {
  e.preventDefault(); const u = full($('url').value); if (!u) { $('msg').textContent = "That isn't a web address."; return; } $('years').replaceChildren(); $('msg').textContent = 'Looking…'; let l;
  try { const r = await fetch('https://web.archive.org/cdx/search/cdx?' + new URLSearchParams({ url: u, output: 'json', fl: 'timestamp', filter: 'statuscode:200', collapse: 'timestamp:4', limit: '60' }), { credentials: 'omit', referrerPolicy: 'no-referrer' }); if (!r.ok) throw 0; l = (await r.json()).slice(1).map(x => String(x[0])).filter(x => /^\d{14}$/.test(x)); }
  catch { $('msg').textContent = "The Archive isn't answering, so here's every year. It opens the nearest copy."; l = Array.from({ length: new Date().getFullYear() - 1995 }, (_, i) => `${1996 + i}0701000000`); }
  if (!l.length) { $('msg').textContent = 'The Archive has no copies of that page yet.'; return; } if ($('msg').textContent === 'Looking…') $('msg').textContent = 'Pick a year:';
  $('years').replaceChildren(...l.map(t => { const b = document.createElement('button'); b.type = 'button'; b.textContent = t.slice(0, 4); b.onclick = () => travel(u, t); return b; }));
};
$('luck').onclick = () => { const [u, y] = LUCK[Math.floor(Math.random() * LUCK.length)]; travel('http://' + u + '/', y + '0701000000'); };
$('save').onclick = async () => { const u = full($('url').value); const no = u ? await ask({ op: 'past-why', url: u }) : 'Type an address first.'; if (no) { $('msg').textContent = no; return; } open('https://web.archive.org/save/' + u); };
$('auto').onsubmit = async e => { e.preventDefault(); const want = $('sites').value.split(/[\n,]+/).map(x => x.trim()).filter(Boolean), got = await ask({ op: 'past-auto', sites: want, bookmarks: $('marks').checked, days: +$('days').value }); $('sites').value = got.join('\n'); $('saved').textContent = got.length < new Set(want).size ? 'Saved. Some lines weren\'t public sites, so they were left out.' : 'Saved.'; };
$('keys').onsubmit = async e => { e.preventDefault(); if (!$('access').value || !$('secret').value) return; await ask({ op: 'past-keys', access: $('access').value, secret: $('secret').value }); $('access').value = $('secret').value = ''; draw(); };
$('nokeys').onclick = async () => { await ask({ op: 'past-keys' }); draw(); }; $('clear').onclick = async () => { await ask({ op: 'past-clear' }); draw(); };
let first = true;
async function draw() {
  const p = await ask({ op: 'past' }); if (first) { first = false; $('sites').value = p.auto.sites.join('\n'); $('marks').checked = p.auto.bookmarks; $('days').value = p.auto.days; }
  $('nokeys').hidden = !p.keys; $('access').placeholder = p.keys ? 'Keys saved' : 'Access key'; $('done').hidden = !p.log.length && !p.queue; $('wait').textContent = [p.last, p.queue ? `${p.queue} waiting. They go one at a time, so the Archive isn't rushed.` : ''].filter(Boolean).join(' ');
  $('log').replaceChildren(...p.log.map(x => { const li = document.createElement('li'), s = document.createElement('small'); if (x.copy) { const a = document.createElement('a'); a.href = x.copy; a.target = '_blank'; a.rel = 'noopener'; a.textContent = x.url; li.append(a); } else li.append(x.url); s.textContent = new Date(x.at).toLocaleString() + (x.text ? '. ' + x.text : ''); if (!x.ok) s.className = 'bad'; li.append(s); return li; }));
}
const from = new URLSearchParams(location.search).get('url'); if (from) { $('url').value = from; $('go').requestSubmit(); }
draw(); setInterval(draw, 5000);
