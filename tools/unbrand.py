"""Takes Mozilla's names, artwork, links and sign-ins out of the source, so Thistle only ever speaks for itself.
What stays: licences and credits (about:license, about:credits, one line in About), the add-on shop at
addons.mozilla.org, and the safety lists the engine fetches in silence. Called by thistle.py apply."""
import pathlib, re, shutil

HERE = pathlib.Path(__file__).resolve().parent.parent
HELP, REPO, HOME = "https://edx-x11.github.io/Thistle/help.html", "https://github.com/Edx-X11/Thistle", "https://edx-x11.github.io/Thistle/"
GLYPHS = re.compile(r"(sidebar/(firefox|foxy)|icons/(firefox-view|window-firefox)|preferences/(mozilla-logo|mozilla-16|relay-logo|monitor-logo|vpn-logo|mdn-logo|solo-ai-logo)|logos/|newtab/.*/firefox|Pocket-Glyph)[^/]*\.svg$")
MOODS = ((re.compile(r"trustpanel-graphic-disabled|shield-cross"), "grey"), (re.compile(r"concern|warning|shield-alert"), "warning"), (re.compile(r"no-connection|security-error|tabs-error"), "offline"), (re.compile(r"trustpanel-graphic-enabled|kit-happy|checkmark|shield-check"), "happy"))
# whole phrases first: these would be untrue with only the name changed
SAYS = [("is backed by the non-profit Mozilla, which administers a completely open certificate authority (CA) store.", "uses a completely open certificate authority (CA) store."),
        ("uses the Mozilla CA store", "uses an open CA store"), ("not in the Mozilla CA store", "not in that store"), ("Mozilla Location", "Location"), ("Mozilla’s policies", "the add-on shop’s policies"), ("automatically installed by Mozilla", "installed automatically"),
        ("Official extension built by Mozilla.", "Official extension."), ("Mozilla does not recognize", "Thistle does not recognize"),
        ("not recognized by Mozilla", "not recognized"), (", backed by the Mozilla Foundation", ""),
        ("Mozilla Developer Network", "Wikipedia"), ("Mozilla Firefox", "Thistle"), ("Firefox", "Thistle"), ("Mozilla VPN", "VPN"), ("Mozilla", "Thistle")]
KEEP = {"aboutMozilla.ftl", "aboutLicense.ftl", "aboutTelemetry.ftl", "aboutdebugging.ftl", "aboutDebugging.ftl"}
# Mozilla's other products keep their own names: they aren't Thistle's, and nothing offers them any more
KEEP_LINE = re.compile(r"migrator-display-name-firefox|^\s*#|community-2 =|^ManufacturerID|^-(lockwise|monitor|mozmonitor|send|mozilla-vpn|focus|relay|thunderbird|fakespot|solo)[\w-]*brand[\w-]* =")


def words(text, kind):
    """The new wording of a language file. Names of messages, tags and references stay as they are."""
    out = []
    for line in text.split("\n"):
        if ("Firefox" not in line and "Mozilla" not in line) or KEEP_LINE.search(line): out.append(line); continue
        if kind == ".dtd": m = re.match(r'^(<!ENTITY\s+\S+\s+["\'])(.*)$', line)
        elif kind == ".properties": m = re.match(r"^([^=]+=)(.*)$", line)
        else: m = re.match(r"^(\s*-?\.?[\w-]+\s*=)(.*)$", line) or re.match(r"^(\s+)(.*)$", line)
        if not m or (kind == ".properties" and line.startswith("#")): out.append(line); continue
        bits = re.split(r"(<[^>]*>|\{[^}]*\}|https?://\S+)", m[2])
        for i in range(0, len(bits), 2):
            for a, b in SAYS: bits[i] = bits[i].replace(a, b)
        out.append(m[1] + "".join(bits))
    return "\n".join(out)


