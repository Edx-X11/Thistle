/* Pictures Thistle draws itself, from a few colours and a number: the same number always gives the same picture. (MIT) */
globalThis.MoodDraw = (() => {
  'use strict';
  const rng = s => () => { s = s + 0x6d2b79f5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const rgb = h => { const x = /^#([0-9a-f]{6})$/i.exec(h) ? parseInt(h.slice(1), 16) : 0; return [x >> 16, x >> 8 & 255, x & 255]; }, mix = (a, b, t) => { a = rgb(a); b = rgb(b); return '#' + a.map((v, i) => Math.round(v + (b[i] - v) * t).toString(16).padStart(2, '0')).join(''); };
  const LOOK = { city: { sky: '#141a33', low: '#4b2a5e', land: '#0b0e1a', light: '#ffc46b' }, glen: { sky: '#8fb3c9', low: '#f0dcc4', land: '#2f4a3a', light: '#fff4d6' }, sea: { sky: '#1b2a49', low: '#c98a7a', land: '#12243c', light: '#ffe2b0' }, stars: { sky: '#070914', low: '#241b3f', land: '#05060d', light: '#dfe6ff' }, grid: { sky: '#120a2a', low: '#ff5fa2', land: '#0d0720', light: '#38e1ff' } };
  const KINDS = Object.keys(LOOK);
  function paint(c, w, h, kind, o = {}) {
    const L = { ...LOOK[kind], ...Object.fromEntries(Object.entries(o).filter(([, v]) => v)) }, r = rng(Number(o.seed) || 7), u = Math.max(w, h) / 1600;
    const wash = (y0, y1, a, b) => { const g = c.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, a); g.addColorStop(1, b); return g; }, dots = (n, top, size) => { c.fillStyle = L.light; for (let i = 0; i < n; i++) { c.globalAlpha = .25 + r() * .7; const s = (r() ** 3 * size + .6) * u; c.beginPath(); c.arc(r() * w, r() * top, s, 0, 7); c.fill(); } c.globalAlpha = 1; };
    const ridge = (y, rough, col) => { c.fillStyle = col; c.beginPath(); c.moveTo(0, h); const p = Array.from({ length: 5 }, () => [r() * 6.3, 1 + r() * 4]); for (let x = 0; x <= w; x += 4) { let v = 0; p.forEach(([a, f], i) => { v += Math.sin(x / w * 6.3 * f * (i * .8 + 1) + a) / (i + 1); }); c.lineTo(x, y + v * rough); } c.lineTo(w, h); c.fill(); };
    const disc = (x, y, s, a) => { const g = c.createRadialGradient(x, y, s * .2, x, y, s * 5); g.addColorStop(0, L.light + '55'); g.addColorStop(1, L.light + '00'); c.fillStyle = g; c.fillRect(0, 0, w, h); c.globalAlpha = a; c.fillStyle = L.light; c.beginPath(); c.arc(x, y, s, 0, 7); c.fill(); c.globalAlpha = 1; };
    c.fillStyle = wash(0, h, L.sky, L.low); c.fillRect(0, 0, w, h);
    if (kind === 'city') {
      for (let row = 0; row < 3; row++) {
        const shade = mix(L.low, L.land, .35 + row * .32), base = h * (.42 + row * .13);
        for (let x = -30 * u; x < w;) {
          const bw = (46 + r() * 90) * u * (1 + row * .35), top = base - (r() * r()) * h * .34 + row * 6 * u; c.fillStyle = shade; c.fillRect(x, top, bw, h - top); if (r() < .35) c.fillRect(x + bw * .45, top - 26 * u, 3 * u, 26 * u);
          const s = (6 + row * 2.4) * u, gx = s * 2.1, gy = s * 2.5; for (let wx = x + s; wx < x + bw - s; wx += gx) for (let wy = top + s * 1.4; wy < h; wy += gy) if (r() < .2 + row * .05) { c.globalAlpha = .3 + r() * .6; c.fillStyle = r() < .85 ? L.light : mix(L.light, L.low, .5); c.fillRect(wx, wy, s, s * 1.25); } c.globalAlpha = 1; x += bw + r() * 14 * u;
        }
        c.fillStyle = wash(base, h, L.low + '00', L.low + '44'); c.fillRect(0, base, w, h - base);
      }
    } else if (kind === 'glen') { disc(w * (.2 + r() * .6), h * .28, 34 * u, .9); for (let i = 0; i < 5; i++) ridge(h * (.46 + i * .12), h * (.075 - i * .008), mix(L.low, L.land, .22 + i * .19)); }
    else if (kind === 'sea') {
      dots(60, h * .4, 1.4); const mx = w * (.25 + r() * .5); disc(mx, h * .36, 38 * u, .95); c.fillStyle = wash(h * .58, h, mix(L.low, L.land, .45), L.land); c.fillRect(0, h * .58, w, h); c.fillStyle = L.light;
      for (let i = 0; i < 150; i++) { const t = r(), y = h * (.585 + t * .4), sp = (20 + t * 150) * u; c.globalAlpha = .1 + r() * .35; c.fillRect(mx + (r() - .5) * sp * 2, y, (10 + r() * 46) * u * (.4 + t), (1 + t * 2.4) * u); } c.globalAlpha = 1; ridge(h * .585, h * .012, mix(L.land, L.low, .15)); c.fillStyle = wash(h * .6, h, mix(L.low, L.land, .55) + 'ff', L.land + 'ff'); c.globalAlpha = .72; c.fillRect(0, h * .61, w, h); c.globalAlpha = 1;
    } else if (kind === 'stars') { for (let i = 0; i < 6; i++) { const x = r() * w, y = r() * h * .8, s = (260 + r() * 340) * u, g = c.createRadialGradient(x, y, 0, x, y, s); g.addColorStop(0, mix(L.low, L.light, .25) + '40'); g.addColorStop(1, L.low + '00'); c.fillStyle = g; c.fillRect(0, 0, w, h); } dots(420, h, 1.9); ridge(h * .9, h * .03, L.land); }
    else { // grid: an 80s horizon
      dots(110, h * .5, 1.4); const hy = h * .6, sx = w / 2, s = h * .2; c.save(); c.beginPath(); c.arc(sx, hy, s, Math.PI, 0); c.clip(); c.fillStyle = wash(hy - s, hy, L.light, L.low); c.fillRect(sx - s, hy - s, s * 2, s); c.fillStyle = mix(L.sky, L.low, .45); for (let i = 0; i < 6; i++) c.fillRect(sx - s, hy - s * (.1 + i * .13), s * 2, s * (.055 - i * .007)); c.restore();
      c.fillStyle = L.land; c.fillRect(0, hy, w, h); c.strokeStyle = L.light; c.lineWidth = 1.6 * u; for (let i = -24; i <= 24; i++) { c.globalAlpha = .55; c.beginPath(); c.moveTo(sx + i * w * .022, hy); c.lineTo(sx + i * w * .19, h); c.stroke(); } for (let i = 1; i < 15; i++) { c.globalAlpha = .2 + i * .045; const y = hy + (h - hy) * (i / 14) ** 2.2; c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke(); } c.globalAlpha = 1;
    }
  }
  function url(kind, o, w, h, type = 'image/webp') { const c = document.createElement('canvas'); c.width = w; c.height = h; paint(c.getContext('2d'), w, h, kind, o); return c.toDataURL(type, .86); }
  return { KINDS, LOOK, paint, url, mix, rgb };
})();
