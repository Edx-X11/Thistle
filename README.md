<p align="center"><img src="docs/thistle.png" alt="Thistle icon" width="96"></p>

<h1 align="center">Thistle</h1>

<p align="center"><b>The browser you define.</b> Themed with <a href="https://github.com/Edx-X11/E_DX-Rose">E_DX Rose</a>.<br>
Script any page in <a href="https://script.etworks.xyz/">RBIScript</a>, chat browser to browser, and keep your feeds, passwords and weather in one place.</p>

<p align="center"><img src="docs/mood.png" alt="A new tab in the Rainy Tower mood" width="720"></p>

<p align="center"><a href="https://edx-x11.github.io/Thistle/#get"><b>Download</b></a> · <a href="https://edx-x11.github.io/Thistle/">Website</a> · <a href="https://github.com/Edx-X11/Thistle/wiki">Guide</a> · <a href="https://edx-x11.github.io/Thistle/moods.html">Moods</a> · <a href="https://youtu.be/qrbiyO9s9ag">Video</a></p>

<p align="center"><img src="docs/patch-code.png" alt="Code shared and run in a Patch chat room" height="330"> <img src="docs/weather.png" alt="The weather panel" height="330"> <img src="docs/time-machine.png" alt="The time machine" height="330"></p>

## What's in it

- **Page scripts in RBIScript.** Restyle a site, hide its clutter or add a shortcut in a few lines. Six starters are included. Scripts start switched off, only run on the pages they name, and only talk to sites they list. [How to write one](wiki/Page-Scripts.md)
- **Moods.** A look, a picture and a quiet sound for each workspace, written in RBIScript or made from a form. Use your own pictures, or have Thistle draw one (desktop). [Make one](wiki/Moods.md)
- **Time machine.** See a page as it was years ago, and have copies of your own sites saved to the Wayback Machine by themselves. [How, and what's never sent](wiki/Time-Machine.md)
- **Firefox and Chrome extensions.** Firefox's install as normal. On a computer, Thistle also converts most of Chrome's. [What works](wiki/Extensions.md)
- **Old Flash games and animations.** [Ruffle](https://ruffle.rs/), a safe stand-in for Flash Player, comes installed (desktop).
- **The Patch.** IRC-style rooms straight between browsers. From 0.1.6, scrambled through public relays when two networks won't connect. Messages are signed, and rooms with a password are encrypted end to end. Share code and run RBIScript in the chat, watch a video together, or ask the weather bot. Accounts lock with a password and an authenticator app. [How it works, and its limits](wiki/The-Patch.md)
- **Feeds.** Follow RSS, Atom and JSON feeds, bring them in or out as OPML, and write a feed of your own.
- **The Vault.** Logins under AES-256-GCM with a PBKDF2-HMAC-SHA256 key. Imports from Chrome, Edge, Brave, Opera, Firefox, Safari, Bitwarden and others. [Details](wiki/The-Vault.md)
- **[EDX Live Weather](https://github.com/Edx-X11/E_DX-s-weather-script)** in the toolbar and sidebar, for where you really are or any town you name.
- **Workspaces, vertical tabs, split view, and idle tabs that rest** to free memory (desktop).
- **Private by default.** Mozilla's telemetry, studies and sponsored content are off, tracking protection is on, HTTPS comes first, and uBlock Origin installs itself (desktop).

## Where it runs

| System | What it is | Engine |
|---|---|---|
| Windows 10+, macOS 10.15+, Linux | Thistle | Gecko |
| Windows 7, 8 and 8.1, macOS 10.12 to 10.14, 32-bit Linux | [Thistle Legacy](#thistle-legacy) | An older Gecko |
| FreeBSD | Thistle, built on request | Gecko |
| Android 8+ | Its own app with the same extensions | GeckoView, newest release |
| iPhone and iPad, iOS 17+ | Its own app with the same pages and scripts | WebKit |

Downloads, once built, are on the [releases page](https://github.com/Edx-X11/Thistle/releases). The iOS build is unsigned: Apple needs a developer account before it can go on the App Store or most devices.

## Thistle Legacy

The same browser for computers that newer ones have left behind.

**Thistle Legacy reaches end of life (EOL) in March 2027 and isn't supported after that.** It may still get a security update now and then, but don't count on it. If your computer can run a main build of Thistle, use that instead.

Vertical tabs and split view need a newer engine, so Legacy doesn't have them. Its downloads have `legacy` in the name.

## Build it

```sh
python3 tools/thistle.py fetch         # Firefox's source, about 5 GB
python3 tools/thistle.py apply         # makes it Thistle
cd firefox && python3 mach bootstrap --application-choice browser && cd ..
python3 tools/thistle.py build linux   # or windows, macos, freebsd
```

Add `--legacy` to each `thistle.py` command for Thistle Legacy. Allow 40 GB of disk, 16 GB of memory and a few hours. For the apps and tests, see [Building](wiki/Building.md).

## Keeping it safe

Thistle is built on Firefox, and a browser is only as safe as its last update. A workflow looks for new Firefox security releases every morning and opens a pull request; merging it builds and releases Thistle. On desktop, Thistle tells you when there's a newer version.

## Licence

Thistle is under the [MPL 2.0](LICENSE), like Firefox. The files marked MIT may also be used under MIT. EDX Live Weather, in `weather/`, is under the GPL 3.0. Weather data by [Open-Meteo](https://open-meteo.com/).

Thistle isn't made or endorsed by Mozilla. Firefox is a trademark of the Mozilla Foundation. Made by [Maddie/Matta (E_DX)](https://maddie.etworks.xyz/) for RBIndustries.
