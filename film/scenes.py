mood = lambda n: (root / (f"extension/mood/starters/{n}.rbis" if (root / f"extension/mood/starters/{n}.rbis").exists() else f"moods/{n}.rbis")).read_text().replace("if mood.night {", "if true {")
W1 = ask({"op": "desk"})["window"]; IDS = {n: ask({"op": "mood-save", "code": mood(n)})["id"] for n in ("rainy-tower", "neon", "firth-at-dawn", "snowed-in", "croft-morning", "campfire", "study")}
newtab = lambda: m.js(WIN + "w.BrowserCommands ? w.BrowserCommands.openTab() : w.BrowserOpenTab();")
use = lambda n: ask({"op": "mood-use", "id": IDS[n] if n else ""})
def type_(s, ms=45):
    for i, l in enumerate(s.split("\n")):
        if i: sh("xdotool", "key", "Return"); time.sleep(.08)
        if l: sh("xdotool", "type", "--delay", ms, "--", l)
BTN = chrome("#thistle_etworks_xyz-BAP") or chrome("#thistle_etworks_xyz-browser-action")

later = lambda: text("(() => { const b = [...document.querySelectorAll('button, a')].find(b => /^(maybe later|not now|close)$/i.test((b.textContent.trim() || b.title || b.ariaLabel || '').trim()) && b.getBoundingClientRect().height); if (b) b.click(); return b ? b.outerHTML.slice(0, 200) : ''; })()")
def fresh(): only(own); to(own); use(""); clean()

@scene("moods")
def _():
    # a workspace each, with its own mood, tabs and a new tab open; then switch between them from the Thistle button
    names = [("Home", "rainy-tower", "https://etworks.xyz/"), ("Marshintine", "firth-at-dawn", "https://script.etworks.xyz/"), ("VRChat", "neon", "https://terrain.etworks.xyz/"), ("Writing", "croft-morning", "https://maddie.etworks.xyz/"), ("Study", "study", "https://edx-x11.github.io/Thistle/")]; sp = []
    for i, (n, md, u) in enumerate(names):
        s = {"id": "main"} if not i else ask({"op": "space-add", "name": n}); sp.append(s["id"])
        if i: ask({"op": "space", "id": s["id"], "window": W1}); time.sleep(1.2)
        use(md); tab(u, 3); newtab(); time.sleep(2.5); to(own) if False else None; content(); m("WebDriver:SwitchToWindow", handle=own, focus=False)
    ask({"op": "space", "id": "main", "window": W1}); time.sleep(2); clean(); move(1200, 640, .2)
    with rec("moods") as r:
        time.sleep(1.6)
        for i in (1, 2, 3, 4, 0): r.mark(names[i][0]); ask({"op": "space", "id": sp[i], "window": W1}); time.sleep(2.2)
    to(own); ask({"op": "space", "id": "main", "window": W1}); time.sleep(1)
    with rec("popup") as r: time.sleep(.5); click(*BTN, .9); time.sleep(2); still("popup"); time.sleep(1.5)
    sh("xdotool", "key", "Escape")

@scene("make")
def _():
    fresh()
    h = tab(base + "mood/mood.html", 3); clean(); text("document.getElementById('wcode').click()"); time.sleep(1); text("(() => { const c = document.getElementById('code'); c.value = ''; c.focus(); document.getElementById('preview').scrollIntoView({block: 'start'}); scrollBy(0, -70); })()"); time.sleep(.6); still("make0"); x, y = spot("#code"); move(x, y - 60, .3); sh("xdotool", "click", "1")
    with rec("make") as r:
        time.sleep(.7); r.mark("type"); type_('// @name Mine\nmood.colors(bar: "#2b1030", accent: "#ffcf5c")\n', 38); time.sleep(.7); r.mark("bar"); type_('mood.picture(:sea, low: "#ff8f70", seed: 18)\n', 38); time.sleep(.9); r.mark("picture"); type_('mood.effect(:snow)', 38); time.sleep(.8)
        r.mark("use"); click(*spot("#use"), .9); time.sleep(1.6); r.mark("worn"); newtab(); time.sleep(3.6)

@scene("sites")
def _():
    fresh(); hs = [tab(u, 5) for u in ("https://etworks.xyz/", "https://en.wikipedia.org/wiki/Loch_Lomond", "https://archive.org/", "https://script.etworks.xyz/", "https://terrain.etworks.xyz/")]
    for i, h in enumerate(hs): to(h); time.sleep(.7); print("later", i, later()) if i in (1, 2) else None; time.sleep(1); still(f"site{i}")
    to(hs[0]); clean(); move(1150, 620, .2); down = lambda n: [(sh("xdotool", "click", "5"), time.sleep(.12)) for _ in range(n)]
    with rec("sites") as r:
        time.sleep(1.2); down(6); time.sleep(.8)
        for n, h in zip(("wikipedia", "archive", "rbiscript"), hs[1:4]): r.mark(n); to(h); time.sleep(.9); down(5); time.sleep(.9)
        r.mark("terrain"); to(hs[4]); time.sleep(1); x, y = 1520, 560; move(x, y, .5); sh("xdotool", "mousedown", "1"); move(x + 260, y - 30, 1.6); sh("xdotool", "mouseup", "1"); time.sleep(.8)

