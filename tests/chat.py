#!/usr/bin/env python3
"""The Patch between the real Android app and the real desktop browser, over the real internet.

    python3 tests/chat.py path/to/thistle thistle-android.apk [far]

far: the desktop can't make any direct connection, so it has to go through a relay.
"""
import pathlib, random, sys
here = pathlib.Path(__file__).parent; far = "far" in sys.argv; exe, apk = sys.argv[1:3]
sys.argv = [sys.argv[0], apk]; src = (here / "android.py").read_text(encoding="utf-8"); exec(src[:src.index('print("Android"')])
src = (here / "smoke.py").read_text(encoding="utf-8")
import base64, json, shutil, socket, subprocess, tempfile, time
s = src[src.index("class Marionette:"):src.index("prof = tempfile")]; shots = str(out); exec(s)

room = "#try" + str(random.randrange(10**7)); prof = tempfile.mkdtemp(); port = 2830
pathlib.Path(prof, "user.js").write_text(f'user_pref("marionette.port", {port});\nuser_pref("browser.shell.checkDefaultBrowser", false);\n' + ('user_pref("media.peerconnection.ice.force_interface", "nothing0");\n' if far else ""))
p = subprocess.Popen([exe, "--headless", "--marionette", "--remote-allow-system-access", "--no-remote", "--profile", prof, "about:blank"])
def said(what, secs=60):
    """Waits for words on the phone's screen; web pages show up there in pieces."""
    end = time.time() + secs
    while time.time() < end:
        t = " | ".join((n[0] or n[1]) for n in nodes())
        if what in t: return True
        time.sleep(1)
    return False
def box(i):
    """The phone page's text boxes, from the top. 0.1.6 and older report web pages one status bar too low."""
    l = nodes(); k = next((k for k, n in enumerate(l) if n[2].endswith("WebView")), 0); low = l[k][3][1] - l[k - 1][3][1] if k else 0
    l = [(*n[:3], [n[3][0], n[3][1] - low, n[3][2], n[3][3] - low], *n[4:]) for n in l[k:] if n[2].endswith("EditText") and n[5] != PK + ":id/address" and n[3]]; return l[i] if len(l) > abs(i) - (i < 0) else None
steps = 0
def fill(i, text):
    """Taps a box in the page and types in it. The page moves when the keyboard opens, so it looks again before a second tap."""
    global steps; steps += 1
    n = box(i); print("     box at", n[3]); sh("input", "tap", n[3][2] - 40, (n[3][1] + n[3][3]) // 2); time.sleep(3); shot(f"type-{steps}a"); print("     keyboard:", re.findall(r"mInputShown=\w+|mServedView=\S+|inputType=\S+", sh("dumpsys", "input_method"))[:4])
    sh("input", "keyevent", 123); [sh("input", "keyevent", *[67] * 8) for _ in range(3)]; time.sleep(.5); sh("input", "text", text.replace("#", "\\#").replace(" ", "%s")); time.sleep(2); shot(f"type-{steps}b"); n = box(i); print("     box says:", n and n[:4])
try:
    print("room", room, "| direct connections", "blocked" if far else "allowed"); print(adb("install", "-r", "-g", apk, secs=240)); start(); time.sleep(20)
    m = Marionette(port); m("WebDriver:NewSession", capabilities={"alwaysMatch": {}}); m("WebDriver:SetTimeouts", script=60000); time.sleep(5)
    base = m.js("return WebExtensionPolicy.getByID('thistle@etworks.xyz').getURL('')"); m("Marionette:SetContext", value="content"); m("WebDriver:Navigate", url=base + "patch/patch.html"); time.sleep(4)
    page = lambda js: m("WebDriver:ExecuteScript", script=js, args=[], sandbox=None, newSandbox=False)
    def desk(js, secs=60):
        end = time.time() + secs
        while time.time() < end:
            if page("return !!(" + js + ")"): return True
            time.sleep(.5)
        return False
    log = "document.getElementById('log').innerText"; state = lambda: page("return document.getElementById('state').textContent")
    page(f"document.getElementById('nick').value = 'mac'; document.getElementById('room').value = '{room}'; document.querySelector('#join button.main').click();"); ok(desk("!document.getElementById('chat').hidden", 25), "the desktop goes in", page("return [location.href, document.getElementById('err').textContent, document.getElementById('welcome').hidden, document.getElementById('join').hidden, document.getElementById('nick').value, document.getElementById('nick').validationMessage, document.getElementById('room').validationMessage, typeof RTCPeerConnection, typeof cur]"))
    go("example.com"); tap("Menu"); tap("Patch chat", 5); shot("chat-1"); print("     places:", [(x[0] or x[1], x[2].split(".")[-1], x[3]) for x in nodes() if x[3]][:16]); print("     window:", re.findall(r"statusBars[^}]*frame=\S+ \S+|cutout.*", sh("dumpsys", "window"))[:2], sh("wm", "size"), sh("wm", "density")); n = box(0); ok(n, "the phone shows the way in", [x[0] or x[1] for x in nodes()][:30])
    fill(0, "phone"); fill(1, room); shot("chat-2"); sh("input", "keyevent", 66); time.sleep(3); t0 = time.time(); shot("chat-3"); print("     phone shows:", [x[0] or x[1] for x in nodes() if x[0] or x[1]][:40])
    ok(desk(log + ".includes('phone joined')"), "the desktop sees the phone join", page("return " + log)); ok(said("mac joined"), "the phone sees the desktop"); print(f"     met within {time.time() - t0:.0f} s; desktop says: {state()}")
    say = lambda t: page(f"document.getElementById('text').value = {t!r}; document.querySelector('#send button.main').click();")
    say("hello from the mac"); ok(said("hello from the mac", 30), "a message reaches the phone"); shot("chat-4")
    fill(-1, "hello from the phone"); sh("input", "keyevent", 66); ok(desk(log + ".includes('hello from the phone')", 30), "and one comes back", page("return " + log)); shot("chat-5")
    time.sleep(15); print("     desktop says:", state()); ok(page("return " + log + ".split('hello from the phone').length") == 2, "once")
    sh("input", "keyevent", 3); time.sleep(45); start(); time.sleep(6); say("are you back"); ok(said("are you back", 40), "it carries on after the phone was put away for a while"); shot("chat-6")
    fill(-1, "back again"); sh("input", "keyevent", 66); ok(desk(log + ".includes('back again')", 40), "both ways", page("return " + log)); print("     desktop says:", state()); print("     desktop log:", page("return " + log).replace("\n", " / ")[-700:])
except Exception as e: ok(False, "it got to the end", repr(e)[:400]); shot("chat-stuck"); print([x[0] or x[1] for x in nodes()][:40])
finally:
    try: m("Marionette:SetContext", value="chrome"); m("Marionette:Quit", flags=["eForceQuit"])
    except (Exception, SystemExit): pass
    p.terminate(); shutil.rmtree(prof, ignore_errors=True)
print(f"{bad} failed" if bad else "all passed"); sys.exit(1 if bad else 0)
