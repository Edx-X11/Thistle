#!/usr/bin/env python3
"""Gets the Microsoft files a Windows build on Linux needs, as Mozilla's own builders do: the Visual C++ and Windows
SDK headers (Mozilla's get_vs.py) and the Windows App SDK's DLLs. Addresses and checksums come from Firefox's source.
Prints the settings for the build. Needs msitools and unzip."""
import hashlib, os, pathlib, re, subprocess, sys, tempfile, urllib.request
FX = pathlib.Path(__file__).resolve().parent.parent / ("firefox-legacy" if "--legacy" in sys.argv else "firefox")
HOME = pathlib.Path.home() / ".mozbuild"
note = lambda *a: print(*a, file=sys.stderr, flush=True)

vs = HOME / "vs"
if not (vs / "overlay.yaml").exists():
    yaml = max(p for p in (FX / "build/vs").glob("vs*.yaml") if "aarch64" not in p.name)
    note("Visual C++ and the Windows SDK, from", yaml.name)
    r = subprocess.run([sys.executable, "mach", "--no-interactive", "python", "--virtualenv", "build", "taskcluster/scripts/misc/get_vs.py", yaml.relative_to(FX), vs], cwd=FX, capture_output=True, text=True)
    if r.returncode: sys.exit((r.stdout + r.stderr)[-4000:])

if "--legacy" in sys.argv: sys.exit(print(f"WINSYSROOT={vs}"))  # Firefox 115 doesn't use the App SDK

app = HOME / "winappsdk"
if not app.exists():
    entry = re.search(r"^windowsappsdk-redist:\n(?:[ \t].*\n|\n)+", (FX / "taskcluster/kinds/fetch/toolchains.yml").read_text(), re.M)[0]
    url, want = re.search(r"url: (https://\S+)", entry)[1], re.search(r"sha256: ([0-9a-f]{64})", entry)[1]
    script = (FX / "taskcluster/scripts/misc/build-WindowsAppSDK.sh").read_text()
    short = re.search(r"^\s*- '?(\d+(?:\.\d+)?)'?\s*$|arguments: \['x64', '(\d+(?:\.\d+)?)'\]", re.search(r"^win64-WindowsAppSDK:\n(?:[ \t].*\n|\n)+", (FX / "taskcluster/kinds/toolchain/misc.yml").read_text(), re.M)[0], re.M)
    with tempfile.TemporaryDirectory(dir=HOME) as t:
        t = pathlib.Path(t); note("Windows App SDK, from", url); h = hashlib.sha256()
        with urllib.request.urlopen(url) as src, open(t / "sdk.zip", "wb") as out:
            while b := src.read(1 << 20): h.update(b); out.write(b)
        if h.hexdigest() != want: sys.exit(f"The Windows App SDK isn't the file Mozilla uses: {h.hexdigest()}, expected {want}")
        msix = f"MSIX/win10-x64/Microsoft.WindowsAppRuntime.{short[1] or short[2]}.msix"
        subprocess.run(["unzip", "-q", "-j", t / "sdk.zip", f"*{msix}", "-d", t], check=True)
        got = t / "dlls"; got.mkdir()
        subprocess.run(["unzip", "-q", next(t.glob("*.msix")), *re.findall(r"^cp (\S+\.dll) ", script, re.M), "-d", got], check=True)
        got.rename(app)
print(f"WINSYSROOT={vs}\nMOZ_WINDOWS_APP_SDK_DIR={app}")