@scene("script")
def _():
    fresh(); code = '// @name Rosy Wikipedia\n// @match *://*.wikipedia.org/*\n\npage.css({\n    "html, body, body *": {background_color: "#1d0f16 !important", color: "#f1dfe3 !important"},\n    "a, a *": {color: "#ff9fb2 !important"},\n    "h1, h1 *": {font_size: "64px", color: "#ffcf5c !important"}\n})\npage.toast("Mine now")\n'
    s = ask({"op": "save", "code": code}); print("script", s["errors"]); ask({"op": "enable", "id": s["id"], "on": False}); h = tab("https://en.wikipedia.org/wiki/Loch_Lomond", 6); print("later", later()); time.sleep(1); to(own); text("location.reload()"); time.sleep(1.5); print("LIST", text("document.body.innerText.slice(0, 700)")); print(text("[...document.querySelectorAll('button, input')].map(b => (b.id || b.className) + ':' + b.textContent.trim().slice(0, 30)).join(' | ')")); still("script-ed"); to(h); clean(); move(1300, 500, .2)
    with rec("script") as r:
        time.sleep(1.8); r.mark("editor"); to(own); time.sleep(.6); text("[...document.querySelectorAll('button')].find(b => b.textContent.includes('Rosy'))?.click()"); time.sleep(2); ask({"op": "enable", "id": s["id"], "on": True}); time.sleep(.6); r.mark("back"); to(h); time.sleep(.6); sh("xdotool", "key", "F5"); time.sleep(4.5)
    ask_own = to(own); ask({"op": "enable", "id": s["id"], "on": False})

@scene("flash")
def _():
    fresh()
    h = tab("https://edx-x11.github.io/Thistle/flash/", 6); clean(); move(500, 800, .2)
    with rec("flash") as r: time.sleep(.8); r.mark("press"); click(*spot(".frame"), .9); time.sleep(1); still("flash1"); click(*spot(".frame"), .3); time.sleep(9); still("flash2")

@scene("past")
def _():
    fresh()
    h = tab(base + "past/past.html", 2); clean(); x, y = spot("#url"); move(x, y, .2); sh("xdotool", "click", "1")
    with rec("past") as r:
        time.sleep(.4); type_("www.wikipedia.com", 40); sh("xdotool", "key", "Return"); time.sleep(6); r.mark("years"); still("past-years"); print(text("[...document.querySelectorAll('#years button')].map(b => b.textContent).join()"), text("document.getElementById('msg').textContent"))
        if text("document.querySelectorAll('#years button').length"): click(*spot("#years button"), .9); r.mark("open"); time.sleep(14)
    still("past-page")

@scene("chat")
def _():
    fresh()
    use("firth-at-dawn"); p2, m2 = start(2829, "--headless"); time.sleep(8); m2.js("for (let i = 0; i < 80 && !WebExtensionPolicy.getByID('thistle@etworks.xyz'); i++) await new Promise(r => setTimeout(r, 250));"); b2 = m2.js("return WebExtensionPolicy.getByID('thistle@etworks.xyz').getURL('')"); tab(b2 + "patch/patch.html", 2, m2)
    room = "#harbour-build"; text(f"(() => {{ document.getElementById('nick').value = 'morag'; document.getElementById('room').value = '{room}'; document.querySelector('#join .main').click(); }})()", m2)
    h = tab("https://terrain.etworks.xyz/", 4); m.js(WIN + "w.document.documentElement.style.setProperty('--x', '1'); await w.SidebarController.show('thistle_etworks_xyz-sidebar-action'); const b = w.document.getElementById('sidebar-box'); b.style.width = '560px'; b.style.maxWidth = '560px';"); time.sleep(2.5)
    SB = "const sb = w.document.getElementById('sidebar').contentDocument.getElementById('webext-panels-browser');"
    inside = lambda js: m.js(WIN + SB + "const {ExtensionParent} = {}; return await sb.browsingContext.currentWindowGlobal ? (async () => { const a = sb.browsingContext; return 1; })() : 0;") if False else None
    b = m.js(WIN + "const r = w.document.getElementById('sidebar').getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(v => v * w.devicePixelRatio)"); print("sidebar", b); time.sleep(6); still("chat0"); X0, Y0, BW, BH = b
    clean(); globals()["SIDE"] = b
    # fill the join form with the keyboard, as a person would
    def key(*k): sh("xdotool", "key", *k)
    click(X0 + BW / 2, Y0 + 262, .3); key("ctrl+a"); type_("maddie", 30); key("Tab"); key("ctrl+a"); type_(room, 30); key("Return"); time.sleep(2); still("chat1")
    for _ in range(60):
        n = text("document.getElementById('count').textContent", m2)
        if n and n.startswith("2"): break
        time.sleep(1)
    print("in the room:", n); time.sleep(1); say2 = lambda s: text(f"(() => {{ document.getElementById('text').value = {json.dumps(s)}; document.getElementById('send').requestSubmit(); }})()", m2); bx, by = X0 + BW * .32, Y0 + BH - 42
    with rec("chat") as r:
        time.sleep(.6); say2("the loch looks brilliant in this"); time.sleep(1); click(bx, by, .6); type_("aye, building the harbour next", 45); key("Return"); time.sleep(1); say2("how many fence posts for a 24 square?"); time.sleep(1.2)
        r.mark("code"); type_("/code rbiscript", 35); key("Return"); time.sleep(.5); type_("let side = 24\nprint(side * 4 - 4)", 45); time.sleep(.4); key("ctrl+Return"); time.sleep(1.2); still("chat2"); r.mark("sent"); click(961, 460, .8); time.sleep(1.4); r.mark("ran"); still("chat2b"); say2("that is so handy"); time.sleep(1.2); r.mark("weather"); click(bx, by, .5); type_("/weather", 60); key("Return"); time.sleep(3.2)
    still("chat3"); p2.terminate()

