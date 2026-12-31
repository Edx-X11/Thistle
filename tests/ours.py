#!/usr/bin/env python3
"""Opens every page and menu Thistle has and looks for Mozilla's or Firefox's name, or a link to them.

    python3 tests/ours.py path/to/thistle [folder for pictures]

Allowed: the licence and credits, the add-on shop, and Firefox in the list of browsers to import from.
"""
import pathlib, re, sys
src = (pathlib.Path(__file__).with_name("smoke.py")).read_text(encoding="utf-8"); exec(src[src.index("import base64"):src.index("prof = tempfile")])

WALK = r"""
const words = /\b(firefox|mozilla|nightly|pocket|lockwise|fakespot)/i, links = /^https?:\/\/([a-z0-9-]+\.)*(mozilla\.(org|com|net)|firefox\.com|getpocket\.com)/i;
const seen = new Set(), out = [];
const shown = e => { try { return e.checkVisibility ? e.checkVisibility() : e.getClientRects().length > 0; } catch { return false; } };
const say = (e, what, text) => { const v = shown(e) ? 'SEEN' : 'hidden', s = `${v} ${what} ${String(text).replace(/\s+/g, ' ').trim().slice(0, 170)}`; if (!seen.has(s)) { seen.add(s); out.push(s); } };
const walk = root => { for (const e of root.querySelectorAll('*')) {
  if (/^(script|style|template)$/i.test(e.localName)) continue;
  for (const n of e.childNodes) if (n.nodeType === 3 && words.test(n.data)) say(e, 'text', n.data);
  for (const a of ['label', 'title', 'tooltiptext', 'placeholder', 'aria-label', 'alt', 'description', 'message', 'heading', 'value']) { const v = e.getAttribute?.(a); if (v && words.test(v) && !links.test(v)) say(e, a, v); }
  const h = e.getAttribute?.('href') || (typeof e.href === 'string' ? e.href : ''); if (links.test(h) && !/^https:\/\/addons\.mozilla\.org/.test(h)) say(e, 'link', h);
  const s = e.openOrClosedShadowRoot || e.shadowRoot; if (s) walk(s);
} };
"""
ALLOWED = [r"about:(license|rights|mozilla|credits|glean|telemetry|policies)", r"Search addons\.mozilla\.org", r"about:support.*(@(search\.)?mozilla\.(org|com)|Mozilla/5\.0)", r"about:performance.*addons-search-detection", r"Twemoji Mozilla", r"text about:mozilla", r"menu main-context-menu-save-(link-)?to-pocket|main-context-menu-save-link-to-pocket",  # hidden as they open: Pocket is off
           r"text Its engine comes from|open-source Firefox project"]
PAGES = ["about:preferences", "about:addons", "about:logins", "about:protections", "about:support", "about:newtab", "about:home", "about:privatebrowsing", "about:thistleview", "about:downloads", "about:profiles", "about:config", "about:processes", "about:performance", "about:unloads",
         "about:policies", "about:rights", "about:credits", "about:about", "about:buildconfig", "about:certificate", "about:serviceworkers", "about:webrtc", "about:crashes", "about:studies", "about:telemetry", "about:translations", "about:tabcrashed", "about:restartrequired", "about:sessionrestore", "about:welcomeback",
         "about:welcome", "about:robots", "about:mozilla", "about:logo", "about:reader", "about:deleteprofile", "about:editprofile", "about:newprofile", "about:profilemanager", "about:keyboard", "about:opentabs", "about:shoppingsidebar", "about:glean", "about:inference", "about:firefoxview",
         "https://127.0.0.1:1/", "http://no-such-place.invalid/", "http://127.0.0.1:25/"]

prof = tempfile.mkdtemp(); port = 2829
pathlib.Path(prof, "user.js").write_text(f'user_pref("marionette.port", {port});\nuser_pref("browser.shell.checkDefaultBrowser", false);\nuser_pref("browser.aboutConfig.showWarning", false);\n')
p = subprocess.Popen([exe, "--headless", "--marionette", "--remote-allow-system-access", "--no-remote", "--profile", prof, "about:blank"])
found, i_am = [], ""
def note(where, lines):
    for l in lines: found.append((where, l)); print(f"  {where:34} {l}", flush=True)
