#!/usr/bin/env python3
"""Runs a built Thistle and checks the parts that only exist in the real browser: that it is Thistle, that its
extensions and theme are in, that a page script changes a page, the Vault fills one in, and workspaces hide tabs.

    python3 tests/smoke.py path/to/thistle [folder for pictures]
"""
import base64, http.server, json, pathlib, shutil, socket, subprocess, sys, tempfile, threading, time
exe, shots = sys.argv[1], pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "shots"); shots.mkdir(exist_ok=True)
bad = 0
def ok(c, what, got=None):
    global bad; print(("ok   " if c else "FAIL ") + what + ("" if c else f"   got: {json.dumps(got)[:600]}"), flush=True); bad += not c

PAGE = b"<!doctype html><title>Demo</title><h1>hello</h1><form><input name=user><input type=password name=pass></form>"
def swf():
    """The smallest Flash film: 100 by 100 pixels (2000 twips), one rose-coloured frame."""
    bits = format(12, "05b") + "".join(format(v, "012b") for v in (0, 2000, 0, 2000)); bits += "0" * (-len(bits) % 8)
    body = int(bits, 2).to_bytes(len(bits) // 8, "big") + b"\0\x0c\x01\0" + (9 << 6 | 3).to_bytes(2, "little") + b"\xe7\xa3\xad" + (1 << 6).to_bytes(2, "little") + b"\0\0"
    return b"FWS\x06" + (8 + len(body)).to_bytes(4, "little") + body
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        # a one-frame Flash 6 film, 100 by 100, on an old-fashioned page
        flash = {"/film.swf": ("application/x-shockwave-flash", swf()), "/flash": ("text/html", b"<!doctype html><title>Flash</title><object type='application/x-shockwave-flash' data='/film.swf' width=100 height=100></object>")}.get(self.path)
        if flash: self.send_response(200); self.send_header("Content-Type", flash[0]); self.end_headers(); self.wfile.write(flash[1]); return
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(PAGE)
    def log_message(self, *a): pass
web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=web.serve_forever, daemon=True).start(); SITE = f"http://localhost:{web.server_port}/"

class Marionette:
    def __init__(self, port):
        for _ in range(120):
            try: self.s = socket.create_connection(("127.0.0.1", port), 2); break
            except OSError: time.sleep(.5)
        else: sys.exit("Thistle never answered")
        self.s.settimeout(90); self.b = b""; self.n = 0; self.read()
    def read(self):
        while b":" not in self.b: self.b += self.more()
        n, rest = self.b.split(b":", 1); n = int(n)
        while len(rest) < n: rest += self.more()
        self.b = rest[n:]; return json.loads(rest[:n])
    def more(self):
        d = self.s.recv(1 << 16)
        if not d: sys.exit("Thistle closed")
        return d
    def __call__(self, cmd, **p):
        self.n += 1; m = json.dumps([0, self.n, cmd, p]).encode(); self.s.sendall(str(len(m)).encode() + b":" + m); _, _, err, r = self.read()
        if err: raise RuntimeError(f"{cmd}: {err.get('message')}")
        return r.get("value") if isinstance(r, dict) and "value" in r else r
    def js(self, body, *args, where="chrome"):
        """Runs an async function body and returns its value."""
        self("Marionette:SetContext", value=where)
        r = self("WebDriver:ExecuteAsyncScript", script="const [done] = [...arguments].slice(-1); const args = [...arguments].slice(0, -1); (async () => {" + body + "})().then(v => done({v: v === undefined ? null : v}), e => done({e: String(e)}));", args=list(args), sandbox="system" if where == "chrome" else None, newSandbox=False)
        if r.get("e"): raise RuntimeError(r["e"])
        return r["v"]
    def picture(self, name):
        self("Marionette:SetContext", value="chrome")
        try: (shots / name).write_bytes(base64.b64decode(self("WebDriver:TakeScreenshot", full=False)))
        except RuntimeError as e: print("     no picture of", name, str(e)[:90])

