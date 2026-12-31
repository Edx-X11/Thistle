/* Thistle View: every open tab as a picture, and the ones you closed. (MIT) */
"use strict";
{
  const { PageThumbs } = ChromeUtils.importESModule("resource://gre/modules/PageThumbs.sys.mjs");
  const { SessionStore } = ChromeUtils.importESModule("resource:///modules/sessionstore/SessionStore.sys.mjs");
  const $ = id => document.getElementById(id), win = window.browsingContext.topChromeWindow, { gBrowser } = win, cards = new Map();
  const make = (tag, props, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
  const NO_ICON = "chrome://global/skin/icons/defaultFavicon.svg", icon = src => { const i = make("img", { alt: "", src: src || NO_ICON }); i.onerror = () => { i.onerror = null; i.src = NO_ICON; }; return i; };
  const site = uri => { try { return uri.scheme.startsWith("http") ? uri.host.replace(/^www\./, "") : uri.scheme === "moz-extension" ? "Thistle" : uri.spec.slice(0, 60); } catch { return uri.spec.slice(0, 60); } };
  const ours = t => t !== win.FirefoxViewHandler.tab && t.linkedBrowser !== window.browsingContext.embedderElement;

  async function picture(tab, canvas) {
    if (tab.hasAttribute("pending") || !tab.linkedPanel) return false; // resting: it would have to load first
    try { await (PageThumbs.captureTabPreviewThumbnail ? PageThumbs.captureTabPreviewThumbnail(tab.linkedBrowser, canvas) : PageThumbs.captureToCanvas(tab.linkedBrowser, canvas)); return true; } catch { return false; }
  }
  function card(tab) {
    const canvas = make("canvas", { width: 480, height: 300, hidden: true }), big = icon(tab.image), small = icon(tab.image), name = make("b"), where = make("small");
    const go = make("button", { className: "go", type: "button" }, make("div", { className: "shot" }, big, canvas), make("div", { className: "name" }, small, name, where)), shut = make("button", { className: "shut", type: "button", title: "Close tab", textContent: "\u00d7" }), box = make("div", { className: "tab" }, go, shut);
    go.onclick = () => { if (tab.hidden) gBrowser.showTab(tab); gBrowser.selectedTab = tab; };
    go.onauxclick = e => { if (e.button === 1) gBrowser.removeTab(tab, { animate: false }); };
    shut.onclick = () => gBrowser.removeTab(tab, { animate: false });
    return { box, tell() { const t = tab.label || "New tab"; name.textContent = t; where.textContent = site(tab.linkedBrowser.currentURI); go.title = t; shut.setAttribute("aria-label", `Close ${t}`); for (const i of [big, small]) { const src = tab.image || NO_ICON; if (i.src !== src) i.src = src; } box.classList.toggle("here", tab === last); },
      async shoot() { const next = canvas.cloneNode(); if (await picture(tab, next)) { canvas.getContext("2d").drawImage(next, 0, 0); canvas.hidden = false; } }, words: () => `${tab.label} ${tab.linkedBrowser.currentURI.spec}`.toLowerCase() };
  }
  const plus = make("button", { className: "new", type: "button", textContent: "New tab" }); plus.onclick = () => win.BrowserCommands ? win.BrowserCommands.openTab() : win.BrowserOpenTab();
  let last = null;

  function closed() {
    let list = []; try { list = SessionStore.getClosedTabDataForWindow ? SessionStore.getClosedTabDataForWindow(win) : SessionStore.getClosedTabData(win); } catch {}
    $("closed").replaceChildren(...list.slice(0, 12).map((c, n) => {
      const mins = Math.max(0, Math.round((Date.now() - c.closedAt) / 60000)), b = make("button", { type: "button" }, icon(c.image || c.icon), make("span", { textContent: c.title || "Untitled" }), make("small", { textContent: mins < 1 ? "just now" : mins < 60 ? `${mins} min ago` : mins < 1440 ? `${Math.round(mins / 60)} h ago` : `${Math.round(mins / 1440)} days ago` }));
      b.title = "Open it again"; b.onclick = () => { SessionStore.undoCloseTab(win, n); }; return make("li", {}, b);
    }));
    $("recentlyclosed").hidden = !list.length || !!$("find").value.trim();
  }
  function draw() {
    const all = [...gBrowser.tabs].filter(ours), want = $("find").value.trim().toLowerCase(); last = all.filter(t => !t.hidden).reduce((a, b) => (a && a.lastAccessed > b.lastAccessed ? a : b), null);
    for (const t of cards.keys()) if (!all.includes(t)) cards.delete(t);
    for (const t of all) { if (!cards.has(t)) cards.set(t, card(t)); cards.get(t).tell(); }
    const hit = all.filter(t => !want || cards.get(t).words().includes(want)), near = hit.filter(t => !t.hidden), far = hit.filter(t => t.hidden);
    const put = (g, l) => { if (g.children.length !== l.length || l.some((e, i) => g.children[i] !== e)) g.replaceChildren(...l); };
    put($("tabs"), [...near.map(t => cards.get(t).box), ...(want ? [] : [plus])]); put($("away"), far.map(t => cards.get(t).box));
    $("others").hidden = !far.length; $("open").hidden = !!want && !near.length; $("none").hidden = !want || !!hit.length; $("count").textContent = `${near.length} open ${near.length === 1 ? "tab" : "tabs"}`; closed();
  }
  let queued = 0; const soon = () => { if (!queued && document.visibilityState === "visible") queued = requestAnimationFrame(() => { queued = 0; draw(); }); };
  async function shoot() { for (const [t, c] of [...cards]) { if (document.visibilityState !== "visible") return; if (cards.has(t)) await c.shoot(); } document.documentElement.dataset.ready = "yes"; } // one at a time, so a hundred tabs don't stutter
  const show = () => { if (document.visibilityState !== "visible") return; draw(); shoot(); };
  const EVENTS = ["TabOpen", "TabClose", "TabMove", "TabShow", "TabHide", "TabAttrModified"]; for (const e of EVENTS) gBrowser.tabContainer.addEventListener(e, soon);
  addEventListener("unload", () => { for (const e of EVENTS) gBrowser.tabContainer.removeEventListener(e, soon); });
  document.addEventListener("visibilitychange", show); $("find").oninput = draw;
  $("history").onclick = () => win.PlacesCommandHook.showPlacesOrganizer("History");
  show(); if (/^#(recentlyclosed|history)$/.test(location.hash)) $("recentlyclosed").scrollIntoView();
}
