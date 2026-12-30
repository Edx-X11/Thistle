#!/usr/bin/env python3
"""Puts this checkout's extensions into an already built Thistle, to try script changes without compiling.
For tests only:  python3 tests/refresh.py path/to/unpacked/thistle [--legacy]"""
import os, pathlib, shutil, subprocess, sys, tempfile, zipfile
app = pathlib.Path(sys.argv[1]).resolve(); src = pathlib.Path(tempfile.mkdtemp()); os.environ["THISTLE_SRC"] = str(src)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools")); import thistle as T
def opened(jar):
    d = pathlib.Path(tempfile.mkdtemp())
    if shutil.which("unzip"): bad = subprocess.run(["unzip", "-q", "-o", jar, "-d", d]).returncode > 2  # 2: Firefox's own zip layout
    else: subprocess.run(["7z", "x", "-y", "-bso0", f"-o{d}", str(jar)]); bad = not any(d.iterdir())
    if bad: sys.exit(f"can't open {jar}")
    return d
def closed(d, jar):
    jar.unlink()
    with zipfile.ZipFile(jar, "w") as z:
        for f in sorted(d.rglob("*")):
            if f.is_file(): z.write(f, f.relative_to(d).as_posix())
def put(name, text): f = src / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text, encoding="utf-8")
XPI = "toolkit/mozapps/extensions/internal/XPIInstall." + ("jsm" if T.LEGACY else "sys.mjs")
core = opened(app / "omni.ja"); have = next(core.rglob(pathlib.Path(XPI).name)); before = have.read_text(encoding="utf-8"); put(XPI, before)
if T.THEME_FIX[0] in before: T.swap(XPI, T.THEME_FIX)
put("browser/extensions/moz.build", 'DIRS += [\n    "' + ("search-detection" if T.LEGACY else "newtab") + '",\n]\n')
if "thistle.chrome.approved" in before: T.swap = lambda path, *pairs: None  # the browser's side is already in
ui = opened(app / "browser/omni.ja"); bar = next(ui.rglob("browser-siteIdentity.js")); t = bar.read_text(encoding="utf-8"); put("browser/base/content/browser-siteIdentity.js", t); bar.write_text(t.replace(*T.NAME_FIX), encoding="utf-8")
T.extensions(); shutil.copy(src / XPI, have); closed(core, app / "omni.ja")
if T.LEGACY:  # built-in extensions are files named by their ID
    for name in ("thistle", "thistle-weather"):
        d = src / "browser/extensions" / name; (d / "moz.build").unlink(); at = app / "browser/features" / (T.json.loads((d / "manifest.json").read_text(encoding="utf-8"))["browser_specific_settings"]["gecko"]["id"] + ".xpi")
        if not at.exists(): sys.exit(f"no {at}")
        closed(d, at)
else:
    to = next(p for p in ui.rglob("builtin-addons/thistle") if p.is_dir())
    for name in ("thistle", "thistle-weather"): shutil.copytree(src / "browser/extensions" / name, to.parent / name, dirs_exist_ok=True)
closed(ui, app / "browser/omni.ja")
(app / "distribution/policies.json").write_text(T.policies(), encoding="utf-8"); print("refreshed", app)
