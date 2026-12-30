'use strict';
const $ = id => document.getElementById(id);
const store = typeof browser !== 'undefined' ? { get: async k => (await browser.storage.local.get(k))[k], set: (k, v) => browser.storage.local.set({ [k]: v }) } : { get: async k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set: async (k, v) => { localStorage.setItem(k, JSON.stringify(v)); } };
const rooms = new Map(); let me, cur = null, ignored = new Set(), known = new Map();
const HELP = ['/join #room [password]   open a room (a password makes it private and encrypted)', '/part   leave this room', '/nick name   change your name', '/me waves   say what you\'re doing', '/who   who is here, with their fingerprints', '/ignore name   hide someone, /unignore name brings them back', '/clear   empty this window'];
/** Names aren't unique without a server, so remember whose key each name came with. True: a different key than before. */
function stranger(id, nick) { const k = nick.toLowerCase(); if (/^guest\d*$/.test(k)) return false; if (!known.has(k)) { known.set(k, id); if (known.size > 1000) known.delete(known.keys().next().value); store.set('patch.known', [...known]); } return known.get(k) !== id || (id !== me.id && k === me.nick.toLowerCase()); }
const hue = id => [...id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 360, 7);

function line(r, o) {
  const d = document.createElement('div'), t = document.createElement('time'); t.textContent = new Date(o.ts || Date.now()).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }); d.append(t);
  if (o.sys) { d.className = 'sys'; d.append(o.sys); }
  else {
    const n = document.createElement('span'); n.className = 'nick'; n.textContent = (o.kind === 'me' ? '* ' : '') + o.nick; n.title = 'Fingerprint ' + o.from; n.style.color = `light-dark(hsl(${hue(o.from)} 50% 34%), hsl(${hue(o.from)} 62% 76%))`; d.append(n); if (!o.own && stranger(o.from, o.nick)) { const w = document.createElement('span'); w.className = 'odd'; w.textContent = '(not who used this name before)'; d.append(w); } if (o.kind === 'me') d.classList.add('me');
    if (!o.own && me.nick.length > 1 && o.text.toLowerCase().includes(me.nick.toLowerCase())) d.classList.add('ping');
    for (const part of o.text.split(/(https?:\/\/[^\s<>"]+)/)) { if (/^https?:\/\//.test(part) && URL.canParse(part)) { const a = document.createElement('a'); a.href = part; a.textContent = part; a.target = '_blank'; a.rel = 'noopener noreferrer'; d.append(a); } else d.append(part); }
    d.dataset.from = o.from;
  }
  r.lines.push(d); if (r.lines.length > 500) r.lines.shift().remove();
  if (r === cur) { const l = $('log'), end = l.scrollHeight - l.scrollTop - l.clientHeight < 60; l.append(d); if (end || o.own) l.scrollTop = l.scrollHeight; } else if (!o.sys) { r.unread = true; tabs(); }
}
const sys = (r, s) => line(r, { sys: s });
function tabs() { $('tabs').replaceChildren(...[...rooms.values()].map(r => { const b = document.createElement('button'); b.type = 'button'; b.role = 'tab'; b.textContent = r.room.name + (r.room.aes || r.room.password ? ' (private)' : ''); b.setAttribute('aria-selected', r === cur); if (r.unread) b.className = 'new'; b.onclick = () => show(r); return b; })); }
function show(r) { cur = r; r.unread = false; $('welcome').hidden = true; $('chat').hidden = false; $('log').replaceChildren(...r.lines); $('log').scrollTop = 1e9; tabs(); state(r); $('text').focus(); }
function state(r) {
  if (r !== cur) return; const p = r.room.peers.size, s = r.room.socks.size, m = r.room.members;
  $('state').textContent = p ? `Connected to ${p} ${p === 1 ? 'browser' : 'browsers'}` : s ? 'Nobody else here yet. New people connect by themselves.' : 'Looking for a way to meet people\u2026';
  $('count').textContent = `${m.size + 1} here`;
  $('people').replaceChildren(...[[me.id, { nick: me.nick + ' (you)' }], ...m].map(([id, x]) => { const li = document.createElement('li'), c = document.createElement('code'); c.textContent = id.slice(0, 6); li.append(x.nick, c); if (id !== me.id) { const b = document.createElement('button'); b.type = 'button'; b.textContent = ignored.has(id) ? 'Stop ignoring' : 'Ignore'; b.onclick = () => ignore(id, !ignored.has(id)); li.append(b); } return li; }));
}
function ignore(id, on) { on ? ignored.add(id) : ignored.delete(id); store.set('patch.ignored', [...ignored]); if (on) for (const r of rooms.values()) { r.lines = r.lines.filter(d => d.dataset.from !== id || (d.remove(), false)); } if (cur) state(cur); }
async function join(name, pass) {
  const n = Patch.cleanRoom(name); if (!n) return 'Room names use letters, numbers, - and _.'; if (rooms.has(n)) { show(rooms.get(n)); return null; }
  const room = new Patch.Room(n, pass, me, globalThis.PATCH_OPTIONS), r = { room, lines: [], unread: false }; rooms.set(n, r);
  room.addEventListener('message', e => { if (!ignored.has(e.detail.from)) { line(r, e.detail); if (e.detail.own && !e.detail.sent) sys(r, "Nobody was connected, so that wasn't delivered."); } });
  for (const [t, f] of [['join', d => `${d.nick} joined`], ['part', d => `${d.nick} left`], ['nick', d => `${d.old} is now ${d.nick}`]]) room.addEventListener(t, e => { if (!ignored.has(e.detail.from)) sys(r, f(e.detail)); state(r); });
  room.addEventListener('state', () => state(r)); show(r); await room.join(); sys(r, `You're in ${n}. Type /help for commands.`); tabs(); return null;
}
async function command(s) {
  const [, c, rest] = /^\/(\S+)\s*(.*)$/s.exec(s) || [, '', ''], a = rest.trim(), who = n => [...cur.room.members].filter(([id, m]) => m.nick.toLowerCase() === n.toLowerCase() || (n.length >= 6 && id.startsWith(n))).map(x => x[0]);
  switch (c.toLowerCase()) {
    case 'join': { const [n, ...p] = a.split(/\s+/); const e = await join(n, p.join(' ')); if (e) sys(cur, e); break; }
    case 'part': case 'leave': { const r = cur; rooms.delete(r.room.name); r.room.leave(); const n = rooms.values().next().value; if (n) show(n); else { cur = null; $('chat').hidden = true; $('welcome').hidden = false; } break; }
    case 'nick': { const n = Patch.cleanNick(a); if (!n) return sys(cur, 'Names use letters, numbers and _ - [ ] { } | ^'); if (me.account) return sys(cur, 'An account keeps its name. Join as a guest to use another.'); me.nick = n; await store.set('patch.nick', n); for (const r of rooms.values()) { r.room.say('here', ''); sys(r, `You're now ${n}`); } state(cur); break; }
    case 'me': if (a) await cur.room.say('me', a); break;
    case 'who': case 'names': sys(cur, [`${me.nick} (you, ${me.id.slice(0, 6)})`, ...[...cur.room.members].map(([id, m]) => `${m.nick} (${id.slice(0, 6)})`)].join(', ')); break;
    case 'ignore': case 'unignore': { const ids = who(a); if (!ids.length) sys(cur, `Nobody here is called ${a || 'that'}.`); else if (ids.length > 1) sys(cur, `More than one person is called ${a}. Use a fingerprint from /who.`); else { ignore(ids[0], c === 'ignore'); sys(cur, c === 'ignore' ? `Ignoring ${a}.` : `Not ignoring ${a} any more.`); } break; }
    case 'clear': cur.lines = []; $('log').replaceChildren(); break;
    case 'help': HELP.forEach(h => sys(cur, h)); break;
    default: sys(cur, `There's no /${c} command. Try /help.`);
  }
}
const FORMS = ['signin', 'join', 'create', 'setup']; let draft = null, guest = null;
async function form(f) { $('err').textContent = ''; for (const x of FORMS) $(x).hidden = x !== f; if (f === 'join') { if (!me) me = guest ??= await Patch.Identity.load(store); $('as').textContent = me.account ? `Signed in as ${me.nick}` : ''; $('nickrow').hidden = !!me.account; $('nick').disabled = !!me.account; if (!me.account) $('nick').value = me.nick; $('backup').hidden = !me.account; $('tocreate').hidden = !!await store.get('patch.account'); } if (f === 'signin') $('hello').textContent = `Sign in as ${(await store.get('patch.account')).name}`; }
const act = (id, fn) => { $(id).onsubmit = async e => { e.preventDefault(); $('err').textContent = ''; const b = e.submitter || $(id).querySelector('.main'); b.disabled = true; try { await fn(); } catch (x) { $('err').textContent = x.message; } finally { b.disabled = false; } }; };
for (const b of document.querySelectorAll('[data-go]')) b.onclick = () => { me = me?.account ? me : null; form(b.dataset.go); };
act('join', async () => { if (!me.account) { const n = Patch.cleanNick($('nick').value); if (!n) return $('nick').focus(); me.nick = n; await store.set('patch.nick', n); } const err = await join($('room').value, $('pass').value); $('pass').value = ''; if (err) { $('room').setCustomValidity(err); $('room').reportValidity(); } });
act('signin', async () => { me = await Account.open($('inpass').value, $('incode').value, store); $('inpass').value = $('incode').value = ''; await form('join'); });
act('create', async () => { const n = Patch.cleanNick($('newname').value); if (!n || n !== $('newname').value.trim()) throw new Error('Names use letters, numbers and _ - [ ] { } | ^, up to 20.'); if ($('newpass').value !== $('newpass2').value) throw new Error("Those passwords aren't the same."); draft = await Account.begin(n, $('newpass').value); $('qr').replaceChildren(qr.svg(draft.uri, 'QR code for your authenticator app')); $('secret').textContent = draft.secret.replace(/(.{4})/g, '$1 ').trim(); $('codes').textContent = draft.codes.join('  '); await form('setup'); $('newcode').focus(); });
act('setup', async () => { me = await Account.finish(draft, $('newcode').value, store); draft = null; $('newpass').value = $('newpass2').value = $('newcode').value = ''; $('qr').replaceChildren(); $('secret').textContent = $('codes').textContent = ''; await form('join'); });
$('backup').onclick = async () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(await store.get('patch.account'), null, 1)], { type: 'application/json' })); a.download = `patch-account-${me.nick.replace(/[^\w-]/g, '')}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); };
$('restore').onclick = () => $('file').click();
$('file').onchange = async e => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; try { const a = JSON.parse(await f.text()); if (!Account.valid(a)) throw 0; await store.set('patch.account', a); await form('signin'); } catch { $('err').textContent = "That isn't a Patch account backup."; } };
$('forget').onclick = async () => { if (!confirm('Remove this account from this device? Without a backup file it is gone for good.')) return; await store.set('patch.account', null); await store.set('patch.lock', null); me = null; await form('join'); };
$('room').oninput = () => $('room').setCustomValidity('');
$('send').onsubmit = async e => { e.preventDefault(); const s = $('text').value.trim(); if (!s || !cur) return; $('text').value = ''; if (s.startsWith('/') && !s.startsWith('//')) await command(s); else await cur.room.say('msg', s.replace(/^\/\//, '/')); };
$('add').onclick = () => { $('text').value = '/join #'; $('text').focus(); };
addEventListener('pagehide', () => { for (const r of rooms.values()) r.room.leave(); });
(async () => { ignored = new Set(await store.get('patch.ignored') || []); known = new Map(await store.get('patch.known') || []); await form(await store.get('patch.account') ? 'signin' : 'join'); })();
