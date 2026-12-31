"""Writes a release's description from the files in it:  release_notes.py VERSION folder"""
import pathlib, sys
v, have = sys.argv[1], sorted(p.name for p in pathlib.Path(sys.argv[2]).iterdir())
def table(rows):
    rows = [(what, next((x for x in have if x.startswith(f)), None)) for what, f in rows]
    rows = [r for r in rows if r[1]]
    return "| Your device | Download |\n|---|---|\n" + "\n".join(f"| {w} | `{f}` |" for w, f in rows) if rows else ""
main = table([("Windows 10 or later, 64-bit", f"thistle-{v}-windows-x64-setup"), ("Windows, no installer", f"thistle-{v}-windows-x64.zip"), ("Mac with Apple silicon", f"thistle-{v}-macos-arm64"), ("Intel Mac, macOS 10.15 or later", f"thistle-{v}-macos-x64"), ("Linux, 64-bit", f"thistle-{v}-linux-x86_64"), ("FreeBSD", f"thistle-{v}-freebsd"), ("Android 8 or later", f"thistle-{v}-android-arm64"), ("Android on an Intel or AMD device", f"thistle-{v}-android-x86_64"), ("iPhone and iPad, iOS 17 or later (needs signing first)", f"thistle-{v}-ios")])
old = table([("Windows 7, 8 or 8.1, 64-bit", f"thistle-legacy-{v}-windows-x64-setup"), ("Windows 7, 8 or 8.1, 32-bit", f"thistle-legacy-{v}-windows-x86-setup"), ("Mac, macOS 10.12 to 10.14", f"thistle-legacy-{v}-macos-x64"), ("Linux, 32-bit", f"thistle-legacy-{v}-linux-x86")])
news = pathlib.Path(__file__).resolve().parent.parent / "docs/news" / f"{v}.md"
if news.exists(): print(f"## What's new\n\n{news.read_text(encoding='utf-8')}")
print(f"## Thistle {v}\n\n{main}\n")
if old: print(f"## Thistle Legacy {v}\n\nThe same browser for older computers.\n\n> **End of life: March 2027.** Thistle Legacy isn't supported after that. It may still get a security update now and then, but we recommend a main build if your computer can run one.\n\n{old}\n")
print("Windows and macOS warn the first time, because these builds aren't signed with paid certificates. Check a download against `SHA256SUMS`. A system that isn't listed didn't build or didn't pass its tests this time.\n\nThistle is based on Firefox and isn't made or endorsed by Mozilla. Its source is in this repository.")
