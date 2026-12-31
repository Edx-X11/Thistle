import re, sys, os, time, json, subprocess, pathlib, shutil, tempfile, socket, base64
root = pathlib.Path(__file__).resolve().parent.parent; src = (root / "tests/smoke.py").read_text(); i = src.index("class Marionette"); shots = pathlib.Path("out"); shots.mkdir(exist_ok=True); exec(src[i:src.index("\nprof = ")])
exe = sys.argv[1]; want = set(sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[2] else None; W, H = (int(x) for x in os.environ.get("FILM_SIZE", "1920x1080").split("x")); sh = lambda *a: subprocess.run([str(x) for x in a], check=False)
os.environ["DISPLAY"] = ":77"; X = subprocess.Popen(["Xvfb", ":77", "-xkbdir", "/usr/share/X11/xkb", "-screen", "0", f"{W}x{H}x24", "-nolisten", "tcp"], stderr=subprocess.DEVNULL); time.sleep(4)
cfg = pathlib.Path.home() / ".config/openbox"; cfg.mkdir(parents=True, exist_ok=True); (cfg / "rc.xml").write_text('<?xml version="1.0"?><openbox_config xmlns="http://openbox.org/3.4/rc"><applications><application class="*"><decor>no</decor><focus>yes</focus></application></applications></openbox_config>'); [time.sleep(1) for _ in range(20) if sh("xdpyinfo", "-queryExtensions").returncode]; time.sleep(2); wm = subprocess.Popen(["openbox"]); time.sleep(2); print("openbox runs", wm.poll() is None); sh("xsetroot", "-solid", "#160c12", "-cursor_name", "left_ptr")
def start(port, *more):
    prof = tempfile.mkdtemp(); pathlib.Path(prof, "user.js").write_text("".join(l.split(" //")[0].replace("pref(", "user_pref(", 1) + "\n" for l in (root / "desktop/thistle.js").read_text().splitlines() if l.startswith("pref(") and "activeThemeID" not in l) + "".join(f'user_pref("{k}", {json.dumps(v)});\n' for k, v in {"marionette.port": port, "browser.shell.checkDefaultBrowser": False, "layout.css.devPixelsPerPx": os.environ.get("FILM_ZOOM", "1.25"), "browser.tabs.inTitlebar": 1, "ui.prefersReducedMotion": 0, "toolkit.cosmeticAnimations.enabled": True, "ui.systemUsesDarkTheme": 1, "browser.toolbars.bookmarks.visibility": "never", "browser.translations.enable": False, "termsofuse.bypassNotification": True, "sidebar.verticalTabs.dragToPinPromo.dismissed": True, "media.autoplay.default": 0}.items()))
    p = subprocess.Popen([exe, "--marionette", "--remote-allow-system-access", "--no-remote", "--profile", prof, *more, "about:blank"], stderr=subprocess.DEVNULL); m = Marionette(port); m("WebDriver:NewSession", capabilities={"alwaysMatch": {}}); m("WebDriver:SetTimeouts", script=60000); return p, m
p, m = start(2828); WIN = "const w = Services.wm.getMostRecentWindow('navigator:browser');"
m.js(WIN + "w.moveTo(0, 0); w.resizeTo(args[0], args[1]); w.maximize();", W, H); time.sleep(2)
m.js("for (let i = 0; i < 80 && !WebExtensionPolicy.getByID('thistle@etworks.xyz'); i++) await new Promise(r => setTimeout(r, 250));"); base = m.js("return WebExtensionPolicy.getByID('thistle@etworks.xyz').getURL('')"); time.sleep(8)
content = lambda: m("Marionette:SetContext", value="content")
def text(js, mm=None): mm = mm or m; mm("Marionette:SetContext", value="content"); return mm("WebDriver:ExecuteScript", script="return " + js, args=[], sandbox=None, newSandbox=False)
def ask(msg, mm=None):
    mm = mm or m; mm("Marionette:SetContext", value="content"); r = mm("WebDriver:ExecuteAsyncScript", script="const done = arguments[arguments.length - 1]; window.browser.runtime.sendMessage(arguments[0]).then(v => done({v: v === undefined ? null : v}), e => done({e: String(e)}));", args=[msg], sandbox=None, newSandbox=False)
    if r.get("e"): print("ask", msg.get("op"), r["e"]); return None
    return r["v"]
def tab(url, wait=2.5, mm=None):
    mm = mm or m; mm("Marionette:SetContext", value="content"); old = set(mm("WebDriver:GetWindowHandles")); mm.js(WIN + "w.openTrustedLinkIn(args[0], 'tab', {inBackground: false});", url); mm("Marionette:SetContext", value="content"); new = set()
    for _ in range(80):
        new = set(mm("WebDriver:GetWindowHandles")) - old
        if new: break
        time.sleep(.2)
    h = new.pop(); mm("WebDriver:SwitchToWindow", handle=h, focus=True); time.sleep(wait); return h
def to(h): content(); m("WebDriver:SwitchToWindow", handle=h, focus=True)
def clean(): m.js("for (const w of Services.wm.getEnumerator('navigator:browser')) { w.document.documentElement.removeAttribute('remotecontrol'); const i = w.document.getElementById('remote-control-box') || w.document.getElementById('remote-control-icon'); if (i) i.hidden = true; }")
def only(*keep):
    content()
    for h in m("WebDriver:GetWindowHandles"):
        if h not in keep: m("WebDriver:SwitchToWindow", handle=h, focus=False); m("WebDriver:CloseWindow")
def shut(): content(); m("WebDriver:CloseWindow"); m("WebDriver:SwitchToWindow", handle=m("WebDriver:GetWindowHandles")[-1], focus=True)
def still(n): sh("ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-video_size", f"{W}x{H}", "-i", ":77", "-frames:v", "1", "-q:v", "3", f"out/{n}.jpg")
class rec:
    def __init__(s, n): s.n = n
    def __enter__(s): s.p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-framerate", "30", "-draw_mouse", "1", "-video_size", f"{W}x{H}", "-i", ":77", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "14", f"/tmp/{s.n}.mkv"], stdin=subprocess.PIPE); time.sleep(.8); s.t = time.time(); return s
    def mark(s, w): print(f"MARK {s.n} {w} {time.time() - s.t + .8:.2f}", flush=True)
    def __exit__(s, *a): time.sleep(.3); s.p.communicate(b"q"); sh("ffmpeg", "-y", "-loglevel", "error", "-i", f"/tmp/{s.n}.mkv", "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", f"out/{s.n}.mp4")
pos = [960, 900]
def move(x, y, d=.7):
    n = max(2, int(d * 60)); x0, y0 = pos; t0 = time.time()
    for k in range(1, n + 1): e = k / n; e = e * e * (3 - 2 * e); sh("xdotool", "mousemove", round(x0 + (x - x0) * e), round(y0 + (y - y0) * e)); time.sleep(max(0, t0 + d * k / n - time.time()))
    pos[:] = [x, y]
def click(x, y, d=.7): move(x, y, d); time.sleep(.12); sh("xdotool", "click", "1")
def spot(sel):
    """Where an element of the page is on the screen."""
    r = text(f"(() => {{ const r = document.querySelector({json.dumps(sel)}).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, window.mozInnerScreenX, window.mozInnerScreenY, devicePixelRatio]; }})()"); return (r[0] + r[2]) * r[4], (r[1] + r[3]) * r[4]
def chrome(sel): r = m.js(WIN + "const e = w.document.querySelector(args[0]), b = e && e.getBoundingClientRect(); return b && [(b.x + b.width / 2 + w.mozInnerScreenX) * w.devicePixelRatio, (b.y + b.height / 2 + w.mozInnerScreenY) * w.devicePixelRatio]", sel); return r
def type_(s, ms=45): sh("xdotool", "type", "--delay", ms, "--", s)
def scene(n):
    def d(f):
        if want and n not in want: return
        try: print("SCENE", n, flush=True); f()
        except BaseException as e: import traceback; traceback.print_exc(); still("fail-" + n)
    return d
own = tab(base + "scripts/scripts.html"); only(own); to(own); clean(); ask({"op": "mood-quiet", "on": True})
exec((pathlib.Path(__file__).parent / "scenes.py").read_text())
try: m("Marionette:SetContext", value="chrome"); m("Marionette:Quit", flags=["eForceQuit"])
except BaseException: pass
X.terminate()
