#!/usr/bin/env python3
"""Refreshes weather/ from EDX Live Weather: builds its Firefox extension and adds Thistle's sidebar panel.

    python3 tools/update_weather.py path/to/E_DX-s-weather-script
"""
import json, pathlib, subprocess, sys, zipfile

src, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(__file__).resolve().parent.parent / "weather"
subprocess.run([sys.executable, "vrchat/build.py", "extension"], cwd=src, check=True)
made = max(src.glob("dist/edx-live-weather-*-firefox.zip"), key=lambda p: p.stat().st_mtime)
with zipfile.ZipFile(made) as z:
    for n in z.namelist():
        p = (out / n).resolve()
        if not p.is_relative_to(out):
            sys.exit(f"unexpected path in the zip: {n}")
        if not n.endswith("/"):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(z.read(n))
f = out / "manifest.json"
m = json.loads(f.read_text(encoding="utf-8"))
m["browser_specific_settings"]["gecko"]["id"] = "weather@thistle.etworks.xyz"  # so the one from the store can sit beside it
m["action"]["default_area"] = "navbar"
m["sidebar_action"] = {"default_title": "EDX Live Weather", "default_panel": "panel.html", "default_icon": m["action"]["default_icon"], "open_at_install": False}
m["permissions"] = sorted({*m["permissions"], "geolocation"})  # asked for again when "Use where I am now" is pressed
csp = m["content_security_policy"]
csp["extension_pages"] = csp["extension_pages"].replace("https://api.open-meteo.com", "https://api.open-meteo.com https://geocoding-api.open-meteo.com")
f.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
print("weather/ is now EDX Live Weather", m["version"])
