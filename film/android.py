import subprocess, time, re, sys, pathlib
out = pathlib.Path("out"); print = __import__("functools").partial(print, flush=True); out.mkdir(exist_ok=True); PK = "xyz.etworks.thistle"
def adb(*a, secs=45):
    try: return subprocess.run(["adb", *map(str, a)], capture_output=True, text=True, timeout=secs).stdout
    except subprocess.TimeoutExpired: print("slow:", *a[:6]); return ""
sh = lambda *a, **k: adb("shell", *a, **k)
def still(n): (out / f"{n}.png").write_bytes(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout)
def find(what):
    for _ in range(4):
        sh("uiautomator", "dump", "/sdcard/u.xml"); x = sh("cat", "/sdcard/u.xml")
        for n in re.findall(r"<node[^>]*>", x):
            if f'text="{what}"' in n or f'content-desc="{what}"' in n or (what == "bar" and 'class="android.widget.EditText"' in n): l, t, r, b = map(int, re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n).groups()); return (l + r) // 2, (t + b) // 2
        time.sleep(1)
    print("not found:", what); still("fail-" + what.replace(" ", "")); return 540, 1200
def tap(what): x, y = find(what) if isinstance(what, str) else what; sh("input", "tap", x, y)
class rec:
    def __init__(s, n): s.n = n
    def __enter__(s): s.p = subprocess.Popen(["adb", "shell", "screenrecord", "--bit-rate", "16000000", f"/sdcard/{s.n}.mp4"]); time.sleep(1); s.t = time.time(); return s
    def mark(s, w): print(f"MARK {s.n} {w} {time.time() - s.t + 1:.2f}")
    def __exit__(s, *a): time.sleep(.5); sh("pkill", "-2", "screenrecord"); time.sleep(2); adb("pull", f"/sdcard/{s.n}.mp4", str(out / f"{s.n}.mp4"))
for k in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"): sh("settings", "put", "global", k, "1")
sh("cmd", "uimode", "night", "yes"); sh("settings", "put", "global", "sysui_demo_allowed", "1")
for e in ("enter", "clock -e hhmm 1200", "battery -e level 100 -e plugged false", "network -e wifi show -e level 4 -e mobile hide", "notifications -e visible false"): sh(*f"am broadcast -a com.android.systemui.demo -e command {e}".split())
print(adb("install", "-r", sys.argv[1], secs=240)); link = lambda u: sh("am", "start", "-W", "-a", "android.intent.action.VIEW", "-d", u, "-n", PK + "/.MainActivity", secs=90)
link("https://etworks.xyz/"); time.sleep(25); still("a0"); BAR, TABS, MENU = find("bar"), find("Tabs"), find("Menu"); print(BAR, TABS, MENU)
swipe = lambda d=900, ms=700: sh("input", "swipe", 540, 1700, 540, 1700 - d, ms)
with rec("android") as r:
    time.sleep(.6); swipe(); time.sleep(.7); swipe(); time.sleep(.9)
    r.mark("wikipedia"); tap(BAR); time.sleep(1.2); sh("input", "text", "en.wikipedia.org/wiki/Loch_Lomond"); time.sleep(.4); sh("input", "keyevent", "66"); time.sleep(5); swipe(); time.sleep(1); still("a1")
    r.mark("menu"); tap(MENU); time.sleep(1.2); still("a2"); tap("Patch chat"); time.sleep(3); r.mark("patch"); still("a3"); time.sleep(1); tap(MENU); time.sleep(1); tap("Weather"); time.sleep(3); tap((146, 354)); time.sleep(5); r.mark("weather"); still("a4"); time.sleep(1); tap(MENU); time.sleep(1); tap("Page scripts"); time.sleep(3); still("a5"); r.mark("scripts"); tap(TABS); time.sleep(1.5); still("a6"); r.mark("tabs"); time.sleep(1)
print("crashes:", [l for l in adb("logcat", "-d", "-b", "crash").splitlines() if "thistle" in l][:10]); print("running:", sh("pidof", PK))
