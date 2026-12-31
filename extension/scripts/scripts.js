'use strict';
const $ = id => document.getElementById(id), ask = m => ThistleBridgeUI(m);
const ThistleBridgeUI = m => typeof browser !== 'undefined' ? browser.runtime.sendMessage(m) : webkit.messageHandlers.thistle.postMessage(m);
const SAMPLE = `// @name   My script
// @match  *://*.example.com/*

page.css({body: {max_width: "70ch", margin: "auto"}})

page.each("h1") { |h|
    h.text = h.text.upper()
}

page.key("alt+t") { page.scroll_to(0) }
page.toast("Hello from {page.host}")
`;
let scripts = [], cur = null;
const dirty = () => cur && $('code').value !== cur.code;
async function refresh(id) { scripts = await ask({ op: 'scripts' }); cur = scripts.find(s => s.id === (id ?? cur?.id)) || null; draw(); }
function draw() {
  $('list').replaceChildren(...scripts.map(s => { const b = document.createElement('button'), n = document.createElement('small'); b.textContent = s.name || 'Unnamed script'; n.textContent = s.errors.length ? 'Needs fixing' : s.enabled ? 'On' : 'Off'; n.className = s.errors.length ? 'bad' : s.enabled ? 'on' : ''; b.append(n); b.setAttribute('aria-current', s === cur || s.id === cur?.id); b.onclick = () => { if (dirty() && !confirm('Leave without saving your changes?')) return; cur = s; open_(); }; return b; }));
  $('edit').hidden = !cur; $('empty').hidden = !!cur; if (cur) status();
}
function status() {
  $('errors').textContent = (cur.errors || []).join('\n'); $('toggle').disabled = !cur.id || cur.errors.length > 0; $('toggle').textContent = cur.enabled ? 'Turn off' : 'Turn on';
  $('needs').textContent = cur.id && !cur.errors.length ? `Can read and change pages at ${cur.match.join(', ')}.` + (cur.net.length ? ` Can talk to ${cur.net.join(', ')}.` : '') : '';
}
function open_() { $('code').value = cur.code; draw(); }
$('new').onclick = () => { if (dirty() && !confirm('Leave without saving your changes?')) return; cur = { code: SAMPLE, errors: [], enabled: false }; open_(); $('code').focus(); };
$('import').onclick = () => $('file').click();
$('file').onchange = async e => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; cur = { code: await f.text(), errors: [], enabled: false }; open_(); };
$('save').onclick = async () => { cur = await ask({ op: 'save', id: cur.id, code: $('code').value }); await refresh(cur.id); };
$('toggle').onclick = async () => { if (dirty()) { cur = await ask({ op: 'save', id: cur.id, code: $('code').value }); if (cur.errors.length) return refresh(cur.id); } await ask({ op: 'enable', id: cur.id, on: !cur.enabled }); await refresh(); };
$('delete').onclick = async () => { if (!confirm(`Delete "${cur.name || 'this script'}" and what it has saved?`)) return; if (cur.id) await ask({ op: 'delete', id: cur.id }); cur = null; await refresh(); };
$('export').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([$('code').value], { type: 'text/plain' })); a.download = (cur.name || 'script').replace(/[^\w -]+/g, '').trim() + '.rbis'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); };
$('code').onkeydown = e => { if (e.key === 'Tab' && !e.shiftKey && !e.altKey && !e.ctrlKey) { e.preventDefault(); e.target.setRangeText('    ', e.target.selectionStart, e.target.selectionEnd, 'end'); } if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); $('save').click(); } };
const STARTERS = ['calm-youtube', 'clean-links', 'reader', 'weather-key', 'links', 'quote', 'notes'];
Promise.all(STARTERS.map(async n => (await fetch(`starters/${n}.rbis`)).text())).then(l => $('starters').replaceChildren(...l.map(code => { const h = k => new RegExp(`^// @${k}\\s+(.*)$`, 'm').exec(code)[1], b = document.createElement('button'), s = document.createElement('small'); s.textContent = h('description'); b.append(h('name'), s); b.onclick = () => { cur = { code, errors: [], enabled: false }; open_(); }; return b; })));
async function logs() { const l = await ask({ op: 'logs' }); $('logs').replaceChildren(...(l.length ? l.slice(-200).reverse().map(x => { const d = document.createElement('div'), b = document.createElement('b'); b.textContent = `${new Date(x.at).toLocaleTimeString()}  ${x.name}  `; d.className = x.level; d.append(b, x.text); return d; }) : ['What your scripts print, and any mistakes, show up here.'])); }
$('refresh').onclick = logs; $('clear').onclick = async () => { await ask({ op: 'clear-logs' }); logs(); };
addEventListener('beforeunload', e => { if (dirty()) e.preventDefault(); });
refresh(); logs();
