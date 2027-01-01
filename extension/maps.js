/* Right-click an address, or a link to some other map, and see it on Thistle Maps. Only what was picked goes there, after the #, which browsers don't send to the website. (MIT) */
const MAPS = 'https://edx-x11.github.io/Thistle-Maps/';
/** Where to go for some words or a link, or null. */
const onMaps = (text, link) => { const w = String(text || '').replace(/\s+/g, ' ').trim().slice(0, 200); return link ? `${MAPS}#geo=${encodeURIComponent(link.slice(0, 1500))}` : w ? `${MAPS}#q=${encodeURIComponent(w)}` : null; };
const mapLink = u => { try { const x = new URL(u); return x.protocol === 'geo:' || (/^https?:$/.test(x.protocol) && (/(^|\.)openstreetmap\.org$|^maps\.apple\.com$/.test(x.hostname) || (/(^|\.)google\.[a-z.]{2,6}$/.test(x.hostname) && (/^maps\./.test(x.hostname) || /^\/maps/.test(x.pathname))))); } catch { return false; } };
if (browser.menus) {
  browser.menus.create({ id: 'maps-words', title: 'Find “%s” on Thistle Maps', contexts: ['selection'] });
  browser.menus.create({ id: 'maps-link', title: 'Open on Thistle Maps', contexts: ['link'], visible: false });
  browser.menus.onShown.addListener(i => { browser.menus.update('maps-link', { visible: !!i.linkUrl && mapLink(i.linkUrl) }).then(() => browser.menus.refresh()); });
  browser.menus.onClicked.addListener((i, tab) => { const u = i.menuItemId === 'maps-words' ? onMaps(i.selectionText) : i.menuItemId === 'maps-link' ? onMaps('', i.linkUrl) : null; if (u) browser.tabs.create({ url: u, ...(tab && tab.id >= 0 ? { openerTabId: tab.id } : {}) }); });
}
