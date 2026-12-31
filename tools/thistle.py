#!/usr/bin/env python3
"""Turns Firefox's source into Thistle's.

    python3 tools/thistle.py fetch            gets the Firefox source named in thistle.json into ./firefox
    python3 tools/thistle.py apply            puts Thistle's name, looks, defaults and built-in extensions into it
    python3 tools/thistle.py build linux      builds and packages it (linux, windows, macos or freebsd)
    python3 tools/thistle.py latest           prints the newest release of this Firefox line, for the update check
    python3 tools/thistle.py update           moves to that release and raises Thistle's own version

Add --legacy to any of these for Thistle Legacy, which is the same browser on the Firefox line Mozilla still patches
for Windows 7 to 8.1 and macOS 10.12 to 10.14. It gets its own source folder, ./firefox-legacy, needs Python 3.11 or
older, and builds windows, windows-x86, macos and linux-x86.

Every change checks that the text it replaces is there exactly once, so a new Firefox that moved something stops
the build with a clear message instead of making a half-changed browser.
"""
import json, os, pathlib, re, shutil, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
C = json.loads((ROOT / "thistle.json").read_text(encoding="utf-8"))
VERSION = (ROOT / "VERSION").read_text().strip()
LEGACY = "--legacy" in sys.argv
LINE = C["legacy" if LEGACY else "firefox"]
FX = pathlib.Path(os.environ.get("THISTLE_SRC", ROOT / ("firefox-legacy" if LEGACY else "firefox"))).resolve()
ROSE, DAWN = "rose@thistle.etworks.xyz", "dawn@thistle.etworks.xyz"

# Firefox lets its default theme take over on a first start unless the chosen one is Mozilla's, whichever loads first
THEME_FIX = ('(!lastSelectedTheme.endsWith("@mozilla.org") &&', '(!/@(mozilla\\.org|thistle\\.etworks\\.xyz)$/.test(lastSelectedTheme) &&')

def run(*a, **k): print("$", *a, flush=True); subprocess.run([str(x) for x in a], check=True, **k)
def swap(path, *pairs):
    f = FX / path; s = f.read_text(encoding="utf-8")
    for old, new in pairs:
        if s.count(old) != 1:
            sys.exit(f"{path}: expected this once, found it {s.count(old)} times. Firefox has changed here:\n    {old[:200]}")
        s = s.replace(old, new)
    f.write_text(s, encoding="utf-8", newline="\n")
def tree(src, dst): shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.md", "__pycache__"))

def stamp(f): m = json.loads(f.read_text(encoding="utf-8")); m["version"] = VERSION; f.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")

def fetch():
    if (FX / "mach").exists(): return print("already have", FX)
    run("git", "clone", "--depth", "1", "--branch", LINE["tag"], LINE["repo"], FX)

