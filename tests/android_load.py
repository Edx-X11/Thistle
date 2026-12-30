import subprocess, sys, time, re
PK = "xyz.etworks.thistle"
def adb(*a, secs=90):
    try: return subprocess.run(["adb", *map(str, a)], capture_output=True, text=True, errors="replace", timeout=secs).stdout
    except subprocess.TimeoutExpired: return "TIMEOUT"
for apk in sys.argv[1:]:
    print("==", apk, flush=True); adb("uninstall", PK); adb("install", "-g", apk, secs=240); adb("shell", "am", "start", "-W", "-n", PK + "/.MainActivity"); time.sleep(20)
    for u in ("https://example.com/", "https://etworks.xyz/", "https://www.startpage.com/sp/search?query=loch+lomond", "https://www.ecosia.org/search?q=loch+lomond", "https://en.wikipedia.org/wiki/Loch_Lomond"):
        adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", f"'{u}'", "-n", PK + "/.MainActivity"); time.sleep(20); t = adb("shell", "top", "-b", "-n", "2", "-d", "3", "-m", "8").split("PID USER")[-1]
        cpu = {k: 0.0 for k in ("gpu", "tab", "main", "surfaceflinger")}
        for l in t.splitlines():
            m = re.match(r"\s*\d+ \S+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S\s*(?:\S\s+)?([\d.]+)", l)
            if not m: continue
            k = "gpu" if ":gpu" in l else "tab" if "sandbox" in l or ":tab" in l else "main" if l.rstrip().endswith(PK) else "surfaceflinger" if "surfaceflinger" in l else None
            if k: cpu[k] += float(m[1])
        t0 = time.time(); adb("exec-out", "screencap", "-p"); print(f"{u[:44]:46}", cpu, "picture in %.1f s" % (time.time() - t0), flush=True)
