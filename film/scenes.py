@scene("look")
def _():
    print(json.dumps(m.js(WIN + "return [w.innerWidth, w.innerHeight, w.devicePixelRatio, w.mozInnerScreenX, w.mozInnerScreenY, [...w.gBrowser.tabs].map(t => t.label)]")))
    code = {n: (root / f"extension/mood/starters/{n}.rbis").read_text() for n in ("rainy-tower", "neon")}; code.update({n: (root / f"moods/{n}.rbis").read_text() for n in ("firth-at-dawn", "snowed-in")})
    d = ask({"op": "desk"}); W1 = d["window"]; ids = {}
    for n, c in code.items(): ids[n] = ask({"op": "mood-save", "code": c})["id"]
    still("1-start")
    for u in ("https://etworks.xyz/", "https://script.etworks.xyz/", "https://maddie.etworks.xyz/", "https://edx-x11.github.io/Thistle/flash/", "https://terrain.etworks.xyz/", "https://edx-x11.github.io/Thistle/"): tab(u, 6); print(u, text("document.title")); still("site-" + re.sub(r"\W+", "-", u[8:]).strip("-"))
    to(own); ask({"op": "mood-use", "id": ids["rainy-tower"]}); time.sleep(1); m.js(WIN + "w.BrowserCommands ? w.BrowserCommands.openTab() : w.BrowserOpenTab();"); time.sleep(3); still("2-newtab")
    print("button", chrome("#thistle_etworks_xyz-BAP"), chrome("#thistle_etworks_xyz-browser-action")); b = chrome("#thistle_etworks_xyz-BAP") or chrome("#thistle_etworks_xyz-browser-action"); click(*b); time.sleep(2.5); still("3-popup"); sh("xdotool", "key", "Escape")
    tab(base + "mood/mood.html", 3); still("4-moods"); tab(base + "past/past.html?url=https://etworks.xyz/", 12); print(text("document.getElementById('msg').textContent")); still("5-past")
    m.js(WIN + "await w.SidebarController.show('thistle_etworks_xyz-sidebar-action');"); time.sleep(3); still("6-patch")
    with rec("test"): move(300, 300); move(1500, 700, 1.2); time.sleep(1)
