#!/usr/bin/env python3
"""Taps through the Android app on an emulator or a phone in debug mode:  python3 tests/android.py thistle.apk"""
import subprocess, time, re, sys, pathlib
out = pathlib.Path("shots"); out.mkdir(exist_ok=True); PK = "xyz.etworks.thistle"; bad = 0
def adb(*a, secs=60):
    try: return subprocess.run(["adb", *map(str, a)], capture_output=True, text=True, timeout=secs).stdout
    except subprocess.TimeoutExpired: print("slow:", *a[:5]); return ""
sh = lambda *a, **k: adb("shell", *a, **k)
def shot(n):
    try: (out / f"{n}.png").write_bytes(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout)
    except subprocess.TimeoutExpired: print("slow: a picture of", n)
def seen(*what, secs=12):
    """Waits until the screen has all of these."""
    end = time.time() + secs
    while True:
        l = nodes()
        if all(find(x, l) for x in what) or time.time() > end: return l
def ok(c, what, got=""):
    global bad; print(("ok   " if c else "FAIL ") + what + ("" if c else f"   got: {got}"), flush=True)
    if not c: bad += 1; shot("fail-" + re.sub(r"\W+", "-", what)[:40])
def nodes():
    for _ in range(4):
        sh("uiautomator", "dump", "/sdcard/u.xml"); x = sh("cat", "/sdcard/u.xml"); l = []
        for n in re.findall(r"<node[^>]*>", x):
            g = dict(re.findall(r'([\w-]+)="([^"]*)"', n)); b = list(map(int, re.findall(r"\d+", g.get("bounds", "")))); l.append((g.get("text", ""), g.get("content-desc", ""), g.get("class", ""), b, g.get("checked") == "true", g.get("resource-id", "")))
        if l: return l
        time.sleep(1)
    return []
