#!/usr/bin/env python3
"""Two computers, each on its own network, meet in one room of the Patch and talk.

    python3 tests/meet.py path/to/thistle #room my-name their-name
"""
import base64, json, os, pathlib, shutil, socket, subprocess, sys, tempfile, time
exe, room, me, them = sys.argv[1:5]; bad = 0
src = pathlib.Path(__file__).with_name("smoke.py").read_text(encoding="utf-8"); shots = tempfile.mkdtemp(); exec(src[src.index("class Marionette:"):src.index("prof = tempfile")])
def ok(c, what, got=""):
    global bad; print(("ok   " if c else "FAIL ") + what + ("" if c else f"   got: {got}"), flush=True); bad += not c
prof = tempfile.mkdtemp(); port = int(os.environ.get('PORT', 2831)); pathlib.Path(prof, "user.js").write_text(f'user_pref("marionette.port", {port});\nuser_pref("browser.shell.checkDefaultBrowser", false);\n')
p = subprocess.Popen([exe, "--headless", "--marionette", "--remote-allow-system-access", "--no-remote", "--profile", prof, "about:blank"], stderr=subprocess.DEVNULL)
try:
    m = Marionette(port); m("WebDriver:NewSession", capabilities={"alwaysMatch": {}}); time.sleep(5); base = m.js("return WebExtensionPolicy.getByID('thistle@etworks.xyz').getURL('')")
    print("     Thistle", m.js("return WebExtensionPolicy.getByID('thistle@etworks.xyz').extension.version"), "on", sys.platform)
    m("Marionette:SetContext", value="content"); m("WebDriver:Navigate", url=base + "patch/patch.html"); time.sleep(4)
    page = lambda js: m("WebDriver:ExecuteScript", script=js, args=[], sandbox=None, newSandbox=False); log = "document.getElementById('log').innerText"; state = lambda: page("return document.getElementById('state').textContent")
    def see(what, secs):
        end = time.time() + secs
        while time.time() < end:
            if what in page("return " + log): return True
            time.sleep(1)
        return False
    say = lambda t: page(f"document.getElementById('text').value = {json.dumps(t)}; document.querySelector('#send button.main').click();")
    page(f"document.getElementById('nick').value = {json.dumps(me)}; document.getElementById('room').value = {json.dumps(room)}; document.querySelector('#join button.main').click();"); time.sleep(3); ok(page("return !document.getElementById('chat').hidden"), "it goes in", page("return document.getElementById('err').textContent"))
    ok(see(f"{them} joined", 900), f"{them} turns up", page("return " + log)); print("     says:", state()); time.sleep(15); print("     and a little later:", state())
    print("     how it's connected:", m("WebDriver:ExecuteAsyncScript", script="""const done = arguments[arguments.length - 1]; const s = document.createElement('div'); (async () => { const w = window.wrappedJSObject || window, o = {trackers: null, peers: [], own: []};
      const pc = new RTCPeerConnection({iceServers: [{urls: ['stun:stun.l.google.com:19302', 'stun:stun.cloudflare.com:3478']}]}); pc.createDataChannel('x'); pc.onicecandidate = e => e.candidate && o.own.push(e.candidate.candidate.split(' ').slice(2, 8).join(' ')); await pc.setLocalDescription(await pc.createOffer()); await new Promise(r => setTimeout(r, 5000));
      for (const u of ['wss://tracker.openwebtorrent.com', 'wss://tracker.webtorrent.dev']) await new Promise(r => { const x = new WebSocket(u), t = setTimeout(() => { o[u] = 'slow'; r(); }, 6000); x.onopen = () => { clearTimeout(t); o[u] = 'open'; x.close(); r(); }; x.onerror = () => { clearTimeout(t); o[u] = 'error'; r(); }; });
      done(JSON.stringify(o)); })().catch(e => done(String(e)))""", args=[], sandbox=None))
    say(f"hello, {me} here"); ok(see(f"hello, {them} here", 90), "their message arrives", page("return " + log)); say(f"{me} heard you"); ok(see(f"{them} heard you", 120), "and they heard ours", page("return " + log)); print("     says:", state()); time.sleep(20)
finally:
    try: m("Marionette:SetContext", value="chrome"); m("Marionette:Quit", flags=["eForceQuit"])
    except (Exception, SystemExit): pass
    p.terminate(); time.sleep(2); shutil.rmtree(prof, ignore_errors=True)
print(f"{bad} failed" if bad else "all passed"); sys.exit(1 if bad else 0)
