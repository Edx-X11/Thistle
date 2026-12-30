#!/usr/bin/env python3
"""Draws every icon and installer picture from extension/icons/thistle.svg into desktop/branding.
Only needed when the icon changes: the results are kept in the repository. Needs Pillow and rsvg-convert."""
import io, json, pathlib, subprocess
from PIL import Image, ImageDraw
ROOT = pathlib.Path(__file__).resolve().parent.parent
SVG, OUT = ROOT / "extension/icons/thistle.svg", ROOT / "desktop/branding"
NIGHT, LINE = (22, 12, 18), (74, 39, 53)
def icon(n, src=SVG):
    return Image.open(io.BytesIO(subprocess.run(["rsvg-convert", "-w", str(n), "-h", str(n), str(src)], check=True, capture_output=True).stdout)).convert("RGBA")
def on(w, h, size, bg=NIGHT, at=None):
    im = Image.new("RGBA", (w, h), bg + (255,)); i = icon(size); im.alpha_composite(i, at or ((w - size) // 2, (h - size) // 2)); return im
def ico(path, sizes, make=icon):
    ims = [make(s) for s in sizes]; ims[-1].save(OUT / path, sizes=[(s, s) for s in sizes], append_images=ims[:-1])
def page(n):  # a document with the icon on it
    k = 4; im = Image.new("RGBA", (n * k, n * k)); d = ImageDraw.Draw(im); a, b = int(n * k * .16), int(n * k * .84)
    d.rounded_rectangle((a, int(n * k * .04), b, int(n * k * .96)), n * k * .06, fill=(251, 244, 245), outline=LINE, width=max(1, n * k // 48))
    im = im.resize((n, n), Image.LANCZOS); i = icon(max(8, n // 2)); im.alpha_composite(i, ((n - i.width) // 2, (n - i.height) // 2)); return im
def private(n):
    im = icon(n); k = Image.new("RGBA", im.size); d = ImageDraw.Draw(k); r = n * .2; d.ellipse((n - 2 * r, n - 2 * r, n - 1, n - 1), fill=(140, 107, 199), outline=NIGHT, width=max(1, n // 32)); im.alpha_composite(k); return im
for d in ("content", "msix/Assets", "stubinstaller"):
    (OUT / d).mkdir(parents=True, exist_ok=True)
for n in (16, 22, 24, 32, 48, 64, 128, 256):
    icon(n).save(OUT / f"default{n}.png")
ico("firefox.ico", (16, 32, 48, 256)); ico("firefox64.ico", (16, 32, 48, 64)); ico("document.ico", (16, 32, 48, 256), page); ico("document_pdf.ico", (16, 32, 48, 256), page)
ico("newtab.ico", (16, 32)); ico("newwindow.ico", (16, 32)); ico("pbmode.ico", (16, 32, 48, 256), private)
for name, make in (("firefox", icon), ("document", page), ("disk", icon)):
    make(1024).save(OUT / f"{name}.icns", append_images=[make(s) for s in (32, 64, 128, 256, 512)])
for p, make in (("VisualElements", icon), ("PrivateBrowsing", private)):
    for s, w in ((150, 300), (70, 142)):
        im = Image.new("RGBA", (w, w)); i = make(int(w * .6)); im.alpha_composite(i, ((w - i.width) // 2,) * 2); im.save(OUT / f"{p}_{s}.png")
on(1440, 880, 300, at=(570, 120)).convert("RGB").save(OUT / "background.png")
on(150, 57, 45, at=(98, 6)).convert("RGB").save(OUT / "wizHeader.bmp"); on(150, 57, 45, at=(7, 6)).convert("RGB").save(OUT / "wizHeaderRTL.bmp"); on(164, 314, 120).convert("RGB").save(OUT / "wizWatermark.bmp")
on(1344, 822, 260, at=(542, 120)).convert("RGB").save(OUT / "stubinstaller/bgstub.jpg", quality=88)
c = OUT / "content"
for n, s in (("", 192), ("@2x", 384)):
    icon(s).save(c / f"about-logo{n}.png"); private(s).save(c / f"about-logo-private{n}.png")
on(300, 236, 180).save(c / "about.png"); (c / "about-logo.svg").write_bytes(SVG.read_bytes()); (c / "document_pdf.svg").write_bytes(SVG.read_bytes())
WORD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 172 42" width="172" height="42" fill="context-fill" fill-opacity="context-fill-opacity"><g fill="none" stroke="context-fill" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h24M16 8v26M36 6v28M36 24q0-7 7-7t7 7v10M60 18v16M88 20q-2-3-7-3-6 0-6 4t7 5q7 1 7 5t-7 4q-6 0-8-4M104 10v18q0 6 6 6M98 18h12M122 6v28M134 26h19q0-9-9-9-10 0-10 9 0 8 10 8 5 0 8-3"/></g><circle cx="60" cy="9" r="3" fill="context-fill"/></svg>'
for n in ("about-wordmark.svg", "firefox-wordmark.svg"):
    (c / n).write_text(WORD, encoding="utf-8")
M = OUT / "msix/Assets"
for n, w, h, s in (("Document44x44", 44, 44, 44), ("LargeTile.scale-200", 620, 620, 320), ("MedTile.scale-200", 300, 300, 170), ("SmallTile.scale-200", 142, 142, 100), ("Square150x150Logo.scale-200", 300, 300, 170), ("Square44x44Logo.altform-lightunplated_targetsize-256", 256, 256, 256), ("Square44x44Logo.altform-unplated_targetsize-256", 256, 256, 256), ("Square44x44Logo.scale-200", 88, 88, 88), ("Square44x44Logo.targetsize-256", 256, 256, 256), ("StoreLogo.scale-200", 100, 100, 100), ("Wide310x150Logo.scale-200", 620, 300, 170)):
    im = Image.new("RGBA", (w, h)); i = icon(s); im.alpha_composite(i, ((w - s) // 2, (h - s) // 2)); im.save(M / f"{n}.png")
print("drew", sum(1 for _ in OUT.rglob("*") if _.is_file()), "files")
