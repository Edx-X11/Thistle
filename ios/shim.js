/* On iOS there are no browser extensions like the desktop's, so this gives Thistle's own pages the few parts of the
   extension API they use. Storage goes to the app; the background files run inside each page. (MIT) */
'use strict';
{
  const app = m => webkit.messageHandlers.thistle.postMessage(m), L = [], K = Object.keys;
  const local = {
    get: async k => { const all = await app({ op: 'all' }), out = {}, want = k == null ? K(all) : typeof k === 'string' ? [k] : Array.isArray(k) ? k : K(k); for (const x of want) { if (Object.hasOwn(all, x)) out[x] = JSON.parse(all[x]); else if (k && typeof k === 'object' && !Array.isArray(k)) out[x] = k[x]; } return out; },
    set: o => app({ op: 'set', values: Object.fromEntries(Object.entries(o).map(([k, v]) => [k, JSON.stringify(v ?? null)])) }),
    remove: k => app({ op: 'set', values: Object.fromEntries([k].flat().map(x => [x, null])) }),
  };
  const net = globalThis.fetch.bind(globalThis);
  globalThis.browser = {
    storage: { local }, tabs: { query: async () => { const u = new URLSearchParams(location.search).get('for'); return u ? [{ id: 1, url: u, active: true }] : []; }, executeScript: async (id, o) => [await app({ op: 'run', code: o.code })] }, browserAction: {}, contentScripts: { register: async () => ({ unregister() {} }) },
    runtime: { getURL: p => location.origin + '/' + p, getManifest: () => ({ version: '0' }), onMessage: { addListener: f => L.push(f) },
      sendMessage: async m => { if (m.op === 'logs' || m.op === 'clear-logs') return app(m); for (const f of L) { const r = await f(m, { url: location.origin + '/' }); if (r !== undefined) return r; } return null; } },
  };
  // pages on other sites are fetched by the app, which cross-site rules don't bind; Thistle's own files were built in
  globalThis.fetch = async (u, o) => { const url = String(u); if (Object.hasOwn(globalThis.FILES || {}, url)) return new Response(FILES[url]); if (!/^https?:/.test(url)) return net(u, o); const r = await app({ op: 'fetch', url }); if (r.error) throw new TypeError(r.error); const x = new Response(r.text, { status: r.status, headers: { 'content-type': r.headers['content-type'] || 'text/plain' } }); Object.defineProperty(x, 'url', { value: r.url }); return x; };
}