def branding():
    b = FX / "browser/branding/thistle"
    if b.exists(): shutil.rmtree(b)
    shutil.copytree(FX / "browser/branding/unofficial", b); tree(ROOT / "desktop/branding", b); (b / "Assets.car").unlink(missing_ok=True)
    p, n, v, site = "browser/branding/thistle/", C["name"], C["vendor"], C["site"]
    swap(p + "configure.sh", ("MOZ_APP_DISPLAYNAME=Nightly", f"MOZ_APP_DISPLAYNAME={n}"), *([] if LEGACY else [("MOZ_MACBUNDLE_ID=nightlyunofficial", f"MOZ_MACBUNDLE_ID={C['slug']}")]))
    for f in ("brand.ftl", "brand.properties"):
        q = b / "locales/en-US" / f; s = q.read_text(encoding="utf-8")
        s = s.replace("Nightly\n", n + "\n").replace("-brand-product-name = Firefox", f"-brand-product-name = {n}").replace("-vendor-short-name = Mozilla", f"-vendor-short-name = {v}"); q.write_text(s, encoding="utf-8")
    q = b / "branding.nsi"; s = q.read_text(encoding="utf-8")
    s = s.replace('"Mozilla Developer Preview"', f'"{n}"').replace('"mozilla.org"', f'"{v}"').replace('"https://www.mozilla.org"', f'"{site}"').replace('"https://support.mozilla.org"', f'"{site}/wiki"')
    s = re.sub(r'(!define URL(?:StubDownload\w+|ManualDownload|SystemRequirements)\s+)".*"', rf'\1"{site}/releases/latest"', s); q.write_text(s, encoding="utf-8")
    q = b / "pref/firefox-branding.js"; q.write_text(q.read_text(encoding="utf-8").replace("https://nightly.mozilla.org", f"{site}/releases"), encoding="utf-8")
    for f in ("firefox", "private_browsing"):
        swap(p + f + ".VisualElementsManifest.xml", ("#14171a" if f == "firefox" else next(iter(re.findall(r"BackgroundColor='(#\w+)'", (b / (f + ".VisualElementsManifest.xml")).read_text()))), "#160c12"))
    q = b / "content/aboutDialog.css"; q.write_text(q.read_text(encoding="utf-8").replace("#130829", "#160c12").replace("hsla(235, 43%, 10%, 0.5)", "#24131b").replace("hsla(235, 43%, 10%, .5)", "#24131b") + "\n/* the name is drawn in the colour of the text */\n#rightBox {\n  -moz-context-properties: fill, fill-opacity;\n  fill: currentColor;\n}\n", encoding="utf-8")
    if LEGACY:
        swap("browser/confvars.sh", ("MOZ_APP_VENDOR=Mozilla\n", f"MOZ_APP_VENDOR={v}\n"), ('if ! test "$HAVE_64BIT_BUILD"; then', "if false; then # Thistle has no stub installer"))
        swap("browser/installer/package-manifest.in", ("@RESPATH@/browser/features/*\n", "@RESPATH@/browser/features/*\n@RESPATH@/distribution/*\n"))
        return swap("browser/moz.configure", ('imply_option("MOZ_SERVICES_HEALTHREPORT", True)\n', ""), ('imply_option("MOZ_NORMANDY", True)\n', ""))
    # the new-style mac icon file still holds Nightly's icon, so macOS uses firefox.icns instead
    swap("browser/app/Makefile.in", ("\tcp -RL $(topsrcdir)/$(MOZ_BRANDING_DIRECTORY)/Assets.car '$(dist_dest)/Contents/Resources/Assets.car'\n", ""))
    swap("browser/app/macbuild/Contents/Info.plist.in", ("\t<key>CFBundleIconName</key>\n\t<string>AppIcon</string>\n", ""))
    swap("browser/installer/package-manifest.in", ("@RESPATH@/Assets.car\n", ""), ("#if defined(BUILT_BY_MOZILLA)\n@RESPATH@/distribution/*\n#endif", "@RESPATH@/distribution/*"))
    swap("browser/moz.configure", ('imply_option("MOZ_APP_VENDOR", "Mozilla")', f'imply_option("MOZ_APP_VENDOR", "{v}")'), ('imply_option("MOZ_SERVICES_HEALTHREPORT", True)\n', ""), ('imply_option("MOZ_NORMANDY", True)\n', ""))

def themes():
    for n in ("rose", "dawn"):
        tree(ROOT / "desktop/themes" / n, FX / "browser/themes/addons" / n)
        stamp(FX / "browser/themes/addons" / n / "manifest.json")
    DARK = "  content/builtin-themes/dark                      (dark/*.svg)" if LEGACY else "  content/builtin-themes/dark/preview.svg "
    swap("browser/themes/addons/jar.mn", (DARK, "".join(f"  content/builtin-themes/{n}/{f}  ({n}/{f})\n" for n in ("rose", "dawn") for f in ("manifest.json", "preview.svg", "icon.svg")) + "\n" + DARK))
    swap("browser/themes/BuiltInThemeConfig.sys.mjs", ("export const BuiltInThemeConfig = new Map([\n", "export const BuiltInThemeConfig = new Map([\n" + "".join(f'  ["{i}", {{ version: "{VERSION}", path: "resource://builtin-themes/{n}/" }}],\n' for n, i in (("rose", ROSE), ("dawn", DAWN)))))

    swap("toolkit/mozapps/extensions/internal/XPIInstall." + ("jsm" if LEGACY else "sys.mjs"), THEME_FIX)
    if LEGACY: swap("browser/themes/BuiltInThemes.sys.mjs", ("`resource://builtin-themes/${activeBuiltInTheme.path}`", "activeBuiltInTheme.path"))  # a slip in 115: the path is already whole

