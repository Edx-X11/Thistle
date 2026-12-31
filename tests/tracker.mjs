// A tiny WebTorrent tracker for the tests: hands offers to other peers in the room and answers back.
import { createRequire } from 'module';
const require = createRequire(import.meta.url); let ws; try { ws = require('ws'); } catch { ws = createRequire('/opt/npm-tools/node_modules/')('ws'); }
export function tracker(port) {
  const s = new ws.WebSocketServer({ port }), rooms = new Map();
  s.on('connection', c => { c.on('message', d => { const m = JSON.parse(d); const r = rooms.get(m.info_hash) || rooms.set(m.info_hash, new Map()).get(m.info_hash); r.set(m.peer_id, c); c.on('close', () => r.delete(m.peer_id));
    if (m.answer) { r.get(m.to_peer_id)?.send(JSON.stringify({ action: 'announce', info_hash: m.info_hash, peer_id: m.peer_id, offer_id: m.offer_id, answer: m.answer })); return; }
    const others = [...r].filter(([id, x]) => id !== m.peer_id && x.readyState === 1); (m.offers || []).forEach((o, i) => { if (others[i]) others[i][1].send(JSON.stringify({ action: 'announce', info_hash: m.info_hash, peer_id: m.peer_id, offer_id: o.offer_id, offer: o.offer })); }); }); });
  return s;
}
/** And a tiny Nostr relay: passes events with a wanted tag to everyone listening, after checking their number. */
export function relay(port) {
  const s = new ws.WebSocketServer({ port }), want = new Map();
  s.on('connection', c => { c.on('message', d => { const m = JSON.parse(d); if (m[0] === 'REQ') { want.set(c, m); c.send(JSON.stringify(['EOSE', m[1]])); } if (m[0] === 'EVENT') { const e = m[1]; s.last = e; c.send(JSON.stringify(['OK', e.id, true, ''])); for (const [x, q] of want) if (x.readyState === 1 && q[2].kinds.includes(e.kind) && e.tags.some(t => t[0] === 't' && q[2]['#t'].includes(t[1]))) x.send(JSON.stringify(['EVENT', q[1], e])); } }); c.on('close', () => want.delete(c)); });
  return s;
}