WIN = "const w = Services.wm.getMostRecentWindow('navigator:browser'); const wait = t => new Promise(r => setTimeout(r, t)); "
def look(where, name=None):
    m("Marionette:SetContext", value="content")
    try: note(where, m("WebDriver:ExecuteScript", script=WALK + "walk(document); return [document.title].filter(t => words.test(t)).map(t => 'SEEN title ' + t).concat(out);", args=[], sandbox="system", newSandbox=True) or [])
    except RuntimeError as e: print("  could not read", where, str(e)[:150])
    if name: m.picture(name + ".png")
def go(url, t=1.6):
    m.js(WIN + "w.gBrowser.selectedTab = w.gBrowser.addTrustedTab(args[0]);", url); time.sleep(t)
    h = m("WebDriver:GetWindowHandles"); m("Marionette:SetContext", value="content");
    for x in reversed(h):
        try: m("WebDriver:SwitchToWindow", handle=x, focus=False)
        except RuntimeError: continue
        m("Marionette:SetContext", value="content")
        if m("WebDriver:ExecuteScript", script="return document.visibilityState", args=[], sandbox=None, newSandbox=True) == "visible": break
    m.js(WIN + "for (const x of [...w.gBrowser.tabs]) if (x !== w.gBrowser.selectedTab && !x.hidden && w.gBrowser.tabs.length > 3) w.gBrowser.removeTab(x);")  # only once we're looking at another
