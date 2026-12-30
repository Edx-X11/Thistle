import subprocess, sys, time, re
PK = "xyz.etworks.thistle"
OPT = [a for a in sys.argv if a.startswith("--")]; sys.argv = [a for a in sys.argv if not a.startswith("--")]
def adb(*a, secs=90):
    try: return subprocess.run(["adb", *map(str, a)], capture_output=True, text=True, errors="replace", timeout=secs).stdout
    except subprocess.TimeoutExpired: return "TIMEOUT"
new = lambda apk: "x86_64-release" in apk
for apk in sys.argv[1:]:
    print("==", apk, flush=True); adb("uninstall", PK); adb("install", "-g", apk, secs=240); adb("shell", "am", "start", "-W", "-n", PK + "/.MainActivity"); time.sleep(20)
    for u in ("https://example.com/", "https://etworks.xyz/", "https://www.startpage.com/sp/search?query=loch+lomond", "https://www.ecosia.org/search?q=loch+lomond", "https://en.wikipedia.org/wiki/Loch_Lomond")[2 if "--search" in OPT else 0:]:
        adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", f"'{u}'", "-n", PK + "/.MainActivity"); time.sleep(20); t = adb("shell", "top", "-b", "-n", "2", "-d", "3", "-m", "8").split("PID USER")[-1]
        cpu = {k: 0.0 for k in ("gpu", "tab", "main", "surfaceflinger")}
        for l in t.splitlines():
            m = re.match(r"\s*\d+ \S+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S\s*(?:\S\s+)?([\d.]+)", l)
            if not m: continue
            k = "gpu" if ":gpu" in l else "tab" if "sandbox" in l or ":tab" in l else "main" if l.rstrip().endswith(PK) else "surfaceflinger" if "surfaceflinger" in l else None
            if k: cpu[k] += float(m[1])
        if new(apk) and "--tabs" in OPT:
            for _ in range(2):
                adb("shell", "uiautomator", "dump", "/sdcard/u.xml"); x = adb("shell", "cat", "/sdcard/u.xml"); b = re.search(r'content-desc="Tabs"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
                if b: b = list(map(int, b.groups())); adb("shell", "input", "tap", (b[0] + b[2]) // 2, (b[1] + b[3]) // 2); time.sleep(3); adb("shell", "input", "keyevent", 4); time.sleep(2)
                else: print("  no tabs button")
        t0 = time.time(); adb("exec-out", "screencap", "-p"); print(f"{u[:44]:46}", cpu, "picture in %.1f s" % (time.time() - t0), flush=True)
