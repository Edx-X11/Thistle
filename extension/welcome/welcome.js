'use strict';
const $ = id => document.getElementById(id), ask = m => browser.runtime.sendMessage(m), steps = [...document.querySelectorAll('section')]; let at = 0;
function go(n) { at = Math.max(0, Math.min(steps.length - 1, n)); steps.forEach((s, i) => { s.hidden = i !== at; }); $('where').textContent = `${at + 1} of ${steps.length}`; $('back').hidden = !at; $('next').textContent = at === steps.length - 1 ? 'Start browsing' : at ? 'Next' : 'Set it up'; const h = steps[at].querySelector('h1'); h.tabIndex = -1; h.focus({ preventScroll: true }); scrollTo(0, 0); }
$('back').onclick = () => go(at - 1); $('next').onclick = async () => { if (at < steps.length - 1) return go(at + 1); await browser.tabs.create({}); close(); };
const press = (box, b) => { for (const x of box.querySelectorAll('button')) x.setAttribute('aria-pressed', x === b); };
async function looks() {
  const S = await ask({ op: 'moods' }), made = new Map(S.moods.map(m => [m.name, m.id])), all = [{ name: 'E_DX Rose' }, ...await Promise.all(S.starters.map(async n => { const code = await (await fetch(`../mood/starters/${n}.rbis`)).text(); return { code, name: /@name (.+)/.exec(code)[1] }; }))];
  for (const x of all) {
    const b = document.createElement('button'), c = document.createElement('canvas'), t = document.createElement('span'); c.width = 320; c.height = 200; t.textContent = x.name; const g = c.getContext('2d');
    if (x.code) { const r = await ask({ op: 'mood-try', code: x.code }); MoodDraw.paint(g, 320, 200, r.picture.kind, r.picture); g.fillStyle = r.colors.bar; g.fillRect(0, 0, 320, 26); g.fillStyle = r.colors.accent; g.fillRect(10, 11, 34, 4); } else { g.fillStyle = '#24131b'; g.fillRect(0, 0, 320, 200); g.fillStyle = '#160c12'; g.fillRect(0, 0, 320, 26); g.fillStyle = '#c46b78'; g.fillRect(10, 11, 34, 4); }
    b.append(c, t); const on = x.code ? made.get(x.name) && made.get(x.name) === S.current : !S.current; b.setAttribute('aria-pressed', !!on);
    b.onclick = async () => { press($('looks'), b); let id = ''; if (x.code) { id = made.get(x.name); if (!id) { id = (await ask({ op: 'mood-save', code: x.code })).id; made.set(x.name, id); } } await ask({ op: 'mood-use', id }); }; $('looks').append(b);
  }
  $('sounds').checked = !S.quiet; $('sounds').onchange = () => ask({ op: 'mood-quiet', on: !$('sounds').checked });
}
async function levels() { const now = (await ask({ op: 'desk' })).level; for (const [k, n, t] of [['light', 'Light', 'Blocks known trackers in private windows only. For when sites keep breaking.'], ['balanced', 'Balanced', 'Blocks trackers everywhere and keeps sites\' cookies apart. Right for most people.'], ['strict', 'Strict', 'Makes you harder to recognise as well. Some sites will look odd, and Patch chat connects less easily.']]) { const b = document.createElement('button'), s = document.createElement('small'); s.textContent = t; b.append(n, s); b.setAttribute('aria-pressed', k === now); b.onclick = () => { press($('levels'), b); ask({ op: 'level', level: k }); }; $('levels').append(b); } }
$('bring').onclick = () => browser.thistleHome.bring(); $('vault').onclick = () => browser.tabs.create({ url: browser.runtime.getURL('vault/vault.html') });
const main = is => { if (is) { $('main').disabled = true; $('mainnote').textContent = 'Done. Thistle is your main browser'; } }; $('main').onclick = async () => { const is = await browser.thistleHome.main(true); if (is) main(true); else $('mainnote').textContent = "Your system decides this one. Choose Thistle in its default apps settings"; };
if (browser.thistleHome) browser.thistleHome.main(false).then(main, () => {}); else $('bring').hidden = $('main').hidden = true;
go(0); looks(); levels();
