'use strict';
const $ = id => document.getElementById(id), C = ChromeConvert, say = t => { $('msg').textContent = t; }; let made = null;
const why = e => /NetworkError|Failed to fetch/.test(e && e.message) ? "Couldn't reach the Chrome Web Store." : String(e && e.message || e);
async function list() { const l = await browser.thistleChrome.list(); $('mine').hidden = !l.length; $('have').replaceChildren(...l.map(x => { const li = document.createElement('li'), s = document.createElement('small'); s.textContent = x.version + (x.on ? '' : ', off'); li.append(x.name, s); return li; })); }
async function ready(work) {
  $('found').hidden = true; made = null; say('Converting…');
  try { made = await work(); } catch (e) { return say(why(e)); }
  say(''); $('name').textContent = `${made.name} ${made.version}`; const every = made.sites.some(s => /^(<all_urls>|(\*|https?):\/\/\*\/)/.test(s)), hosts = [...new Set(made.sites.map(s => (s.match(/:\/\/([^/]+)/) || [])[1]).filter(Boolean))]; $('reach').textContent = every ? 'It can read and change every site you visit.' : hosts.length ? `It can read and change ${hosts.slice(0, 8).join(', ')}${hosts.length > 8 ? ` and ${hosts.length - 8} more` : ''}.` : "It doesn't ask to read any sites."; $('notes').replaceChildren(...made.notes.map(n => { const li = document.createElement('li'); li.textContent = n; return li; })); $('fine').hidden = made.notes.length > 0; $('unsigned').hidden = made.signed; $('found').hidden = false; $('add').focus();
}
$('get').onsubmit = e => { e.preventDefault(); const id = C.idFrom($('url').value); if (!id) return say("That isn't a Chrome Web Store address. It should end in 32 letters."); ready(async () => C.make(await C.download(id), id)); };
$('pick').onclick = () => $('file').click(); $('file').onchange = () => { const f = $('file').files[0]; $('file').value = ''; if (f) ready(async () => C.make(new Uint8Array(await f.arrayBuffer()))); };
$('no').onclick = () => { made = null; $('found').hidden = true; };
$('add').onclick = async () => { const x = made; if (!x) return; $('add').disabled = true; say('Look for the question at the top of the window.'); try { const r = await browser.thistleChrome.install(x.id, x.data, false); say(r === 'installed' ? `${x.name} is installed.` : `${x.name} wasn't installed.`); if (r === 'installed') { made = null; $('found').hidden = true; } } catch (e) { say(why(e)); } $('add').disabled = false; list(); };
$('up').onclick = async () => { say('Checking…'); const l = await C.update(); say(l.length ? l.map(x => x.done === 'installed' ? `${x.name} is now ${x.to}.` : x.done === 'asks' ? `${x.name} ${x.to} wants more permissions. Convert it again to see them.` : `${x.name} couldn't update.`).join(' ') : 'Everything is up to date.'); list(); };
if (browser.thistleChrome) list(); else { $('get').hidden = $('pick').hidden = true; say('Converting Chrome extensions needs Thistle on a computer.'); }
