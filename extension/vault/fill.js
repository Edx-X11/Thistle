/* On a phone: pick a login for the page you came from, and go back to it filled in. (MIT) */
'use strict';
const $ = id => document.getElementById(id), to = new URLSearchParams(location.search).get('for') || '', ask = (op, m) => browser.runtime.sendMessage({ op, for: to, ...m });
const say = t => { $('msg').textContent = t; }, done = () => { location.href = 'thistle:done'; };
const SAID = { user: 'Filled in the username.', none: "Couldn't find a sign-in form on that page.", moved: 'The page changed. Go back and try again.', 'wrong site': "That login isn't for this site." };
const press = (b, f) => { b.onclick = async () => { b.disabled = true; say(''); try { await f(); } catch (e) { say(e.message); if (/locked/.test(e.message)) start(); } finally { b.disabled = false; } }; };
let site = ''; try { site = new URL(to).hostname.replace(/^www\./, ''); } catch { /* said below */ }
async function start() {
  $('list').replaceChildren(); $('grab').hidden = true; $('gate').hidden = true;
  if (!site) { $('text').textContent = 'Open a website first, then press Fill password in the menu.'; return; }
  $('title').textContent = `Sign in to ${site}`; const s = await ask('vault');
  if (!s.made) { $('text').textContent = "You don't have a Vault yet. Press Vault in the menu to make one, and add or import your passwords."; return; }
  if (!s.open) { $('text').textContent = 'Your Vault is locked.'; $('gate').hidden = false; $('pw').focus(); return; }
  const l = await ask('vault-here'); $('grab').hidden = false;
  $('text').textContent = l.length ? 'Which one?' : 'There is no login for this site in your Vault.';
  $('list').replaceChildren(...l.map(e => { const b = document.createElement('button'), n = document.createElement('small'); n.textContent = e.name; b.append(e.user || e.name, n); press(b, async () => { const r = await ask('vault-fill', { id: e.id }); if (r === 'filled') done(); else say(SAID[r] || SAID.none); }); return b; }));
}
$('gate').onsubmit = async e => { e.preventDefault(); $('go').disabled = true; say(''); try { await ask('vault-open', { pw: $('pw').value }); $('pw').value = ''; await start(); } catch (x) { say(x.message); } finally { $('go').disabled = false; } };
press($('grab'), async () => { const g = await ask('vault-grab'); if (!g) { say('There is no password typed on that page yet.'); return; } await start(); say(`${g.updated ? 'Updated' : 'Saved'} ${g.name}.`); });
start().catch(e => say(e.message));