NAME_FIX = ('''      icon_label = gNavigatorBundle.getFormattedString(
        "identity.extension.label",
        [extensionName]
      );
''', '''      // Thistle's own pages are the browser's, not an add-on's
      icon_label = this._pageExtensionPolicy.id.endsWith("@thistle.etworks.xyz") || this._pageExtensionPolicy.id === "thistle@etworks.xyz"
        ? "Thistle"
        : gNavigatorBundle.getFormattedString("identity.extension.label", [extensionName]);
''')
def safari():
    # Firefox opens the folder picker again and again when macOS still says no. Say what helps, once
    swap("browser/components/migration/SafariProfileMigrator.sys.mjs", ('''      if (result == Ci.nsIFilePicker.returnCancel) {
        return false;
      }
    }
    return true;
''', '''      if (result == Ci.nsIFilePicker.returnCancel) {
        return false;
      }
      if (!(await this.hasPermissions())) {
        let open = Services.prompt.confirm(
          win ?? null,
          "macOS won't let Thistle read Safari yet",
          "In System Settings, under Privacy & Security, turn on Thistle in Full Disk Access. Then open Thistle again and import from Safari. You can turn it off afterwards.\\n\\nOpen that page now?"
        );
        if (open) {
          Cc["@mozilla.org/uriloader/external-protocol-service;1"]
            .getService(Ci.nsIExternalProtocolService)
            .loadURI(Services.io.newURI("x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles"));
        }
        return false;
      }
    }
    return true;
'''))
def extensions():
    swap("browser/base/content/browser-siteIdentity.js", NAME_FIX)
    # Unsigned add-ons stay blocked, apart from the exact files chrome/api.js converted after the person said yes
    swap("toolkit/mozapps/extensions/internal/XPIInstall." + ("jsm" if LEGACY else "sys.mjs"), ("    return this.verifySignedStateForRoot(addonId, root);\n", '''    let checked = await this.verifySignedStateForRoot(addonId, root);
    if (
      checked.signedState === AddonManager.SIGNEDSTATE_MISSING &&
      addonId?.endsWith("@chrome.thistle.etworks.xyz") &&
      this.file?.isFile()
    ) {
      try {
        let approved = JSON.parse(Services.prefs.getStringPref("thistle.chrome.approved", "{}"))[addonId];
        if (approved?.includes(await IOUtils.computeHexDigest(this.file.path, "sha256"))) {
          return { signedState: AddonManager.SIGNEDSTATE_SIGNED, signedTypes: [], cert: null };
        }
      } catch (e) {
        Cu.reportError(e);
      }
    }
    return checked;
'''))
    dirs = {"thistle": ROOT / "extension", "thistle-weather": ROOT / "weather"}
    for name, src in dirs.items():
        d = FX / "browser/extensions" / name
        if d.exists(): shutil.rmtree(d)
        tree(src, d)
        if name == "thistle":
            stamp(d / "manifest.json"); f = d / "manifest.json"; m = json.loads(f.read_text(encoding="utf-8"))
            m["experiment_apis"] = {"thistleChrome": {"schema": "chrome/api.json", "parent": {"scopes": ["addon_parent"], "script": "chrome/api.js", "paths": [["thistleChrome"]]}}, "thistleHome": {"schema": "home/api.json", "parent": {"scopes": ["addon_parent"], "script": "home/api.js", "paths": [["thistleHome"]]}}}; f.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
        if LEGACY:  # this Firefox takes built-in extensions as folders named by their ID
            f = d / "manifest.json"; m = json.loads(f.read_text(encoding="utf-8")); g = m["browser_specific_settings"]["gecko"]; g["strict_min_version"] = "115.0"; g.pop("data_collection_permissions", None); f.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
            by = {}
            for q in sorted(p for p in d.rglob("*") if p.is_file()): by.setdefault(q.relative_to(d).parent.as_posix(), []).append(q.relative_to(d).as_posix())
            (d / "moz.build").write_text("".join(f'FINAL_TARGET_FILES.features["{g["id"]}"]' + "".join(f'["{x}"]' for x in k.split("/") if x != ".") + f" += {json.dumps(sorted(v, key=str.lower), indent=4)}\n" for k, v in by.items()), encoding="utf-8")
            continue
        files = sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file())
        (d / "jar.mn").write_text("browser.jar:\n" + "".join(f"    builtin-addons/{name}/{f} ({f})\n" for f in files), encoding="utf-8")
        (d / "moz.build").write_text('JAR_MANIFESTS += ["jar.mn"]\n', encoding="utf-8")
    last = '    "search-detection",\n' if LEGACY else '    "newtab",\n'
    swap("browser/extensions/moz.build", (last + "]", last + "".join(f'    "{n}",\n' for n in dirs) + "]"))

def policies():
    p = (ROOT / "desktop/policies.json").read_text(encoding="utf-8")
    return p.replace("https://addons.mozilla.org/firefox/downloads/latest/ublock-origin/latest.xpi", C["legacy"]["ublock"]) if LEGACY else p  # newer ones need Firefox 128