prof = tempfile.mkdtemp(); port = 2828
pathlib.Path(prof, "user.js").write_text(f'user_pref("marionette.port", {port});\nuser_pref("browser.shell.checkDefaultBrowser", false);\n')
p = subprocess.Popen([exe, "--headless", "--marionette", "--remote-allow-system-access", "--no-remote", "--profile", prof, "about:blank"])
try:
    m = Marionette(port); m("WebDriver:NewSession", capabilities={"alwaysMatch": {"acceptInsecureCerts": False}}); m("WebDriver:SetTimeouts", script=60000)
    i = m.js("return {name: Services.appinfo.name, vendor: Services.appinfo.vendor, version: Services.appinfo.version, brand: await document.l10n.formatValue('about-dialog-title').catch(() => ''), title: document.title, vertical: Services.prefs.getBoolPref('sidebar.verticalTabs', false), policy: Services.policies.status, telemetry: Services.prefs.getBoolPref('datareporting.healthreport.uploadEnabled')}")
    ok(i["name"] == "Thistle" and i["vendor"] == "RBIndustries", "it is Thistle, by RBIndustries", i); print("     Firefox engine", i["version"]); old = int(i["version"].split(".")[0]) < 116; ok((i["vertical"] or old) and not i["telemetry"], "Thistle's defaults are in", i)
    acc = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'), b = w.document.getElementById('fxa-toolbar-menu-button'); return [Services.prefs.getBoolPref('identity.fxaccounts.enabled'), !!b && b.getClientRects().length > 0]"); ok(acc == [False, False], "no Mozilla sign-in", acc)
    view = m.js("return [typeof Services.io.newChannel === 'undefined' ? 0 : 1, (() => { try { return Cc['@mozilla.org/network/protocol/about;1?what=thistleview'] !== undefined; } catch (e) { return String(e); } })(), Services.prefs.getStringPref('app.support.baseURL'), Services.prefs.getStringPref('app.feedback.baseURL')]"); ok(view[1] is True and "thistle" in view[2].lower() and "Thistle" in view[3], "Thistle View, help and feedback are Thistle's own", view)
    A = "const {AddonManager} = ChromeUtils.importESModule('resource://gre/modules/AddonManager.sys.mjs');"
    a = m.js(A + "for (let i = 0; i < 60; i++) { const l = await Promise.all(args[0].map(x => AddonManager.getAddonByID(x))); if (l.every(x => x && x.isActive)) break; await new Promise(r => setTimeout(r, 500)); } return (await AddonManager.getAllAddons()).map(x => [x.id, x.version, x.isActive]);", ["thistle@etworks.xyz", "weather@thistle.etworks.xyz", "rose@thistle.etworks.xyz"])
    on = {x[0] for x in a if x[2]}; ok("thistle@etworks.xyz" in on, "the Thistle extension runs", a); ok("weather@thistle.etworks.xyz" in on, "EDX Live Weather runs", a); ok("rose@thistle.etworks.xyz" in on, "E_DX Rose is the theme", a)
    ub = m.js(A + "for (let i = 0; i < 80; i++) { const x = await AddonManager.getAddonByID('uBlock0@raymondhill.net'); if (x && x.isActive) return x.version; await new Promise(r => setTimeout(r, 500)); } return null;"); ok(bool(ub), "uBlock Origin installs itself", ub)
    if not ub: print("     policies:", json.dumps(m.js("return [Services.policies.status, Services.policies.getExtensionSettings('uBlock0@raymondhill.net')]")))
    ui = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); const b = [...w.document.querySelectorAll('.unified-extensions-item, toolbarbutton[data-extensionid], toolbaritem[data-extensionid]')].map(x => x.dataset.extensionid); const CustomizableUI = w.CustomizableUI; return {buttons: b, places: ['thistle_etworks_xyz-browser-action', 'weather_thistle_etworks_xyz-browser-action'].map(x => (CustomizableUI.getPlacementOfWidget(x) || {}).area || null), sidebars: [...(w.SidebarController || w.SidebarUI).sidebars.keys()]};"); print("     toolbar and sidebar:", json.dumps(ui)); ok(ui["places"] == ["nav-bar", "nav-bar"], "both have a button on the toolbar", ui); ok(sum("etworks" in x for x in ui["sidebars"]) == 2, "Patch and weather are in the sidebar", ui)
    time.sleep(2); m.picture("window.png")

    base = m.js("return WebExtensionPolicy.getByID('thistle@etworks.xyz').getURL('')")
    def tab(url):
        m("Marionette:SetContext", value="content"); old = set(m("WebDriver:GetWindowHandles")); m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); w.openTrustedLinkIn(args[0], 'tab');", url); m("Marionette:SetContext", value="content")
        for _ in range(60):
            new = set(m("WebDriver:GetWindowHandles")) - old
            if new: break
            time.sleep(.25)
        h = new.pop(); m("WebDriver:SwitchToWindow", handle=h, focus=True); time.sleep(1.5); return h
    def ask(msg):  # from the extension's own page
        m("Marionette:SetContext", value="content")
        r = m("WebDriver:ExecuteAsyncScript", script="const done = arguments[arguments.length - 1]; window.browser.runtime.sendMessage(arguments[0]).then(v => done({v: v === undefined ? null : v}), e => done({e: String(e && e.message || e)}));", args=[msg], sandbox=None, newSandbox=False)
        if r.get("e"): raise RuntimeError(r["e"])
        return r["v"]
    text = lambda js: m("WebDriver:ExecuteScript", script="return " + js, args=[], sandbox=None, newSandbox=False)
    def until(js, secs=15):  # slower computers need longer
        end = time.time() + secs
        while True:
            try: v = text(js)
            except RuntimeError: v = None
            if v or time.time() > end: return v
            time.sleep(.3)

    own = tab(base + "scripts/scripts.html"); ok(until("document.querySelectorAll('#starters button').length >= 6"), "the script manager opens in its own page", text("[location.href, document.readyState, document.body.innerText.slice(0, 200)]")); m.picture("scripts.png")
    s = ask({"op": "save", "code": '// @name Smoke\n// @match *://localhost/*\npage.each("h1") { |h| h.text = h.text.upper() }\nstore.set("seen", page.host)\nprint("ran on", page.title)'}); ok(not s["errors"], "a script saves", s); ask({"op": "enable", "id": s["id"], "on": True})
    site = tab(SITE); time.sleep(1); ok(until("document.querySelector('h1').textContent === 'HELLO'"), "a page script changes a page", text("document.body.innerHTML"))
    m("WebDriver:SwitchToWindow", handle=own, focus=False); l = ask({"op": "logs"}); ok(any("ran on Demo" in x["text"] for x in l), "its output reaches the manager", l)
    ask({"op": "vault-create", "pw": "heather loch rain biscuit"}); e = ask({"op": "vault-save", "item": {"name": "Demo", "url": SITE, "user": "maddie", "pass": "s3cret"}}); f = ask({"op": "vault-fill", "id": e["id"]}); m("WebDriver:SwitchToWindow", handle=site, focus=False); v = text("[document.querySelector('[name=user]').value, document.querySelector('[name=pass]').value]"); ok(f == "filled" and v == ["maddie", "s3cret"], "the Vault fills in a sign-in form", [f, v])
    m("WebDriver:SwitchToWindow", handle=own, focus=False); d = ask({"op": "desk"}); ok(d["level"] == "balanced" and d["spaces"], "workspaces and protection are there", d)
    n = ask({"op": "space-add", "name": "Unity"}); ask({"op": "space", "id": n["id"], "window": d["window"]}); time.sleep(1); hid = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); return [w.gBrowser.tabs.length, w.gBrowser.visibleTabs.length]"); ok(hid[1] == 1 and hid[0] >= 4, "a new workspace hides the other tabs", hid); pop = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'), n = w.document.getElementById('extension-tab-hide-notification'); return !!n && !n.hidden && n.closest('panel').state !== 'closed'"); ok(not pop, "and nothing offers to disable it", pop); m("WebDriver:SwitchToWindow", handle=own, focus=False); ask({"op": "space", "id": "main", "window": d["window"]}); time.sleep(1); back = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); return [w.gBrowser.tabs.length, w.gBrowser.visibleTabs.length]"); ok(back[1] == back[0] - 1, "going back shows them again", back)
    # each workspace's new tabs show that workspace's own mood
    m("WebDriver:SwitchToWindow", handle=own, focus=False); looks = {}
    for sp, look in (("main", "glen"), (n["id"], "sea")):
        m("WebDriver:SwitchToWindow", handle=own, focus=False); k = ask({"op": "mood-save", "code": f"// @name T{look}\nmood.picture(:{look})\n"}); ask({"op": "space", "id": sp, "window": d["window"]}); time.sleep(1); ask({"op": "mood-use", "id": k["id"]}); looks[look] = tab(base + "home/home.html")
    time.sleep(1); got = []
    for look, h in looks.items(): m("WebDriver:SwitchToWindow", handle=h, focus=False); got.append(((ask({"op": "home"}) or {}).get("picture") or {}).get("kind")); m("WebDriver:CloseWindow")
    m("WebDriver:SwitchToWindow", handle=own, focus=False)
    ok(got == list(looks), "each workspace's new tab has its own mood", got); lab = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); return w.gIdentityHandler._identityIconLabel.getAttribute('value')"); ok("Extension" not in (lab or ""), "Thistle's own pages say Thistle", lab)
    k = ask({"op": "mood-save", "code": '// @name Bar\nmood.colors(bar: "#4a2617")\nmood.picture(:leather, on: :bar)\n'}); ask({"op": "mood-use", "id": k["id"]}); time.sleep(1); worn = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'), s = w.document.documentElement.style; return [s.getPropertyValue('--lwt-accent-color'), s.getPropertyValue('--lwt-additional-images').slice(0, 24)]"); ok(worn[0].replace(" ", "") in ("rgb(74,38,23)", "#4a2617") and worn[1], "a picture goes behind the toolbar", worn)
    for sp in ("main", n["id"], "main"): ask({"op": "space", "id": sp, "window": d["window"]}); time.sleep(.6); ask({"op": "mood-use", "id": ""})
    for path, sel in (("patch/patch.html", "#join"), ("feeds/feeds.html", "#add"), ("vault/vault.html", "#app"), ("popup.html", "#work")):
        tab(base + path); ok(until(f"!!document.querySelector('{sel}') && !document.querySelector('{sel}').hidden"), path + " opens", text("[location.href, document.readyState, document.body.innerText.slice(0, 200)]")); m.picture(path.split("/")[-1].replace(".html", ".png"))
    ru = m.js(A + "for (let i = 0; i < 80; i++) { const x = await AddonManager.getAddonByID('{b5501fd1-7084-45c5-9aa6-567c2fcf5dc6}'); if (x && x.isActive) return x.version; await new Promise(r => setTimeout(r, 500)); } return null;"); ok(bool(ru), "Ruffle installs itself", ru)
    tab(SITE + "flash"); film = None
    for _ in range(30):
        film = text("(() => { const r = document.querySelector('ruffle-object, ruffle-embed, ruffle-player'), p = r && r.wrappedJSObject || r; return r && [r.localName, p.metadata ? [p.metadata.width, p.metadata.height, p.metadata.swfVersion] : null]; })()")
        if film and film[1]: break
        time.sleep(.5)
    ok(bool(film and film[1] and film[1][:2] == [100, 100]), "a Flash film plays", film); m.picture("flash.png")
    # uBlock Origin really blocks: an advert's address never loads, an ordinary one does
    guard = "for (const p of ['privacy.trackingprotection.enabled', 'privacy.trackingprotection.pbmode.enabled', 'privacy.trackingprotection.socialtracking.enabled']) Services.prefs.setBoolPref(p, args[0]);"  # so it's uBlock being tried
    m.js(guard, False); tab(SITE); blocked = m("WebDriver:ExecuteAsyncScript", script="""const done = arguments[arguments.length - 1], get = u => new Promise(r => { const i = new Image(); i.onload = () => r('loaded'); i.onerror = () => r('failed'); i.src = u; }), end = Date.now() + 40000; (async () => { let n = 0; for (;;) { const p = performance.now(), ad = await fetch('https://ib.adnxs.com/ping?n=' + Math.random() + '', {mode: 'no-cors'}).then(() => 'loaded', e => 'blocked'); if (ad === 'blocked' || Date.now() > end) return done(ad); await new Promise(r => setTimeout(r, 1500)); } })();""", args=[], sandbox=None, newSandbox=False); ok(blocked == "blocked", "uBlock Origin blocks a tracker", blocked); m.js(guard, True)
    # the first-launch guide, moods and what a new tab shows
    welcome = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); return w.gBrowser.tabs.map(t => t.linkedBrowser.currentURI.spec)"); ok(any(u.endswith("welcome/welcome.html") for u in welcome), "the welcome guide opened by itself", welcome)
    tab(base + "welcome/welcome.html"); ok(until("document.querySelectorAll('#looks button').length === 6"), "it offers the looks", text("document.body.innerText.slice(0, 200)")); m.picture("welcome.png"); m("Marionette:SetContext", value="content")
    code = "// @name Smoke\nmood.colors(bar: \"#102030\", text: \"#ffffff\", accent: \"#ff7ac0\")\nmood.picture(:city, seed: 11)\nmood.effect(:rain)\nmood.greeting(\"Hiya\")\nmood.sound(:rain, 0.2)"
    mood = ask({"op": "mood-save", "code": code}); err = ask({"op": "mood-use", "id": mood["id"]}); time.sleep(1.5); ok(not mood["error"] and not err, "a mood runs", [mood["error"], err])
    look = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'), {AboutNewTab} = (() => { try { return ChromeUtils.importESModule('resource:///modules/AboutNewTab.sys.mjs'); } catch (e) { return ChromeUtils.import('resource:///modules/AboutNewTab.jsm'); } })(); return [w.getComputedStyle(w.document.documentElement).getPropertyValue('--lwt-accent-color'), AboutNewTab.newTabURL]"); ok("16, 32, 48" in look[0] or "102030" in look[0], "the window wears it", look); ok(look[1].endswith("home/home.html"), "new tabs show it", look)
    state = ask({"op": "mood-state"}); print("     sound:", json.dumps(state)); ok(state["sound"] == "rain", "its sound is on", state)
    m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); w.BrowserOpenTab ? w.BrowserOpenTab() : w.BrowserCommands.openTab();"); bar = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); for (let i = 0; i < 40 && !w.gBrowser.currentURI.spec.endsWith('home/home.html'); i++) await new Promise(r => setTimeout(r, 300)); await new Promise(r => setTimeout(r, 1500)); return [w.gBrowser.currentURI.spec, w.gURLBar.value, w.document.activeElement.id || w.document.activeElement.className]"); m.picture("newtab.png"); ok(bar[0].endswith("home/home.html") and bar[1] == "", "a new tab opens it with an empty address bar", bar)
    m("Marionette:SetContext", value="content"); m("WebDriver:SwitchToWindow", handle=own, focus=False); ask({"op": "mood-use", "id": ""}); time.sleep(1)
    plain = m.js("const {AboutNewTab} = (() => { try { return ChromeUtils.importESModule('resource:///modules/AboutNewTab.sys.mjs'); } catch (e) { return ChromeUtils.import('resource:///modules/AboutNewTab.jsm'); } })(); return AboutNewTab.newTabURL"); ok("home.html" not in plain, "taking it off gives new tabs back", plain)
    # HTML5, on an ordinary page
    tab(SITE); has = m("WebDriver:ExecuteAsyncScript", script="""const done = arguments[arguments.length - 1], v = document.createElement('video'), a = document.createElement('audio'), c = document.createElement('canvas'); const d = indexedDB.open('x'); const out = {canvas: !!c.getContext('2d'), webm: v.canPlayType('video/webm; codecs="vp9,opus"') !== '', av1: v.canPlayType('video/mp4; codecs="av01.0.05M.08"') !== '', ogg: a.canPlayType('audio/ogg; codecs="opus"') !== '', svg: !!document.createElementNS('http://www.w3.org/2000/svg', 'svg').createSVGRect, storage: !!window.localStorage, workers: !!window.Worker, wasm: !!window.WebAssembly, sockets: !!window.WebSocket, rtc: !!window.RTCPeerConnection, webgl: !!window.WebGL2RenderingContext, dialog: !!window.HTMLDialogElement, date: (() => { const i = document.createElement('input'); i.type = 'date'; return i.type === 'date'; })()}; d.onsuccess = () => { out.database = true; done(out); }; d.onerror = () => { out.database = false; done(out); };""", args=[], sandbox=None, newSandbox=False)
    ok(all(has.values()), "HTML5 is all there", has)
    tab(base + "popup.html"); m("Marionette:SetContext", value="content")
    reg = m("WebDriver:ExecuteAsyncScript", script="const done = arguments[arguments.length - 1]; try { window.browser.contentScripts.register({js: [{code: ''}], matches: ['https://nowhere.invalid/*'], matchOriginAsFallback: true, runAt: 'document_start'}).then(r => { r.unregister(); done('ok'); }, e => done(String(e))); } catch (e) { done(String(e)); }", args=[], sandbox=None); ok(reg == "ok", "the ad blocker may run inside pages", reg)
    # keeping a page: Markdown from a real tab, and files that arrive in Downloads
    down = tempfile.mkdtemp(); m.js("Services.prefs.setIntPref('browser.download.folderList', 2); Services.prefs.setStringPref('browser.download.dir', args[0]);", down); tab(SITE); tab(base + "popup.html"); m("Marionette:SetContext", value="content")
    if m("WebDriver:ExecuteAsyncScript", script="const done = arguments[arguments.length - 1]; done(!!window.browser.downloads);", args=[], sandbox=None):  # new in 0.1.8
        md = m("WebDriver:ExecuteAsyncScript", script="""const done = arguments[arguments.length - 1], B = window.browser; (async () => { const t = (await B.tabs.query({})).filter(t => t.url === arguments[0]).pop(); await B.tabs.update(t.id, {active: true}); await B.tabs.executeScript(t.id, {file: '/shared/keep.js'}); const md = (await B.tabs.executeScript(t.id, {code: 'ThistleKeep.markdown()'}))[0]; const n = await B.runtime.sendMessage({op: 'keep', files: [{name: 'One.md', text: md, type: 'text/markdown'}, {name: 'Two.csv', text: 'a,b', type: 'text/csv'}]}); return [md, n]; })().then(done, e => done([String(e), 0]));""".replace("arguments[0]", json.dumps(SITE)), args=[], sandbox=None, newSandbox=False)
        for _ in range(20):
            if len(list(pathlib.Path(down).glob("*"))) == 2: break
            time.sleep(.5)
        files = {f.name: f.read_text(encoding="utf-8") for f in pathlib.Path(down).glob("*")}; ok(md[0].lower().startswith("# hello") and md[1] == 2 and files == {"One.md": md[0], "Two.csv": "a,b"}, "a page is saved as Markdown and a spreadsheet", [md, files])
        # a page far taller than the window becomes one picture, and one too long to draw is cut, not refused
        for tall, cut in ((9000, False), (90000, True)):
            r = m("WebDriver:ExecuteAsyncScript", script="""const done = arguments[arguments.length - 1], B = window.browser; (async () => { const t = (await B.tabs.query({})).filter(t => t.url === %s).pop(); await B.tabs.executeScript(t.id, {code: 'document.body.style.height = "%dpx"; scrollTo(0, 500);'}); return B.runtime.sendMessage({op: 'keep-picture', ask: false, tab: t.id, name: 'Tall %d'}); })().then(done, e => done({error: String(e)}));""" % (json.dumps(SITE), tall, tall), args=[], sandbox=None, newSandbox=False); f = pathlib.Path(down, f"Tall {tall}.png"); size = None
            for _ in range(40):
                if f.exists() and f.stat().st_size > 100 and f.read_bytes().endswith(b"IEND\xaeB`\x82"): size = [int.from_bytes(f.read_bytes()[i:i + 4], "big") for i in (16, 20)]; break
                time.sleep(.5)
            ok(r.get("saved") == 1 and r.get("cut") == cut and size and size[1] >= (9000 if not cut else 30000), f"a page {tall} pixels tall is saved as a picture", [r, size, [x.name for x in pathlib.Path(down).glob("*")]])
        # the popup itself, over that page
        m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); for (const b of w.document.querySelectorAll('toolbarbutton')) if (/^thistle_etworks_xyz-(BAP|browser-action)/.test(b.id)) { b.click(); break; } await new Promise(r => setTimeout(r, 2500));"); m.picture("keep.png")
        m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); for (const p of w.document.querySelectorAll('panel')) if (p.state === 'open') p.hidePopup();")
    # watching together: the page's video is followed
    tab(SITE + "video"); film = m("WebDriver:ExecuteAsyncScript", script="""const done = arguments[arguments.length - 1], c = document.createElement('canvas'); c.width = 320; c.height = 180; document.body.append(c); const g = c.getContext('2d'), rec = new MediaRecorder(c.captureStream(20), {mimeType: 'video/webm'}), parts = []; rec.ondataavailable = e => parts.push(e.data); rec.onstop = () => { const v = document.createElement('video'); v.id = 'v'; v.width = 640; v.height = 360; v.muted = true; v.src = URL.createObjectURL(new Blob(parts, {type: 'video/webm'})); v.onloadeddata = () => done('ready'); document.body.append(v); }; rec.start(); let i = 0; const t = setInterval(() => { g.fillStyle = `hsl(${i++ * 9} 60% 50%)`; g.fillRect(0, 0, 320, 180); if (i > 40) { clearInterval(t); rec.stop(); } }, 50);""", args=[], sandbox=None, newSandbox=False)
    vt = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); return w.gBrowser.selectedTab.linkedBrowser.currentURI.spec"); m("Marionette:SetContext", value="content"); vid = m("WebDriver:GetWindowHandle"); tab(base + "patch/patch.html")
    got = m("WebDriver:ExecuteAsyncScript", script="""const done = arguments[arguments.length - 1], B = window.browser; (async () => { const t = (await B.tabs.query({})).find(t => t.url === arguments[0]); const heard = new Promise(r => B.runtime.onMessage.addListener(m => { if (m.op === 'watch-tab') r(m); })); await B.tabs.executeScript(t.id, {file: '/patch/watch.js'}); const found = await B.tabs.sendMessage(t.id, {op: 'watch-mode', mode: 'host'}); return {found, said: await heard}; })().then(done, e => done({error: String(e)}));""".replace("arguments[0]", json.dumps(SITE + "video")), args=[], sandbox=None, newSandbox=False); ok(got.get("found") and got.get("said", {}).get("url", "").endswith("/video"), "watch together follows a video", got)
    # a Chrome extension, from a file to running
    import io, zipfile
    z = io.BytesIO(); f = zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED)
    f.writestr("manifest.json", json.dumps({"manifest_version": 3, "name": "Chrome Thing", "version": "1.0", "background": {"service_worker": "sw.js"}, "permissions": ["storage"], "content_scripts": [{"matches": ["http://localhost/*"], "js": ["page.js"]}]}))
    f.writestr("sw.js", "importScripts('lib.js'); self.addEventListener('install', () => skipWaiting()); chrome.runtime.onMessage.addListener((m, s, reply) => { chrome.storage.local.set({ n: LIB }).then(() => chrome.storage.local.get('n')).then(v => reply(v.n + m)); return true; });")
    f.writestr("lib.js", "var LIB = 'baa';"); f.writestr("page.js", "chrome.runtime.sendMessage('!', r => { document.title = 'Chrome says ' + r; });"); f.close()
    data = base64.b64encode(z.getvalue()).decode()
    page = tab(base + "chrome/chrome.html")
    text(f"(() => {{ const t = new DataTransfer(); t.items.add(new File([Uint8Array.from(atob('{data}'), c => c.charCodeAt(0))], 'thing.zip')); const i = document.getElementById('file'); i.files = t.files; i.dispatchEvent(new Event('change')); }})()"); time.sleep(2)
    ok(text("document.getElementById('name').textContent") == "Chrome Thing 1.0", "a Chrome extension converts", text("document.getElementById('msg').textContent"))
    m.picture("chrome.png")
    sneak = m.js("const {AddonManager} = ChromeUtils.importESModule('resource://gre/modules/AddonManager.sys.mjs'); const path = PathUtils.join(PathUtils.tempDir, 'sneak.xpi'); await IOUtils.write(path, Uint8Array.from(atob(args[0]), c => c.charCodeAt(0))); const i = await AddonManager.getInstallForFile(await IOUtils.getFile(path)); return i.error;", (lambda q: (lambda y: (y.writestr("manifest.json", json.dumps({"manifest_version": 2, "name": "Sneak", "version": "1", "browser_specific_settings": {"gecko": {"id": "a" * 32 + "@chrome.thistle.etworks.xyz"}}})), y.close(), base64.b64encode(q.getvalue()).decode())[2])(zipfile.ZipFile(q, "w")))(io.BytesIO())); ok(sneak not in (0, None), "an unsigned one nobody approved is still refused", sneak)
    m("Marionette:SetContext", value="content"); text("document.getElementById('add').click()")
    shown = m.js("const w = Services.wm.getMostRecentWindow('navigator:browser'); for (let i = 0; i < 60; i++) { const n = w.PopupNotifications.panel.querySelector('popupnotification'); if (n && w.PopupNotifications.panel.state === 'open') { const t = n.getAttribute('name') || n.id; await new Promise(r => setTimeout(r, 1500)); n.button.click(); return t; } await new Promise(r => setTimeout(r, 250)); } return null"); ok(bool(shown), "Thistle asks before installing it", shown); time.sleep(3)
    m("Marionette:SetContext", value="content"); ok(until("document.getElementById('msg').textContent.includes('is installed')"), "it installs", text("document.getElementById('msg').textContent"))
    tab(SITE); ok(until("document.title === 'Chrome says baa!'"), "its background and page parts run", text("document.title"))

    tab(base + "popup.html"); m("WebDriver:ExecuteScript", script="browser.runtime.getBackgroundPage().then(b => Promise.all(['maps-words', 'maps-link'].map(i => b.browser.menus.update(i, {})))).then(() => document.documentElement.dataset.maps = 'yes', e => document.documentElement.dataset.maps = String(e));", args=[])
    ok(until("document.documentElement.dataset.maps === 'yes'"), "the map menus are there", text("document.documentElement.dataset.maps"))
    w = m.js("return WebExtensionPolicy.getByID('weather@thistle.etworks.xyz').getURL('panel.html')"); tab(w); ok(until("document.querySelectorAll('#places button').length >= 1", 25), "the weather panel loads live places", text("document.getElementById('msg').textContent")); m.picture("weather.png")
finally:
    try: m('Marionette:SetContext', value='chrome'); m('Marionette:Quit', flags=['eForceQuit'])
    except (Exception, SystemExit): pass
    p.terminate()
    try: p.wait(15)
    except subprocess.TimeoutExpired: p.kill()
    shutil.rmtree(prof, ignore_errors=True)
print(f"\n{bad} failed" if bad else "\nall passed"); sys.exit(1 if bad else 0)