def system(T):
    """What Windows calls it: file types, registered programs, the properties of the .exe. The installer and the program
    must agree on these names, or Thistle can't become the default browser."""
    FX, swap, ini = T.FX, T.swap, "browser/installer/windows/nsis/"
    files = [*(FX / ini).glob("*.ns*"), FX / "toolkit/mozapps/installer/windows/nsis/common.nsh", *(FX / "browser/components/shell").glob("*"), *(FX / "toolkit/mozapps/defaultagent").glob("*"), FX / "browser/components/installerprefs/InstallerPrefs.sys.mjs",
             FX / "browser/components/BrowserGlue.sys.mjs", FX / "browser/components/protocolhandler/WebProtocolHandlerRegistrar.sys.mjs"]
    n = 0
    for f in files:
        if f.suffix not in (".nsi", ".nsh", ".cpp", ".h", ".mjs", ".js") or not f.exists() or f.name.startswith("test"): continue
        old = f.read_text(encoding="utf-8", errors="surrogateescape")
        new = re.sub(r"Firefox(?=(?:HTML|PDF|URL)\b)", "Thistle", old); new = re.sub(r"(Software\\{1,2}Mozilla\\{1,2}|(?<=[\"0])\\?Mozilla\\)Firefox(?=[\\\"\s])", r"\1Thistle", new, flags=re.I)
        if new != old: f.write_text(new, encoding="utf-8", errors="surrogateescape", newline="\n"); n += 1
    if n < 7: raise SystemExit(f"only {n} Windows files changed: Firefox has moved them")
    swap("browser/components/shell/WindowsDefaultBrowser.cpp", ('L"Firefox-"', 'L"Thistle-"'))
    swap("browser/components/shell/ShellService.sys.mjs", ('      "Firefox", // For', '      "Thistle",\n      "Firefox", // For'))
    f = FX / ini / "defines.nsi.in"; s = f.read_text(encoding="utf-8")
    for name in ("AppName", "DDEApplication", "AppRegName", "BrandProductName"):
        s, k = re.subn(rf'(!define {name}\s+)"Firefox"', r'\1"Thistle"', s)
        if k != 1: raise SystemExit(f"defines.nsi.in: no {name}")
    f.write_text(s, encoding="utf-8", newline="\n")
    # Thistle up to 0.1.5 was registered under Firefox's names. The number at the end is this folder's, so a real Firefox is left alone
    tidy = "".join(f'  DeleteRegKey {h} "Software\\Classes\\Firefox{k}-$AppUserModelID"\n' for h in ("HKLM", "HKCU") for k in ("HTML", "PDF", "URL")) + "".join(f'  DeleteRegKey {h} "Software\\Clients\\StartMenuInternet\\Firefox-$AppUserModelID"\n  DeleteRegValue {h} "Software\\RegisteredApplications" "Firefox-$AppUserModelID"\n  DeleteRegValue {h} "Software\\Mozilla\\Firefox\\TaskBarIDs" "$INSTDIR"\n' for h in ("HKLM", "HKCU"))
    a = "  ; On install always add the ThistleHTML-"
    swap(ini + "installer.nsi", (a, "  ; Thistle up to 0.1.5 used Firefox's names\n" + tidy + "\n" + a))
    f = FX / ini / "shared.nsh"; s = f.read_text(encoding="utf-8", errors="surrogateescape")
    if s.count('"Publisher" "Mozilla"') != 1: raise SystemExit("shared.nsh: no publisher")
    f.write_text(s.replace('"Publisher" "Mozilla"', f'"Publisher" "{T.C["vendor"]}"'), encoding="utf-8", errors="surrogateescape", newline="\n")
    f = FX / "browser/installer/windows/app.tag"; b = f.read_bytes()
    if b.count(b"Mozilla Firefox") != 1: raise SystemExit("app.tag has changed")
    f.write_bytes(b.replace(b"Mozilla Firefox", b"Thistle"))
    f = FX / "browser/app/module.ver"; b = f.read_bytes(); eol = b"\r\n" if b"\r\n" in b else b"\n"
    b, k = re.subn(rb"(?m)^(WIN32_MODULE_COMPANYNAME=)[^\r\n]*", rb"\1" + T.C["vendor"].encode(), b); b, k2 = re.subn(rb"(?m)^(WIN32_MODULE_COPYRIGHT=)[^\r\n]*", rb"\1Maddie (E_DX) and the open-source contributors; available under the MPL 2 license.", b); b, k3 = re.subn(rb"(?m)^(WIN32_MODULE_TRADEMARKS=)[^\r\n]*", rb"\1" + T.C["vendor"].encode(), b)
    if (k, k2, k3) != (1, 1, 1): raise SystemExit("module.ver has changed")
    f.write_bytes(b)
    f = FX / "config/create_rc.py"; s = f.read_text(encoding="utf-8")
    for a, b in (('"WIN32_MODULE_COMPANYNAME", "Mozilla Foundation"', f'"WIN32_MODULE_COMPANYNAME", "{T.C["vendor"]}"'), ('"WIN32_MODULE_TRADEMARKS", "Mozilla"', f'"WIN32_MODULE_TRADEMARKS", "{T.C["vendor"]}"')):
        if s.count(a) != 1: raise SystemExit(f"create_rc.py: no {a}")
        s = s.replace(a, b)
    f.write_text(s, encoding="utf-8", newline="\n")
    f = FX / "browser/app/firefox.exe.manifest"; b = f.read_bytes()
    if b.count(b"Firefox") < 2: raise SystemExit("firefox.exe.manifest has changed")
    f.write_bytes(b.replace(b"Firefox", b"Thistle"))
    f = FX / "widget/windows/WindowsSMTCProvider.cpp"; s = f.read_text(encoding="utf-8"); f.write_text(s.replace('L"Firefox-MediaKeys"', 'L"Thistle-MediaKeys"').replace('L"Firefox Media Keys"', 'L"Thistle Media Keys"'), encoding="utf-8", newline="\n")
    swap("browser/app/nsBrowserApp.cpp", ('wide_msg, L"Firefox",', 'wide_msg, L"Thistle",'))
    if not T.LEGACY: swap("browser/installer/package-manifest.in", ("#if defined(DESKTOP_LAUNCHER_ENABLED)\n@BINPATH@/desktop-launcher/desktop-launcher@BIN_SUFFIX@\n#endif\n", ""))  # it would download Firefox
    print(f"Windows knows it as Thistle: {n} files")


