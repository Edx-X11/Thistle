/* What an RBIScript page script can use: page, store, http and clipboard. (MIT)
   Scripts never see real DOM objects, only these wrappers. Password and card fields read as null. */
(function (root) {
'use strict';
const R = root.RBIS, { Host, Table, fail, type, arg, sArg, fnA, str, bare, toJson, fromJson, millis } = R;
const BAD_TAGS = /^(script|iframe|frame|object|embed|base|meta|link|template|portal|applet|style)$/i;
const URL_ATTRS = /^(href|src|action|formaction|xlink:href|poster|data|ping|background|srcset)$/i;
const SECRET = e => e.type === 'password' || /^(cc-|current-password|new-password|one-time-code)/i.test(e.autocomplete || e.getAttribute && e.getAttribute('autocomplete') || '');
const el = n => n ? new Host(EL, n) : null;
const query = (r, s, all) => { try { return all ? [...r.querySelectorAll(s)] : r.querySelector(s); } catch { throw fail('ValueError', `"${s}" isn't a CSS selector this browser understands.`); } };
const big = n => BigInt(Math.round(n || 0));

function setAttr(e, k, v) {
  if (/^on/i.test(k) || /^(srcdoc|is|nonce|integrity)$/i.test(k)) throw fail('CapabilityError', `Scripts can't set the '${k}' attribute.`, /^on/i.test(k) ? 'Use el.on(:click) { |e| ... } for events.' : null);
  if (BAD_TAGS.test(e.localName)) throw fail('CapabilityError', `Scripts can't change <${e.localName}>.`);
  if (URL_ATTRS.test(k)) { let p; try { p = new URL(v, root.document.baseURI).protocol; } catch { throw fail('ValueError', `"${v}" isn't an address.`); } if (!['http:', 'https:', 'mailto:', 'tel:'].includes(p)) throw fail('CapabilityError', `Scripts can't use ${p} addresses.`); }
  e.setAttribute(k, v);
}
function listen(I, target, name, sel, f) {
  const h = ev => { if (I.stopped) return; let t = ev.target; if (sel) { t = t && t.closest ? t.closest(sel) : null; if (!t || !(target === root.document || target.contains(t))) return; } I.fire(f, new Host(EVENT, { ev, t })); };
  target.addEventListener(name, h, true);
  I.cleanup.push(() => target.removeEventListener(name, h, true));
  return new Host(LISTENER, () => target.removeEventListener(name, h, true));
}
const LISTENER = { name: 'Listener', methods: bare({ stop: r => { r(); return null; } }) };
const EVENT = { name: 'Event', props: bare({
  type: r => r.ev.type, target: r => el(r.t && r.t.nodeType === 1 ? r.t : null), key: r => r.ev.isTrusted !== undefined && r.t && SECRET(r.t) ? null : r.ev.key ?? null, x: r => big(r.ev.clientX), y: r => big(r.ev.clientY),
  ctrl: r => !!r.ev.ctrlKey, shift: r => !!r.ev.shiftKey, alt: r => !!r.ev.altKey, meta: r => !!r.ev.metaKey }),
  methods: bare({ prevent: r => { r.ev.preventDefault(); return null; }, stop: r => { r.ev.stopPropagation(); return null; } }) };
const EL = { name: 'Element', show: e => '<' + e.localName + (e.id ? '#' + e.id : '') + [...e.classList].slice(0, 3).map(c => '.' + c).join('') + '>',
  props: bare({
    text: e => SECRET(e) ? null : (e.innerText ?? e.textContent ?? ''), value: e => SECRET(e) ? null : typeof e.value === 'string' ? e.value : null, checked: e => !!e.checked, tag: e => e.localName, id: e => e.id || '', classes: e => [...e.classList],
    href: e => typeof e.href === 'string' ? e.href : null, src: e => typeof e.src === 'string' ? e.src : null, parent: e => el(e.parentElement), children: e => [...e.children].map(el), next: e => el(e.nextElementSibling), previous: e => el(e.previousElementSibling),
    visible: e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length), width: e => big(e.getBoundingClientRect().width), height: e => big(e.getBoundingClientRect().height) }),
  set: bare({
    text: (e, v) => { if (BAD_TAGS.test(e.localName)) throw fail('CapabilityError', `Scripts can't change <${e.localName}>.`); e.textContent = str(v); }, checked: (e, v) => { e.checked = R.truthy(v); },
    value: (e, v) => { e.value = str(v); e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }, href: (e, v) => setAttr(e, 'href', str(v)), src: (e, v) => setAttr(e, 'src', str(v)) }),
  methods: bare({
    find: (e, a) => el(query(e, sArg(a, 0))), all: (e, a) => query(e, sArg(a, 0), true).map(el), closest: (e, a) => { const s = sArg(a, 0); query(e, s); return el(e.closest(s)); }, matches: (e, a) => { const s = sArg(a, 0); query(e, s); return e.matches(s); },
    attr: (e, a) => { const k = sArg(a, 0); if (a.pos.length > 1) { if (a.pos[1] === null) e.removeAttribute(k); else setAttr(e, k, str(a.pos[1])); return null; } return SECRET(e) && /^value$/i.test(k) ? null : e.getAttribute(k); },
    hide: e => { e.style.setProperty('display', 'none', 'important'); return null; }, show: e => { e.style.removeProperty('display'); return null; }, remove: e => { e.remove(); return null; }, click: e => { e.click(); return null; }, focus: e => { e.focus(); return null; }, scroll_to: e => { e.scrollIntoView({ block: 'center', behavior: 'smooth' }); return null; },
    add_class: (e, a) => { e.classList.add(...a.pos.map(str)); return null; }, remove_class: (e, a) => { e.classList.remove(...a.pos.map(str)); return null; }, toggle_class: (e, a) => e.classList.toggle(sArg(a, 0)), has_class: (e, a) => e.classList.contains(sArg(a, 0)),
    style: (e, a) => { if (a.named.size) { for (const [k, v] of a.named) e.style.setProperty(k.replace(/_/g, '-'), str(v)); return null; } const k = sArg(a, 0).replace(/_/g, '-'); if (a.pos.length > 1) { e.style.setProperty(k, str(a.pos[1])); return null; } return root.getComputedStyle(e).getPropertyValue(k); },
    add: (e, a) => {
      const tag = sArg(a, 0); if (!/^[a-z][a-z0-9-]*$/i.test(tag)) throw fail('ValueError', `"${tag}" isn't an element name.`); if (BAD_TAGS.test(tag)) throw fail('CapabilityError', `Scripts can't add <${tag}>.`, /^style$/i.test(tag) ? 'Use page.css("...") for styles.' : null);
      const n = root.document.createElement(tag);
      for (const [k, v] of a.named) { if (k === 'text') n.textContent = str(v); else if (k === 'class') n.className = str(v); else if (k !== 'at') setAttr(n, k.replace(/_/g, '-'), str(v)); }
      if (a.pos.length > 1) n.textContent = sArg(a, 1);
      const at = a.named.get('at'), w = at ? str(at.name ?? at) : 'end', pos = { end: 'beforeend', start: 'afterbegin', before: 'beforebegin', after: 'afterend' }[w]; if (!pos) throw fail('ValueError', 'at: is :end, :start, :before or :after.');
      e.insertAdjacentElement(pos, n); return el(n); },
    on: (e, a, I) => listen(I, e, evName(a), a.pos.length > (a.block ? 1 : 2) ? sArg(a, 1) : null, a.block || fnA(a, a.pos.length - 1)) }) };
/** page.css('p { color: red }') or page.css({"p, li": {color: "red", font_size: "18px"}}). In "..." strings { } inserts a value. */
const css = v => { if (!(v instanceof Table)) return str(v); const safe = x => str(x).replace(/[{};]/g, ' '); return [...v.map].map(([sel, d]) => { if (!(d instanceof Table)) throw type(`page.css needs a table of styles for "${str(sel)}", like {color: "red"}.`); return `${safe(sel)} { ${[...d.map].map(([k, x]) => `${safe(k).replace(/_/g, '-')}: ${safe(x)}`).join('; ')} }`; }).join('\n'); };
const evName = a => { const v = arg(a, 0); return str(v.name && !(typeof v === 'string') ? v.name : v); };

/** page.grab(".product", {name: "h3", price: ".price", link: "a@href"}): a table of values for each match. "@name" at the end reads an attribute. */
const grab = (doc, sel, want) => {
  const get = (e, v) => { v = str(v); const m = /^([^@]*)@([\w-]+)$/.exec(v), s = (m ? m[1] : v).trim(), n = s ? query(e, s) : e; if (!n || SECRET(n)) return null; if (!m) return (n.innerText ?? n.textContent ?? '').trim(); const k = m[2].toLowerCase(); return /^(href|src)$/.test(k) && typeof n[k] === 'string' && n.hasAttribute(k) ? n[k] : n.getAttribute(k); };
  return query(doc, sel, true).map(e => Table.of(Object.fromEntries([...want.map].map(([k, v]) => [str(k), get(e, v)]))));
};
/** Rows from page.grab, or a list of lists, as text a spreadsheet opens. */
const sheet = l => { if (!Array.isArray(l)) throw type('page.csv needs a list, like the one page.grab gives.'); const show = v => v === null || v === undefined ? '' : str(v), heads = []; for (const r of l) if (r instanceof Table) for (const k of r.map.keys()) if (!heads.includes(k)) heads.push(k); return root.ThistleKeep.csv([...(heads.length ? [heads.map(show)] : []), ...l.map(r => r instanceof Table ? heads.map(k => show(r.map.get(k))) : Array.isArray(r) ? r.map(show) : [show(r)])]); };

/** bridge.send({op, ...}) talks to the browser: 'http', 'store.get', 'store.set', 'store.keys', 'log'. */
function installPage(I, script, bridge) {
  const doc = root.document, send = m => bridge.send({ ...m, script: script.id });
  I.cleanup = [];
  const live = f => { const g = () => f(); g.live = true; return g; };
  const page = {
    url: live(() => root.location.href), host: live(() => root.location.hostname), path: live(() => root.location.pathname), title: live(() => doc.title), selection: live(() => String(root.getSelection() || '')), body: live(() => el(doc.body)), dark: live(() => root.matchMedia('(prefers-color-scheme: dark)').matches), markdown: live(() => root.ThistleKeep.markdown()),
    set_title: a => { doc.title = sArg(a, 0); return null; }, find: a => el(query(doc, sArg(a, 0))), all: a => query(doc, sArg(a, 0), true).map(el),
    grab: a => { const w = arg(a, 1); if (!(w instanceof Table)) throw type('page.grab needs a table of what to take, like {name: "h3", link: "a@href"}.'); return grab(doc, sArg(a, 0), w); }, csv: a => sheet(arg(a, 0)),
    css: a => { const s = doc.createElement('style'); s.textContent = css(arg(a, 0)); (doc.head || doc.documentElement).append(s); I.cleanup.push(() => s.remove()); return new Host(LISTENER, () => s.remove()); },
    on: a => listen(I, doc, evName(a), a.pos.length > (a.block ? 1 : 2) ? sArg(a, 1) : null, a.block || fnA(a, a.pos.length - 1)),
    // each element that matches now, and every one that turns up later, once each
    each: a => { const s = sArg(a, 0), f = fnA(a, 1), seen = new WeakSet(); let due = false; const go = () => { due = false; if (I.stopped) return; for (const n of query(doc, s, true)) if (!seen.has(n)) { seen.add(n); I.fire(f, el(n)); } }; go(); const mo = new MutationObserver(() => { if (!due) { due = true; setTimeout(go, 50); } }); mo.observe(doc.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'id'] }); I.cleanup.push(() => mo.disconnect()); return new Host(LISTENER, () => mo.disconnect()); },
    wait: function* (a) { const s = sArg(a, 0), t = a.pos[1] ?? a.named.get('timeout'), end = Date.now() + (t == null ? 10000 : millis(t)); for (;;) { const n = query(doc, s); if (n) return el(n); if (Date.now() > end) throw fail('TimeoutError', `Nothing matching "${s}" turned up.`); yield new Promise(r => setTimeout(r, 100)); if (I.stopped) throw fail('Error', 'The script was stopped.'); } },
    key: a => { const want = sArg(a, 0).toLowerCase().split('+').map(x => x.trim()), k = want.pop(), f = fnA(a, 1); return listen(I, doc, 'keydown', null, new R.Nat('key', function* (x) { const e = x.pos[0].raw.ev; if (typeof e.key === 'string' && e.key.toLowerCase() === k && ['ctrl', 'shift', 'alt', 'meta'].every(m => e[m + 'Key'] === want.includes(m))) { e.preventDefault(); return yield* I.call(f, x.pos[0]); } return null; })); },
    toast: a => { const h = doc.createElement('div'), r = h.attachShadow({ mode: 'closed' }), b = doc.createElement('div'); b.textContent = sArg(a, 0).slice(0, 500); b.style.cssText = 'position:fixed;z-index:2147483647;right:20px;bottom:20px;max-width:min(360px,80vw);padding:12px 16px;border-radius:10px;font:14px/1.45 system-ui,sans-serif;background:#24131b;color:#f1dfe3;border:1px solid #4a2735;box-shadow:0 8px 28px #0008'; r.append(b); (doc.body || doc.documentElement).append(h); setTimeout(() => h.remove(), 4000); return null; },
    scroll_to: a => { root.scrollTo({ top: Number(arg(a, 0)), behavior: 'smooth' }); return null; }, stop: () => { I.stop(); return null; } };
  I.addModule('page', page, true);
  I.addModule('store', { // each script has its own
    get: function* (a) { const r = yield send({ op: 'store.get', key: sArg(a, 0) }); return r == null ? a.pos[1] ?? null : fromJson(r); }, set: function* (a) { const v = toJson(arg(a, 1)); if (v.length > 1e6) throw fail('StateError', 'One saved value can be up to 1 MB.'); yield send({ op: 'store.set', key: sArg(a, 0), value: v }); return a.pos[1]; },
    remove: function* (a) { yield send({ op: 'store.set', key: sArg(a, 0), value: null }); return null; }, keys: function* () { return [...(yield send({ op: 'store.keys' }))]; } }, true);
  const RES = { name: 'Response', props: bare({ status: r => BigInt(r.status), ok: r => r.status >= 200 && r.status < 300, text: r => r.text, body: r => r.text, headers: r => Table.of(r.headers || {}) }), methods: bare({ json: r => fromJson(r.text) }) };
  const http = m => function* (a) {
    let u; try { u = new URL(sArg(a, 0), root.location.href); } catch { throw fail('HttpError', `"${a.pos[0]}" isn't an address.`); }
    if (!root.ThistleMeta.netAllowed(script.net, u)) throw fail('CapabilityError', `This script may not talk to ${u.hostname}.`, `Add this line at the top of it: // @net ${u.hostname}`);
    const h = a.named.get('headers'), hs = {}; if (h instanceof Table) for (const [k, v] of h.map) hs[str(k)] = str(v);
    let b = a.named.get('body') ?? a.named.get('data') ?? a.pos[1] ?? null; if (b !== null && typeof b !== 'string') { b = toJson(b); hs['Content-Type'] ??= 'application/json'; }
    let r; try { r = yield send({ op: 'http', method: m, url: u.href, headers: hs, body: m === 'GET' ? null : b }); } catch (e) { throw fail('HttpError', `Can't reach ${u.hostname}: ${e && e.message || e}`); }
    if (r.error) throw fail('HttpError', r.error); return new Host(RES, r); };
  I.addModule('http', { get: http('GET'), post: http('POST'), put: http('PUT'), delete: http('DELETE') }, true);
  I.addModule('clipboard', { copy: function* (a) { try { yield root.navigator.clipboard.writeText(sArg(a, 0)); } catch { throw fail('CapabilityError', 'The browser only lets a script copy right after a click or key press.'); } return null; } }, true);
  I.addModule('browser', { name: 'Thistle' }, true); Object.assign(I.mods.browser.m, { page: I.mods.page, store: I.mods.store, http: I.mods.http, clipboard: I.mods.clipboard });
}

/** Runs every script that matches this page. */
function boot(scripts, bridge) {
  const running = [];
  for (const s of scripts) {
    if (!root.ThistleMeta.matches(s, root.location.href)) continue;
    const log = (level, text) => { try { Promise.resolve(bridge.send({ op: 'log', script: s.id, level, text: String(text).slice(0, 4000), url: root.location.origin })).catch(() => {}); } catch {} };
    const I = new R.Interp({ print: t => log('print', t.replace(/\n$/, '')), error: e => log('error', `${e.kind}: ${e.message}` + (e.line ? ` (line ${e.line})` : '') + (e.hint ? `\n${e.hint}` : '')) });
    installPage(I, s, bridge); running.push(I);
    const go = () => { try { const r = I.run(s.code); if (r instanceof Promise) r.catch(e => I.report(e)); } catch (e) { I.report(e); } };
    if (s.run === 'start' || root.document.readyState !== 'loading') go(); else root.document.addEventListener('DOMContentLoaded', go, { once: true });
  }
  return { stop() { for (const I of running) { I.stop(); for (const f of I.cleanup) f(); } } };
}
root.ThistlePage = { boot, installPage };
})(globalThis);
