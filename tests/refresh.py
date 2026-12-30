#!/usr/bin/env python3
"""Puts this checkout's extensions into an already built main Thistle, to try script changes without compiling.
For tests only:  python3 tests/refresh.py path/to/unpacked/thistle"""
import os, pathlib, shutil, subprocess, sys, tempfile, zipfile
app = pathlib.Path(sys.argv[1]).resolve(); src = pathlib.Path(tempfile.mkdtemp()); os.environ["THISTLE_SRC"] = str(src)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools")); import thistle as T
def opened(jar):
    d = pathlib.Path(tempfile.mkdtemp())
    if subprocess.run(["unzip", "-q", "-o", jar, "-d", d]).returncode > 2: sys.exit(f"can't open {jar}")  # 2: Firefox's own zip layout
    return d
def closed(d, jar):
    jar.unlink()
    with zipfile.ZipFile(jar, "w") as z:
        for f in sorted(d.rglob("*")):
            if f.is_file(): z.write(f, f.relative_to(d).as_posix())
XPI = "toolkit/mozapps/extensions/internal/XPIInstall.sys.mjs"
core = opened(app / "omni.ja"); have = next(core.rglob("XPIInstall.sys.mjs")); (src / XPI).parent.mkdir(parents=True); shutil.copy(have, src / XPI)
(src / "browser/extensions").mkdir(parents=True); (src / "browser/extensions/moz.build").write_text('DIRS += [\n    "newtab",\n]\n')
if T.THEME_FIX[0] in have.read_text(encoding="utf-8"): T.swap(XPI, T.THEME_FIX)
if "thistle.chrome.approved" in have.read_text(encoding="utf-8"): sys.exit("this build already has these changes")
T.extensions(); shutil.copy(src / XPI, have); closed(core, app / "omni.ja")
ui = opened(app / "browser/omni.ja"); to = next(p for p in ui.rglob("builtin-addons/thistle") if p.is_dir())
for name in ("thistle", "thistle-weather"): shutil.copytree(src / "browser/extensions" / name, to.parent / name, dirs_exist_ok=True)
shutil.copy(pathlib.Path(__file__).resolve().parent.parent / "desktop/policies.json", app / "distribution/policies.json"); closed(ui, app / "browser/omni.ja"); print("refreshed", app)