@scene("extras")
def _():
    fresh()
    use("")
    m.js(WIN + "await w.SidebarController.show('weather_thistle_etworks_xyz-sidebar-action');"); time.sleep(6); still("weather"); m.js(WIN + "w.SidebarController.hide();")
    h = tab(base + "feeds/feeds.html", 2); text("(() => { document.getElementById('url').value = 'https://github.com/Edx-X11/Thistle/releases.atom'; })()"); time.sleep(1); still("feeds"); h = tab(base + "chrome/chrome.html", 2); still("chrome"); h = tab(base + "welcome/welcome.html", 2); text("document.getElementById('next').click()"); time.sleep(2); clean(); still("welcome")

@scene("study")
def _():
    fresh(); use("rainy-tower"); newtab(); time.sleep(3); clean(); move(1500, 900, .2)
    with rec("study") as r:
        time.sleep(1.2); r.mark("on"); m("WebDriver:SwitchToWindow", handle=own, focus=False); ask({"op": "mood-use", "id": IDS["study"]}); time.sleep(4); r.mark("page"); tab("https://en.wikipedia.org/wiki/Fountain_pen", 3.5); print("later", later()); sh("xdotool", "click", "5"); time.sleep(3)

@scene("legacy")
def _():
    fresh(); print("engine", m.js("return Services.appinfo.version + ' ' + Services.appinfo.XPCOMABI"))
    for k in ("rainy-tower", "croft-morning", "study"): to(own); use(k); newtab(); time.sleep(3.5); clean(); still("legacy-" + k)
    to(own); use("rainy-tower"); h = tab("https://edx-x11.github.io/Thistle/flash/", 7); clean(); click(*spot(".frame"), .4); time.sleep(1.5); click(*spot(".frame"), .3); time.sleep(3); still("legacy-flash"); h = tab("https://etworks.xyz/", 5); clean(); still("legacy-site")

def menu(*path):
    m.js(WIN + "await w.PanelUI.show();"); time.sleep(2)
    for i in path: m.js(WIN + "w.document.getElementById(args[0]).click();", i); time.sleep(2)
@scene("mozilla")
def _():
    fresh(); clean(); L = "legacy" if int(m.js("return Services.appinfo.version").split(".")[0]) < 116 else "main"
    menu(); still(f"moz-{L}-menu"); m.js(WIN + "w.PanelUI.hide();"); time.sleep(1); menu("appMenu-help-button2"); still(f"moz-{L}-help"); m.js(WIN + "w.PanelUI.hide();")
    for c in ("general", "home", "search", "privacy", "sync", "moreFromMozilla"): tab("about:preferences#" + c, 3); clean(); still(f"moz-{L}-set-{c}")
    tab("about:protections", 3); still(f"moz-{L}-protections"); tab("about:addons", 3); still(f"moz-{L}-addons")
    print("SAYS", m.js("const out = []; const w = Services.wm.getMostRecentWindow('navigator:browser'); for (const b of w.gBrowser.browsers) { if (!/^about:(pref|prot|add)/.test(b.currentURI.spec)) continue; const t = b.contentDocument ? b.contentDocument.documentElement.innerText : ''; for (const l of (t || '').split('\\n')) if (/mozilla|firefox|pocket|relay/i.test(l)) out.push(b.currentURI.spec + ': ' + l.trim().slice(0, 140)); } return [...new Set(out)];"))