def run(T):
    system(T)
    FX, swap = T.FX, T.swap
    # ---- artwork
    art, n = HERE / "desktop/art", 0
    for name in (art / "replaces.txt").read_text().split():
        f = FX / name
        if not f.exists(): continue
        if f.suffix == ".svg": shutil.copy(art / (("glyph" if GLYPHS.search(name) else next((k for r, k in MOODS if r.search(name)), "thistle")) + ".svg"), f)
        else: shutil.copy(HERE / "desktop/branding/default256.png", f)  # .gif and .webp too: the browser goes by what's inside
        n += 1
    if n < (40 if T.LEGACY else 90): raise SystemExit(f"only {n} pictures replaced: Firefox has moved them")
    # ---- wording
    seen = 0
    for d in ("browser/locales/en-US", "toolkit/locales/en-US", "devtools/client/locales/en-US", "devtools/shared/locales/en-US", "dom/locales/en-US", "security/manager/locales/en-US", "browser/extensions"):
        for f in (FX / d).rglob("*"):
            if f.suffix not in (".ftl", ".properties", ".dtd") or f.name in KEEP or "test" in f.parts: continue
            old = f.read_text(encoding="utf-8"); new = words(old, f.suffix)
            if new != old: f.write_text(new, encoding="utf-8", newline="\n"); seen += 1
    if seen < 15: raise SystemExit(f"only {seen} language files changed: Firefox has moved them")
    f = FX / "browser/locales/en-US/browser/aboutDialog.ftl"; s = f.read_text(encoding="utf-8")
    s = re.sub(r"(?m)^community-2 = .*$", 'community-2 = { -brand-short-name } is made by <label data-l10n-name="community-mozillaLink">Maddie (E_DX)</label> for { -vendor-short-name }. Its engine comes from the open-source Firefox project and its <label data-l10n-name="community-creditsLink">contributors</label>.', s)
    s = re.sub(r"(?m)^helpus = .*$", 'helpus = Free and open source: <label data-l10n-name="helpus-donateLink">see the code</label> or <label data-l10n-name="helpus-getInvolvedLink">join in</label>.', s); f.write_text(s, encoding="utf-8", newline="\n")
    # ---- links
    f = FX / "browser/base/content/aboutDialog.xhtml"; s = f.read_text(encoding="utf-8")
    for a, b in ((r'href="[^"]*"( data-l10n-name="community(-exp)?-mozillaLink")', rf'href="{HOME}"\1'), (r'href="[^"]*"( data-l10n-name="helpus-donateLink")', rf'href="{REPO}"\1'), (r'href="[^"]*"( data-l10n-name="helpus-getInvolvedLink")', rf'href="{REPO}/wiki/Contributing"\1'),
                 (r'<label is="text-link" class="bottom-link" href="[^"]*legal/terms[^"]*"[^>]*/>', ""), (r'<label [^>]*href="about:rights"[^>]*/>', ""), (r'href="https://www\.mozilla\.org/privacy[^"]*"', f'href="{REPO}/wiki/Privacy"')):
        s = re.sub(a, b, s)
    if re.search(r'href="https?://[^"]*(mozilla|firefox)', s): raise SystemExit("aboutDialog.xhtml still links to Mozilla")
    f.write_text(s, encoding="utf-8", newline="\n")
    for f in [*(FX / "browser/components/preferences").rglob("*.js"), *(FX / "browser/components/preferences").rglob("*.mjs"), *(FX / "browser/components/preferences").rglob("*.xhtml"), *(FX / "browser/base/content").glob("default-bookmarks.html*")]:
        if "tests" in f.parts or ".stories." in f.name: continue
        old = f.read_text(encoding="utf-8"); new = old.replace('"https://connect.mozilla.org/"', f'"{REPO}/issues"')
        new = re.sub(r"https://(?:www|support|relay|monitor|future|developer|donate|foundation|connect|vpn|blog\.nightly|planet|nightly|accounts)\.(?:mozilla\.org|firefox\.com)(?:/[^\"'`\s]*)?", HELP, new)
        if new != old: f.write_text(new, encoding="utf-8", newline="\n")
    for d, kinds in (("browser/components/aboutlogins/content", ("*.html", "*.mjs")), ("browser/components/urlbar", ("*.mjs",)), ("browser/components/firefoxview", ("*.mjs",)), ("toolkit/mozapps/extensions/content", ("*.js", "*.mjs"))):
        for f in (g for k in kinds for g in (FX / d).glob(k)):
            old = f.read_text(encoding="utf-8"); new = re.sub(r"https://(?:support\.mozilla\.org/(?:kb|products)/|www\.mozilla\.org/firefox/new/)[^\"'`\s]*", lambda m: REPO + "/releases/latest" if "firefox/new" in m[0] else HELP, old)
            if new != old: f.write_text(new, encoding="utf-8", newline="\n")
    n_marks = 0
    for f in (FX / "browser/base/content").glob("default-bookmarks.html*"):
        s = f.read_text(encoding="utf-8")
        for key, to in (("get-help", HELP), ("customize", REPO + "/wiki/Moods"), ("community", REPO + "/wiki/Contributing"), ("about", HOME)):
            s, k = re.subn(rf'href="[^"]*"([^>]*data-l10n-id="default-bookmarks-firefox-{key}")', rf'href="{to}"\1', s); n_marks += k
        f.write_text(s, encoding="utf-8", newline="\n")
    if n_marks < 4: raise SystemExit("the default bookmarks have changed")
    # the terms Mozilla sets for its own Firefox aren't Thistle's: about:rights shows the open-source licences instead
    f = FX / "browser/components/about/AboutRedirector.cpp"; s = f.read_text(encoding="utf-8")
    s, k = re.subn(r'\{"rights", "[^"]*",[^}]*\}', '{"rights", "chrome://global/content/license.html",\n     nsIAboutModule::URI_SAFE_FOR_UNTRUSTED_CONTENT |\n         nsIAboutModule::MAKE_LINKABLE}', s)
    if k != 1: raise SystemExit("about:rights has moved")
    f.write_text(s, encoding="utf-8", newline="\n")
    f = FX / "docshell/base/nsAboutRedirector.cpp"; s = f.read_text(encoding="utf-8")
    s, k = re.subn(r'\{"mozilla", "[^"]*",[^}]*\}', '{"mozilla", "chrome://global/content/license.html",\n     nsIAboutModule::URI_SAFE_FOR_UNTRUSTED_CONTENT |\n         nsIAboutModule::HIDE_FROM_ABOUTABOUT}', s)
    if k != 1: raise SystemExit("about:mozilla has moved")
    f.write_text(s, encoding="utf-8", newline="\n")
    f = FX / "browser/components/tabunloader/content/aboutUnloads.html"; s = f.read_text(encoding="utf-8"); f.write_text(s.replace("https://firefox-source-docs.mozilla.org/browser/tabunloader/", HELP + "?topic=memory"), encoding="utf-8", newline="\n")
    # ---- Firefox View is Thistle View, address and all
    n_view = 0
    for d in ("browser", "toolkit", "dom/security"):
        for f in (FX / d).rglob("*"):
            if f.suffix not in (".mjs", ".js", ".cpp", ".conf", ".json", ".html", ".xhtml") or {"test", "tests", "docs", "node_modules"} & set(f.parts): continue
            try: old = f.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError): continue
            if "firefoxview" not in old: continue
            new = old.replace("about:firefoxview", "about:thistleview")
            if f.name == "AboutRedirector.cpp": new = new.replace('{"firefoxview', '{"thistleview')
            if f.name == "components.conf": new = new.replace("'firefoxview", "'thistleview")
            if new != old: f.write_text(new, encoding="utf-8", newline="\n"); n_view += 1
    # ...and shows the tabs as pictures: desktop/view
    for f in (HERE / "desktop/view").iterdir(): shutil.copy(f, FX / "browser/components/firefoxview" / f.name)
    swap("browser/components/firefoxview/jar.mn", ("    content/browser/firefoxview/firefoxview.html\n", "    content/browser/firefoxview/firefoxview.html\n    content/browser/firefoxview/thistleview.css\n    content/browser/firefoxview/thistleview.html\n    content/browser/firefoxview/thistleview.js\n"))
    swap("browser/components/about/AboutRedirector.cpp", ('{"thistleview", "chrome://browser/content/firefoxview/firefoxview.html"', '{"thistleview", "chrome://browser/content/firefoxview/thistleview.html"'))
    if n_view < 10: raise SystemExit(f"Thistle View: only {n_view} files name its address")
    # ---- settings: no accounts, and no "managed by your organization" for the two extensions Thistle brings
    own = 'if (\n    Services.policies.status == Services.policies.ACTIVE &&\n    Object.keys(Services.policies.getActivePolicies() ?? {}).some(p => p != "ExtensionSettings")\n  ) {'
    swap("browser/components/preferences/preferences.js", ("function maybeDisplayPoliciesNotice() {\n  if (Services.policies.status == Services.policies.ACTIVE) {", "function maybeDisplayPoliciesNotice() {\n  " + own))
    # Mozilla's e-mail masks need a Mozilla account. Hidden by style, because the page's own script sometimes shows the row again
    f = FX / "browser/components/preferences/privacy.inc.xhtml"
    if f.read_text(encoding="utf-8").count('id="relayIntegrationBox"') != 1: raise SystemExit("the e-mail masks row has moved")
    f = FX / "browser/themes/shared/preferences/preferences.css"; f.write_text(f.read_text(encoding="utf-8") + "\n#relayIntegrationBox {\n  display: none !important;\n}\n", encoding="utf-8", newline="\n")
    if not T.LEGACY: swap("browser/components/preferences/config/privacy.mjs", ('  visible: () => {\n    return lazy.FirefoxRelay.isAvailable;', '  visible: () => {\n    return false;'))
    # Thistle's own protection isn't an extension to disable
    swap("browser/components/preferences/extensionControlled.js", ("  // Show the controlling extension row and hide the old label.\n", '  if (elements.button && addon.id == "thistle@etworks.xyz") {\n    elements.button.hidden = true;\n  }\n  // Show the controlling extension row and hide the old label.\n'))
    if T.LEGACY:
        f = FX / "browser/extensions/screenshots/manifest.json"; f.write_text(f.read_text(encoding="utf-8").replace("Firefox Screenshots", "Thistle Screenshots"), encoding="utf-8", newline="\n")
        swap("browser/base/content/utilityOverlay.js", ('  document.getElementById("feedbackPage").disabled =', '  document.getElementById("helpSwitchDevice").hidden = true;\n  document.getElementById("feedbackPage").disabled ='))
    else:
        swap("browser/components/preferences/preferences.js", ('      "accountDisabled",\n      "account",\n      "sync",\n', ""), ('l10nId: "account-sync-section",\n    iconSrc: "chrome://browser/skin/fxa/avatar-empty.svg"', 'l10nId: "account-sync-section",\n    iconSrc: "chrome://browser/skin/preferences/category-general.svg"'), ('categorySync.iconSrc = "chrome://browser/skin/fxa/avatar-empty.svg"', 'categorySync.iconSrc = "chrome://browser/skin/preferences/category-general.svg"'))
        # the shield panel in rose instead of violet
        f = FX / "browser/themes/shared/controlcenter/panel.css"; s = f.read_text(encoding="utf-8")
        for a, b in (("light-dark(var(--color-violet-10), var(--color-violet-90))", "light-dark(#f7dfe3, #4a2a34)"), ("1px solid var(--color-violet-20)", "1px solid #c46b78")):
            if a not in s: raise SystemExit(f"panel.css: no {a}")
            s = s.replace(a, b)
        f.write_text(s, encoding="utf-8", newline="\n")
        f = FX / "browser/locales/en-US/browser/preferences/preferences.ftl"; s = f.read_text(encoding="utf-8")
        if s.count("Account and sync\n") < 3: raise SystemExit("preferences.ftl: no 'Account and sync'")
        f.write_text(re.sub(r"(= )Account and sync(?=\n)", r"\1General", s), encoding="utf-8", newline="\n")
        f = FX / "browser/base/content/browser-menubar.inc.xhtml"; s = f.read_text(encoding="utf-8"); a = '                <menuitem id="helpSwitchDevice"\n'
        if s.count(a) != 1: raise SystemExit("the help menu has changed")
        f.write_text(s.replace(a, a + '                          hidden="true"\n'), encoding="utf-8", newline="\n")
    print(f"unbranded: {n} pictures, {seen} language files")