def blocker():
    # uBlock Origin asks for an option that came after Firefox 115, and the old engine then refuses the whole request, so the
    # blocking that runs inside pages never starts. Let it through: without it, only frames without an address are missed
    if LEGACY: swap("toolkit/components/extensions/schemas/content_scripts.json", ('          "runAt": {\n            "$ref": "extensionTypes.RunAt",\n            "optional": true,\n            "description": "The soonest', '          "matchOriginAsFallback": {\n            "type": "boolean",\n            "optional": true,\n            "description": "Accepted, and ignored."\n          },\n          "runAt": {\n            "$ref": "extensionTypes.RunAt",\n            "optional": true,\n            "description": "The soonest'))

def defaults():
    # Windows' list of apps shows Thistle's version and not the engine's
    f = FX / "browser/installer/windows/nsis/shared.nsh"; s = f.read_text(encoding="utf-8"); shown = VERSION + (" Legacy" if LEGACY else "")
    for old, new in (('"DisplayVersion" "${AppVersion}"', f'"DisplayVersion" "{shown}"'), ('"Comments" "${BrandFullNameInternal} ${AppVersion}$3', f'"Comments" "${{BrandFullNameInternal}} {shown}$3')):
        if s.count(old) != 1: sys.exit(f"shared.nsh: expected {old} once")
        s = s.replace(old, new)
    f.write_text(s, encoding="utf-8", newline="\n")
    f = FX / "browser/app/profile/firefox.js"; s = f.read_text(encoding="utf-8"); f.write_text(s + (ROOT / "desktop/thistle.js").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    d = FX / "browser/app/distribution"; d.mkdir(exist_ok=True); (d / "policies.json").write_text(policies(), encoding="utf-8")
    if LEGACY: q = FX / "browser/app/moz.build"; q.write_text(q.read_text(encoding="utf-8") + '\nFINAL_TARGET_FILES.distribution += ["distribution/policies.json"]\n', encoding="utf-8")
    else: swap("browser/app/distribution/moz.build", ('if CONFIG["BUILT_BY_MOZILLA"]:\n    FINAL_TARGET_FILES.distribution += [\n        "distribution.ini",\n    ]', 'FINAL_TARGET_FILES.distribution += ["policies.json"]'))
    tree(ROOT / "desktop/mozconfigs", FX / "thistle")
    (FX / "browser/config/version_display.txt").write_text(VERSION + ("-legacy" if LEGACY else "") + "\n")

def apply():
    mark = FX / "thistle/.applied"
    if mark.exists(): sys.exit("Thistle is already in this source. For a clean start: git -C {0} checkout . && git -C {0} clean -fd".format(FX.name))
    branding(); themes(); extensions(); safari(); blocker(); __import__("unbrand").run(sys.modules[__name__]); defaults(); mark.write_text(VERSION); print("Thistle", VERSION, "is in", FX)

def build(system):
    can = ("windows", "windows-x86", "macos", "linux-x86") if LEGACY else ("linux", "windows", "macos", "macos-x64", "freebsd")
    if system not in can: sys.exit("build what? " + ", ".join(can))
    if LEGACY: system = "legacy-" + system
    env = {**os.environ, "MOZCONFIG": str(FX / "thistle" / system), "MOZ_NOSPAM": "1"}; mach = [sys.executable, FX / "mach"]
    run(*mach, "build", cwd=FX, env=env); run(*mach, "package", cwd=FX, env=env)

def latest(): print(newest(LINE))
def update():
    """Moves thistle.json to the newest security release of each Firefox line, and Thistle's version up one."""
    moved = []
    for k in ("firefox", "legacy"):
        t = newest(C[k])
        if t != C[k]["tag"]: moved.append(f"{C[k]['tag']} -> {t}"); C[k]["tag"] = t
    if not moved: return print("up to date")
    v = [int(x) for x in VERSION.split(".")]; v[-1] += 1
    (ROOT / "thistle.json").write_text(json.dumps(C, indent=2) + "\n", encoding="utf-8"); (ROOT / "VERSION").write_text(".".join(map(str, v)) + "\n")
    print("\n".join(moved))
def newest(line):
    out = subprocess.run(["git", "ls-remote", "--tags", line["repo"], f"FIREFOX_{line['line']}_*esr_RELEASE"], check=True, capture_output=True, text=True).stdout
    tags = {t for t in re.findall(r"refs/tags/(FIREFOX_[\d_]+esr_RELEASE)", out)}
    return max(tags, key=lambda t: [int(x) for x in re.findall(r"\d+", t)])

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--legacy"]; cmds = {"fetch": fetch, "apply": apply, "latest": latest, "update": update}
    if a[:1] == ["build"]: build(a[1] if len(a) > 1 else "")
    elif a and a[0] in cmds: cmds[a[0]]()
    else: sys.exit(__doc__)