def find(what, l=None): return next((n for n in (l or nodes()) if n[3] and (n[0] == what or n[1] == what or (what == "bar" and n[5] == PK + ":id/address"))), None)
def tap(what, wait=1.5):
    n = find(what)
    for _ in range(3):
        if n: break
        time.sleep(1.5); n = find(what)
    if not n: ok(False, f"there is something called {what}", [x[0] or x[1] for x in nodes()][:30]); return
    sh("input", "tap", (n[3][0] + n[3][2]) // 2, (n[3][1] + n[3][3]) // 2); time.sleep(wait)
def go(u, wait=8):
    for n in range(3): # a busy emulator sometimes drops or doubles a letter, so look before pressing Enter
        tap("bar", 1); sh("input", "text", u); time.sleep(1); got = (find("bar") or ("",))[0]
        if got == u.replace("%s", " ") or n == 2: break
        print("     typed again, it said", got); sh("input", "keyevent", 111); time.sleep(1)
        if not find("bar"): sh("input", "keyevent", 4); time.sleep(1)
    sh("input", "keyevent", 66); time.sleep(wait)
address = lambda: (find("bar") or ("",))[0]
start = lambda *a: sh("am", "start", "-W", "-n", PK + "/.MainActivity", *a, secs=90)
def setting(row, pick): tap(row, 1); tap(pick, 1.5)

print("Android", sh("getprop", "ro.build.version.release").strip()); print(adb("install", "-r", "-g", sys.argv[1], secs=240)); start(); time.sleep(22); shot("1-start"); ok("duckduckgo" in address(), "it opens the search page", address())
go("example.com"); ok("example.com" in address(), "typing opens a site and replaces the old address", address())
l = nodes(); k = next((k for k, n in enumerate(l) if n[2].endswith("WebView")), 0); ok(k and l[k][3][1] == l[k - 1][3][1], "screen readers are told where the page really is", [n[3] for n in l[max(0, k - 1):k + 2]])
tap("Menu"); tap("New tab", 7); go("etworks.xyz", 9); shot("2-page"); tap("Tabs", 2.5); l = nodes(); shot("3-tabs"); names = [n[0] or n[1] for n in l]
ok(find("2 tabs", l), "the tabs screen counts them", names); ok(sum(n[1].startswith("Close ") for n in l) == 2, "each tab has a close button", names); ok(find("Example Domain", l), "tabs have their titles", names)
tap("Example Domain", 2); ok("example.com" in address(), "pressing a card opens that tab", address())
tap("Tabs", 2.5); sh("input", "keyevent", 4); time.sleep(1.5); ok(find("bar") and not find("2 tabs"), "back closes the tabs screen")
tap("Tabs", 2.5); tap("Close Example Domain", 1.5); ok(find("1 tab"), "closing one leaves the other"); tap("New tab", 7); ok("duckduckgo" in address(), "New tab opens one", address())

go("example.com"); go("example.org"); sh("input", "keyevent", 4); time.sleep(3); ok("example.com" in address(), "back goes to the page before", address())

# a page of our own: links that belong to other apps, holding a link, finding words, bookmarks, a PDF and a page that isn't there
import http.server, threading, functools, tempfile
site = tempfile.mkdtemp(); pathlib.Path(site, "t.html").write_text("""<!doctype html><meta name=viewport content="width=device-width"><title>Test page</title><body style="font:24px sans-serif;margin:24px"><p><a href="tel:+441410000000">Ring us</a></p><p style="margin:60px 0"><a href="two.html">Second page</a></p><p>heather heather heather</p><p id=w></p><script>w.textContent = /Android/.test(navigator.userAgent) ? "as a phone" : "as a computer"</script>"""); pathlib.Path(site, "two.html").write_text("<!doctype html><title>Number two</title><h1>Two</h1>")
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8077), functools.partial(Quiet, directory=site)).serve_forever, daemon=True).start(); adb("reverse", "tcp:8077", "tcp:8077")
front = lambda: " ".join(x for x in sh("dumpsys", "activity", "activities").splitlines() if "ResumedActivity" in x)
go("http://localhost:8077/t.html"); l = seen("Ring us", "as a phone"); ok(find("as a phone", l), "the test page opens", [n[0] for n in l]); at = find("Second page", l)
tap("Ring us", 4); ok(PK not in front() and "ial" in front(), "a phone number opens the phone app", front()); start(); time.sleep(2)
if at: x, y = at[3][0] + 40, (at[3][1] + at[3][3]) // 2; sh("input", "swipe", x, y, x, y, 1200); time.sleep(2)
l = seen("Copy link"); shot("3b-held"); ok(all(find(x, l) for x in ("Open in new tab", "Open in the background", "Copy link", "Share link")), "holding a link offers what to do with it", [n[0] for n in l]); tap("Open in the background", 4); tap("Tabs", 2.5); l = seen("Number two"); ok(find("Number two", l), "and opens it behind this page", [n[0] or n[1] for n in l]); tap("Close Number two", 1.5); tap("Done", 2)  # the page behind is called Test page as well
tap("Menu"); shot("3c-menu"); tap("Find in page", 2); sh("input", "text", "heather"); time.sleep(2); l = seen("1 of 3"); shot("3d-find"); ok(find("1 of 3", l), "find counts the words", [n[0] for n in l]); tap("Next", 1.5); ok(find("2 of 3", seen("2 of 3")), "and goes to the next"); tap("Previous", 1.5); ok(find("1 of 3", seen("1 of 3")), "and back"); tap("Close find", 1); ok(find("bar"), "closing find brings the address bar back")
tap("Menu"); tap("Desktop version", 4); ok(find("as a computer", seen("as a computer")), "a site can be asked for its computer version"); tap("Menu"); tap("Phone version", 4); ok(find("as a phone", seen("as a phone")), "and for its phone version again")
tap("Menu"); tap("Add bookmark", 1); tap("Menu"); ok(find("Remove bookmark"), "the page is bookmarked"); tap("Bookmarks", 2); l = seen("Test page"); shot("3e-bookmarks"); ok(find("Test page", l), "bookmarks list it", [n[0] for n in l]); tap("Test page", 4); ok("localhost" in address(), "and open it", address()); tap("Menu"); tap("Bookmarks", 2); tap("Remove Test page", 1.5); tap("OK", 1); ok(not find("Remove Test page"), "and it can be removed"); sh("input", "keyevent", 4); time.sleep(1.5)
# signing in with the Vault: nothing to fill at first, then saved from the page, then filled in on a fresh one
pathlib.Path(site, "in.html").write_text("""<!doctype html><meta name=viewport content="width=device-width"><title>Sign in here</title><body style="font:22px sans-serif;margin:24px"><form onsubmit="return false"><p><input name=user aria-label="Your name" style="font:inherit"></p><p><input type=password name=pass aria-label="Your password" style="font:inherit"></p></form><p id=o>waiting</p><script>const look = () => { const [u, p] = document.querySelectorAll("input"); o.textContent = u.value === "maddie" && p.value === "s3cret" ? "right login" : u.value || p.value ? "something typed" : "nothing typed" }; addEventListener("input", look); look()</script>""")
def field(k):
    """The k-th box of the page in front, whatever it's called."""
    l = [n for n in nodes() if n[2].endswith("EditText") and not n[5].endswith("/address")]; n = l[k]; sh("input", "tap", (n[3][0] + n[3][2]) // 2, (n[3][1] + n[3][3]) // 2); time.sleep(1.5)
go("http://localhost:8077/in.html"); tap("Menu"); tap("Fill password", 4); l = nodes(); shot("3g-no-vault"); ok(any("have a Vault yet" in n[0] for n in l), "without a Vault, it says so", [n[0] for n in l]); sh("input", "keyevent", 4); time.sleep(2); ok(find("nothing typed", seen("nothing typed")), "back goes to the page it came from")
tap("Menu"); tap("Vault", 4); field(0); sh("input", "text", "heather-loch-rain"); field(1); sh("input", "text", "heather-loch-rain"); sh("input", "keyevent", 66); time.sleep(7); shot("3h-vault"); ok(find("Add login", seen("Add login")), "a Vault is made"); sh("input", "keyevent", 4); time.sleep(2)
if not find("nothing typed"): tap("Tabs", 2.5); tap("Sign in here", 2)
field(0); sh("input", "text", "maddie"); field(1); sh("input", "text", "s3cret"); sh("input", "keyevent", 111); time.sleep(1); ok(find("right login", seen("right login")), "the login is typed")
tap("Menu"); tap("Fill password", 4); shot("3i-empty"); tap("Save what I typed on the page Type your password there first" if find("Save what I typed on the page Type your password there first") else "Save what I typed on the page", 3); l = nodes(); shot("3j-saved"); ok(any("Saved localhost" in n[0] for n in l), "what was typed is saved", [n[0] for n in l]); sh("input", "keyevent", 4); time.sleep(2)
if "Fill" in address(): print("     back again"); sh("input", "keyevent", 4); time.sleep(2)
go("http://localhost:8077/t.html"); go("http://localhost:8077/in.html"); ok(find("nothing typed", seen("nothing typed")), "the page is empty again"); tap("Menu"); tap("Fill password", 4); shot("3k-pick"); l = nodes(); n = next((n for n in l if "maddie" in n[0] + n[1]), None); ok(n, "the login is offered", [n[0] for n in l])
if n: sh("input", "tap", (n[3][0] + n[3][2]) // 2, (n[3][1] + n[3][3]) // 2); time.sleep(4)
l = seen("right login"); shot("3l-filled"); ok(find("right login", l), "picking it goes back with the page filled in", [n[0] for n in l]); go("http://localhost:8077/t.html")
tap("Menu"); tap("Save as PDF", 6); there = lambda: sh("ls", "-R", "/sdcard/Download", f"/sdcard/Android/data/{PK}/files")
for _ in range(10):
    if "Test page.pdf" in there(): break
    time.sleep(1)
ok("Test page.pdf" in there(), "a page is saved as a PDF", there()[:300])
go("https://nosuchsite.invalid"); time.sleep(3)
if "hhttp" in str(nodes()): go("https://nosuchsite.invalid") # the emulator sometimes types a letter twice
l = seen("Can't find nosuchsite.invalid"); shot("3f-oops"); ok(any("find nosuchsite.invalid" in n[0] for n in l), "a page that isn't there says so", [n[0] for n in l]); go("example.com"); ok("example.com" in address(), "and the next page opens", address())

tap("Menu"); tap("Settings", 2); l = seen("Theme"); shot("4-settings"); ok(all(find(x, l) for x in ("Look", "Theme", "Address bar", "Text size on websites", "Keep my tabs")), "settings open", [n[0] for n in l])
setting("Address bar", "At the top"); setting("Theme", "Light"); shot("5-light"); setting("Search with", "Bing"); ok(find("Bing"), "the search engine changes"); setting("Text size on websites", "130%")
sh("input", "swipe", 500, 1500, 500, 300, 400); time.sleep(1.5); shot("6-settings-end"); ok(find("Clear browsing data", seen("Clear browsing data")), "clearing is there")
tap("Clear browsing data", 1); shot("7-clear"); tap("CLEAR" if find("CLEAR") else "Clear", 3); sh("input", "keyevent", 4); time.sleep(6)
b = find("bar"); H = int(re.findall(r"x(\d+)", sh("wm", "size"))[-1]); ok(b and b[3][1] < H / 4, "the address bar moved to the top", b); shot("8-light-top"); ok("example.com" in address(), "the page is still there", address())
go("loch%slomond%sweather", 7); ok("bing.com" in address(), "searches use the new engine", address()); go("example.org", 6)  # Startpage never stops drawing its front page, which freezes an emulator without a graphics chip

tap("Tabs", 2.5); ok(find("3 tabs", seen("3 tabs")), "every tab is still open"); tap("Done", 1); sh("input", "keyevent", 3); time.sleep(3); sh("am", "force-stop", PK); time.sleep(2); start(); time.sleep(16); shot("9-again"); ok("example.org" in address(), "it comes back to the same tab", address()); tap("Tabs", 2.5); shot("10-tabs-again"); ok(find("3 tabs", seen("3 tabs")), "and the others are there too"); tap("Done", 1)
sh("am", "start", "-W", "-a", "android.intent.action.VIEW", "-d", "https://example.com/", "-n", PK + "/.MainActivity"); time.sleep(6); ok("example.com" in address(), "a link from another app opens", address())
tap("Menu"); tap("Vault", 4); shot("11-vault"); ok("Vault" in address(), "the Vault opens", address()); sh("input", "keyevent", 3); time.sleep(2); sh("am", "force-stop", PK); start(); time.sleep(16); shot("12-vault-again"); ok("Vault" in address(), "Thistle's own pages come back as well", address())
sh("cmd", "uimode", "night", "yes"); tap("Menu"); tap("Settings", 2); setting("Theme", "Same as the phone"); shot("13-dark"); sh("input", "keyevent", 4); time.sleep(8); tap("Tabs", 2.5); shot("14-dark-tabs"); tap("Done", 1); sh("cmd", "uimode", "night", "no"); time.sleep(4); shot("15-went-light"); ok("Vault" in address(), "going light keeps the page", address())
tap("Tabs", 2.5); tap("Close all", 1)
for _ in range(15):  # the question can take a moment to show up
    if find("CLOSE") or find("Close"): break
    time.sleep(1)
tap("CLOSE" if find("CLOSE") else "Close", 7); ok("bing.com" in address(), "Close all leaves one fresh tab", address()); tap("Tabs", 2); ok(find("1 tab"), "and only one"); tap("Done", 1)
sh("input", "keyevent", 4); time.sleep(1); sh("input", "keyevent", 4); time.sleep(2); ok(sh("pidof", PK).strip(), "back at the end leaves Thistle without ending it")
c = [x for x in adb("logcat", "-d", "-b", "crash").splitlines() if x.strip() and "beginning" not in x]; ours = PK in "\n".join(c)
if c and not ours: print("     something of Android's own crashed:", c[0][:160])  # the old emulator's display service does, as it starts
ok(not ours, "Thistle never crashed", "\n".join(c[:25]))
print("all passed" if not bad else f"{bad} failed"); sys.exit(bad > 0)
