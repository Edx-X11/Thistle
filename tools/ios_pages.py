#!/usr/bin/env python3
"""Builds ios/Pages: each of Thistle's pages as one HTML file, the page-script engine, and the tracker list."""
import json, pathlib, re
R = pathlib.Path(__file__).resolve().parent.parent; E, W, OUT = R / "extension", R / "weather", R / "ios/Pages"
OUT.mkdir(exist_ok=True); read = lambda p: p.read_text(encoding="utf-8")
BACK = ["shared/parser.js", "shared/interp.js", "shared/meta.js", "desk.js", "mood/draw.js", "mood/sound.js", "mood/mood.js", "past/archive.js", "patch/account.js", "vault/core.js", "background.js"]
script = lambda s: "<script>" + re.sub(r"</(script)", r"<\\/\1", s, flags=re.I) + "</script>"
def page(src, extra=(), files=None):
    html, d = read(src), src.parent
    html = re.sub(r'<link rel="stylesheet" href="([^"]+)">', lambda m: "<style>" + read(d / m[1]) + "</style>", html)
    head = script("globalThis.FILES=" + json.dumps(files or {}) + ";\n" + read(R / "ios/shim.js")) + "".join(script("(()=>{" + "\n".join(read(E / f) for f in extra) + "\n})()") if extra else "" for _ in (0,))
    first = html.index("<script src=")
    html = html[:first] + head + html[first:]
    return re.sub(r'<script src="([^"]+)"></script>', lambda m: script(read(d / m[1])), html)
starters = {f"starters/{p.name}": read(p) for p in sorted((E / "scripts/starters").glob("*.rbis"))}
made = {"patch.html": page(E / "patch/patch.html"), "feeds.html": page(E / "feeds/feeds.html"), "vault.html": page(E / "vault/vault.html", BACK), "fill.html": page(E / "vault/fill.html", BACK), "scripts.html": page(E / "scripts/scripts.html", BACK, starters), "weather.html": page(W / "panel.html"),
        "engine.js": "\n".join(read(E / f"shared/{n}.js") for n in ("parser", "interp", "meta", "keep", "page-api", "bridge"))}
# trackers.json: the best-known trackers and ad servers, for WebKit's own blocker
HOSTS = "doubleclick.net googlesyndication.com googleadservices.com google-analytics.com googletagmanager.com googletagservices.com adservice.google.com connect.facebook.net facebook.com/tr amazon-adsystem.com adnxs.com criteo.com criteo.net taboola.com outbrain.com scorecardresearch.com quantserve.com hotjar.com mixpanel.com segment.io segment.com fullstory.com clarity.ms bat.bing.com ads-twitter.com analytics.tiktok.com pubmatic.com rubiconproject.com openx.net casalemedia.com moatads.com chartbeat.com newrelic.com nr-data.net adsrvr.org bluekai.com demdex.net krxd.net mathtag.com smartadserver.com teads.tv sharethrough.com zedo.com yieldmo.com branch.io appsflyer.com adjust.com".split()
rule = lambda h: {"trigger": {"url-filter": r"^https?://([^/]+\.)?" + re.escape(h).replace(r"\-", "-") + ("[/:]" if "/" not in h else ""), "load-type": ["third-party"]}, "action": {"type": "block"}}
made["trackers.json"] = json.dumps([rule(h) for h in HOSTS], indent=1)
for n, s in made.items(): (OUT / n).write_text(s, encoding="utf-8")
print("built", ", ".join(f"{n} ({len(s) // 1024} KB)" for n, s in made.items()))