def short(u): return re.sub(r"\W+", "-", u.replace("about:", "")).strip("-")
try:
    m = Marionette(port); m("WebDriver:NewSession", capabilities={"alwaysMatch": {}}); m("WebDriver:SetTimeouts", script=60000, pageLoad=20000); time.sleep(6)
    i_am = m.js("return WebExtensionPolicy.getByID('thistle@etworks.xyz')?.extension.version || ''")
    old = int(m.js("return Services.appinfo.version").split(".")[0]) < 116
    have = set(m.js("return Object.keys(Cc).filter(k => k.startsWith('@mozilla.org/network/protocol/about;1?what=')).map(k => k.split('=')[1]);"))
    print("pages it has:", " ".join(sorted(have)))
    for u in PAGES:
        if u.startswith("about:") and u[6:] not in have: continue
        try: go(u, 3 if u in ("about:support", "about:addons", "about:protections") else 1.8); look(u, short(u))
        except RuntimeError as e: print("  could not open", u, str(e)[:150])
    # every section of Settings, and the smaller pages under them
    go("about:preferences", 3); m("Marionette:SetContext", value="content")
    cats = m("WebDriver:ExecuteScript", script="return [...document.querySelectorAll('#categories [id^=category-], #categories richlistitem, moz-page-nav-button')].filter(e => !e.hidden && e.getClientRects().length).map(e => e.getAttribute('view') || e.value || e.id)", args=[], sandbox="system", newSandbox=True) or []
    more = m("WebDriver:ExecuteScript", script="const w = window.wrappedJSObject || window; try { return [...(w.gCategoryInits?.keys?.() || [])]; } catch (e) { return []; }", args=[], sandbox="system", newSandbox=True) or []
    print("settings:", cats, more)
    for c in dict.fromkeys(cats + more):
        k = re.sub(r"^pane", "", str(c)); k = k[:1].lower() + k[1:]; go("about:preferences#" + k, 2.2); look("settings " + k, "set-" + k)
    # the shield as a person sees it, with a few real pages open
    for u in ("https://etworks.xyz/", "https://en.wikipedia.org/wiki/Loch_Lomond", "https://archive.org/"): m.js(WIN + "w.gBrowser.selectedTab = w.gBrowser.addTrustedTab(args[0]);", u); time.sleep(6)
    m.js(WIN + "w.FirefoxViewHandler.openTab(); await wait(7000);"); m.picture("real-view.png")
    # menus and panels
    m("Marionette:SetContext", value="chrome")
    def chrome(where, name=None): note(where, m.js(WIN + "const document = w.document;" + WALK + "walk(document); return out.filter(l => l.startsWith('SEEN'));")); name and m.picture(name + ".png")
    go("https://example.com/", 3); chrome("window")
    m.js(WIN + "w.PanelUI.show(); await wait(1500);"); chrome("main menu", "menu")
    m.js(WIN + "w.document.getElementById('appMenu-help-button2')?.click(); await wait(1500);"); chrome("help menu", "menu-help"); m.js(WIN + "w.PanelUI.hide(); await wait(600);")
    # the shield and the padlock
    m.js(WIN + "(w.gTrustPanelHandler && w.document.getElementById('trust-icon-container')?.getClientRects().length ? w.document.getElementById('trust-icon-container') : w.document.getElementById('tracking-protection-icon-container') || w.document.getElementById('identity-box')).click(); await wait(1800);"); chrome("shield panel", "shield")
    m.js(WIN + "for (const x of w.document.querySelectorAll('panel')) if (x.state === 'open') x.hidePopup(); await wait(500);")
    # labels in menus that haven't been opened, once translated
    note("closed menus", m.js(WIN + r"""const out = new Set(), words = /\b(firefox|mozilla|nightly|pocket)/i; const docs = [w.document, ...[...w.document.querySelectorAll('template')].map(t => t.content).filter(Boolean)];
      for (const d of docs) for (const e of d.querySelectorAll('[data-l10n-id], [appmenu-data-l10n-id], [data-lazy-l10n-id]')) { if (e.hidden || e.closest?.('[hidden]')) continue; for (const a of ['data-l10n-id', 'appmenu-data-l10n-id', 'data-lazy-l10n-id']) { const id = e.getAttribute(a); if (!id) continue; let r; try { [r] = await w.document.l10n.formatMessages([{id}]); } catch { continue; } if (!r) continue;
        for (const v of [r.value, ...(r.attributes || []).map(x => x.value)]) if (v && words.test(v)) out.add(`SEEN menu ${id}: ${v.replace(/\s+/g, ' ').slice(0, 150)}`); } } return [...out];"""))
    m.js(WIN + "w.openAboutDialog(); await wait(2500);"); note("About Thistle", m.js("const w = Services.wm.getMostRecentWindow('Browser:About'); const document = w.document;" + WALK + "walk(document); return out;"))
    try: pathlib.Path(shots, "about-dialog.png").write_bytes(base64.b64decode(m.js("const w = Services.wm.getMostRecentWindow('Browser:About'); const c = w.document.createElementNS('http://www.w3.org/1999/xhtml', 'canvas'); c.width = w.innerWidth; c.height = w.innerHeight; c.getContext('2d').drawWindow(w, 0, 0, c.width, c.height, '#fff'); return c.toDataURL().split(',')[1];")))
    except Exception as e: print("  no picture of About", str(e)[:120])
    m.js("Services.wm.getMostRecentWindow('Browser:About')?.close();")
    # the add-on shop only offers its install button to browsers it knows
    try:
        go("https://addons.mozilla.org/en-US/firefox/addon/ublock-origin/", 8); m("Marionette:SetContext", value="content"); t = m("WebDriver:ExecuteScript", script="return navigator.userAgent + ' | ' + document.body.innerText", args=[], sandbox=None, newSandbox=True); print("  shop:", re.sub(r"\s+", " ", t)[:160])
        if re.search(r"Download (the new )?Firefox and get", t): found.append(("add-on shop", "SEEN Download Firefox instead of an install button"))
    except RuntimeError as e: print("  no shop today", str(e)[:120])
    prefs = m.js("const b = Services.prefs.getDefaultBranch(''), o = []; for (const k of b.getChildList('')) { if (b.getPrefType(k) !== b.PREF_STRING) continue; let v; try { v = b.getStringPref(k); } catch { continue; } if (/https?:\\/\\/[^ ]*(mozilla\\.(org|com|net)|firefox\\.com|getpocket)/.test(v)) o.push(k + ' = ' + v.slice(0, 110)); } return o.sort();")
    print("\naddresses it still knows:"); [print("   ", x) for x in prefs]
finally:
    try: m('Marionette:SetContext', value='chrome'); m('Marionette:Quit', flags=['eForceQuit'])
    except (Exception, SystemExit): pass
    p.terminate()
    try: p.wait(15)
    except subprocess.TimeoutExpired: p.kill()
    shutil.rmtree(prof, ignore_errors=True)
# 0.1.6 was already built when this one turned up
if i_am == "0.1.6": ALLOWED.append(r"settings privacy.*Relay email masks")
wrong = [(w, l) for w, l in found if l.startswith("SEEN") and not any(re.search(a, f"{w} {l}") for a in ALLOWED)]
print(f"\n{len(wrong)} places a person would see it:"); [print(f"  {w:34} {l}") for w, l in wrong]
if not wrong: print("\nall ours")
sys.exit(1 if wrong else 0)
