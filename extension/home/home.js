'use strict';
const $ = id => document.getElementById(id), calm = matchMedia('(prefers-reduced-motion: reduce)'); let mood = null, stop = null;
const tick = () => { $('clock').textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }); };
function paint() { const p = mood && mood.picture; if (!p || p.url) return; const c = $('pic'), d = Math.min(2, devicePixelRatio || 1); c.width = innerWidth * d; c.height = innerHeight * d; MoodDraw.paint(c.getContext('2d'), c.width, c.height, p.kind, p); }
/** Rain or snow, drawn only while the tab is in view. */
function weather(e) {
  if (stop) stop(); const c = $('fx'), g = c.getContext('2d'); c.width = innerWidth; c.height = innerHeight; g.clearRect(0, 0, c.width, c.height); if (!e || calm.matches) return;
  const snow = e.kind === 'snow', n = Math.round(c.width * c.height / 5200 * e.amount), l = Array.from({ length: n }, () => ({ x: Math.random() * c.width, y: Math.random() * c.height, z: .35 + Math.random() * .65, a: Math.random() * 6 })); let on = true, t0 = 0;
  const step = t => { if (!on) return; const dt = Math.min(50, t - t0) / 1000; t0 = t; g.clearRect(0, 0, c.width, c.height); g.strokeStyle = g.fillStyle = '#dce9ff'; for (const p of l) { p.y += (snow ? 55 : 900) * p.z * dt; p.x += snow ? Math.sin(p.a += dt) * 18 * dt : -110 * p.z * dt; if (p.y > c.height) { p.y = -20; p.x = Math.random() * (c.width + 120); } g.globalAlpha = p.z * (snow ? .8 : .28); g.beginPath(); if (snow) { g.arc(p.x, p.y, 2.6 * p.z, 0, 7); g.fill(); } else { g.moveTo(p.x, p.y); g.lineTo(p.x + 2.4 * p.z, p.y - 20 * p.z); g.stroke(); } } requestAnimationFrame(step); };
  requestAnimationFrame(t => { t0 = t; step(t); }); stop = () => { on = false; };
}
async function draw() {
  mood = await browser.runtime.sendMessage({ op: 'home' }) || {}; mood.at = new Date().getHours(); const c = mood.colors || {}, p = mood.picture; if (c.page || c.bar) document.documentElement.style.setProperty('--page', c.page || c.bar); if (c.accent) document.documentElement.style.setProperty('--accent', c.accent);
  $('own').hidden = !(p && p.url); $('pic').hidden = !p || !!p.url; if (p && p.url) $('own').src = p.url; else paint(); $('shade').style.opacity = mood.dim || 0; $('hi').textContent = mood.greeting || ''; weather(mood.effect);
  const l = mood.shortcuts !== false && browser.topSites ? await browser.topSites.get({ limit: 8 }).catch(() => []) : []; $('top').replaceChildren(...l.filter(s => /^https?:/.test(s.url)).map(s => { const a = document.createElement('a'); a.href = s.url; a.textContent = s.title || new URL(s.url).hostname; a.title = s.url; return a; }));
}
$('edit').onclick = () => { location.href = '../mood/mood.html'; }; addEventListener('resize', () => { paint(); weather(mood && mood.effect); });
browser.storage.onChanged.addListener(c => { if (c.moods || c['mood.spaces']) setTimeout(draw, 300); }); addEventListener('visibilitychange', () => { if (!document.hidden) { tick(); if (!mood || mood.at !== new Date().getHours()) draw(); } }); tick(); setInterval(tick, 5000); draw();
