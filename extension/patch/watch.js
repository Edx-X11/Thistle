/* In the tab being watched together: follows the biggest video on the page, and nudges it to match the host. (MIT) */
(() => {
  if (globalThis.thistleWatch) return; globalThis.thistleWatch = true; let mode = null, last = null, stuck = false;
  const ad = () => !!document.querySelector('.ad-showing'), film = () => [...document.querySelectorAll('video')].map(v => [v, v.clientWidth * v.clientHeight]).filter(x => x[1] > 20000).sort((a, b) => b[1] - a[1]).map(x => x[0])[0];
  const send = m => browser.runtime.sendMessage({ op: 'watch-tab', ...m }).catch(() => {});
  const tell = () => { const v = film(); if (mode === 'host' && v && !ad()) send({ url: location.href, title: document.title.slice(0, 120), t: v.currentTime, playing: !v.paused && !v.ended, rate: v.playbackRate }); };
  for (const e of ['play', 'pause', 'seeked', 'ratechange']) document.addEventListener(e, x => { if (mode === 'host' && x.target === film()) tell(); }, true);
  setInterval(() => { if (mode === 'host') tell(); else if (mode === 'guest' && last) follow(); }, 4000);
  function follow() {
    const v = film(); if (!v || ad()) return; const want = last.t + (last.playing ? (Date.now() - last.got) / 1000 * last.rate : 0); v.playbackRate = last.rate;
    if (Math.abs(v.currentTime - want) > 1.5 && (!v.duration || want < v.duration)) v.currentTime = want;
    if (last.playing && v.paused && !v.ended) v.play().then(() => { if (stuck) { stuck = false; send({ stuck }); } }, () => { if (!stuck) { stuck = true; send({ stuck }); } }); else if (!last.playing && !v.paused) v.pause();
  }
  browser.runtime.onMessage.addListener(m => { if (m.op === 'watch-mode') { mode = m.mode; last = null; if (mode === 'host') tell(); return Promise.resolve(!!film()); } if (m.op === 'watch-set' && mode === 'guest') { last = { t: m.t, playing: m.playing, rate: m.rate, got: Date.now() }; follow(); } });
})();
