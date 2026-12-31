"""What makes the emulator freeze? Opens one address in one app and watches the device."""
import subprocess, sys, time, re
apk, what, url = sys.argv[1:4]; PK = "xyz.etworks.thistle"
def adb(*a, secs=60):
    t = time.time()
    try: r = subprocess.run(["adb", *a], capture_output=True, text=True, timeout=secs).stdout
    except subprocess.TimeoutExpired: r = "TIMEOUT"
    return r, time.time() - t
adb("install", "-r", "-g", apk, secs=240)
top = subprocess.Popen("adb shell 'while true; do echo ==; date; grep -E \"MemAvail|SwapFree\" /proc/meminfo; top -b -n 1 -m 7 -o PID,%CPU,RES,ARGS | tail -8; sleep 4; done' > top.txt", shell=True); log = subprocess.Popen("adb logcat > logcat.txt", shell=True)
pk = PK if what == "thistle" else "org.chromium.webview_shell"
adb("shell", "am", "start", "-W", "-n", PK + "/.MainActivity", "-a", "android.intent.action.VIEW", "-d", "https://example.com/"); time.sleep(20)
adb("shell", f"am start -W -n {PK}/.MainActivity -a android.intent.action.VIEW -d '{url}'", secs=90)
worst = 0
for i in range(30):
    r, t = adb("shell", "echo", "hi", secs=30); worst = max(worst, t); time.sleep(4)
host = subprocess.run("uptime; free -m; ps aux --sort=-%cpu | head -5 | cut -c1-120", shell=True, capture_output=True, text=True).stdout
top.kill(); log.kill(); print(f"SLOWEST {worst:.1f}s for {url}"); print(host)
t = open("top.txt", errors="replace").read().split("=="); print("==".join(t[-6:]))
l = open("logcat.txt", errors="replace").read().split("\n"); print("\n".join(x[:220] for x in l if re.search(r"lowmemory|lmkd|Watchdog|ANR|OutOfMem|am_kill|has died|Gecko.*(crash|OOM)|FATAL", x))[-3000:]); print("LAST"); print("\n".join(x[:200] for x in l[-25:]))
