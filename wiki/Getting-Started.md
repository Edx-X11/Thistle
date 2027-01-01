# Getting started

## 1. Download

Get the newest version from the [website](https://edx-x11.github.io/Thistle/#get). It picks the right one for your computer or phone where it can.

| You have | Get |
|---|---|
| Windows 10 or 11, 64-bit | `windows-x64-setup.exe` |
| Mac with an M-series chip | `macos-arm64.dmg` |
| Intel Mac, macOS 10.15 or later | `macos-x64.dmg` |
| Linux, 64-bit | `linux-x86_64.tar.xz` |
| Android 8 or later | `android-arm64-v8a.apk` |
| Windows 7 to 8.1, macOS 10.12 to 10.14, or 32-bit Linux | [Thistle Legacy](Thistle-Legacy) |

If yours isn't listed on a release, it didn't pass its tests that time. Look at the release before it.

## 2. Open it the first time

Thistle isn't signed with paid certificates, so your system may stop it once.

**Windows.** If you see "Windows protected your PC", press **More info**, then **Run anyway**.

**Mac.** Drag Thistle into Applications and open it. If it's stopped, go to **System Settings**, **Privacy & Security**, scroll down and press **Open Anyway**.

If it says Thistle is **damaged**, your file is from before 31 December 2026. Download it again, or paste this in Terminal once Thistle is in Applications:

```sh
xattr -dr com.apple.quarantine /Applications/Thistle.app
```

**Linux.** Unpack it and run it:

```sh
tar xf thistle-*-linux-x86_64.tar.xz
./thistle/thistle
```

**Android.** Allow your browser or files app to install apps when it asks.

**Want to check the download?** Every release has a `SHA256SUMS` file. Compare it with `sha256sum` on Linux, `shasum -a 256` on a Mac, or `Get-FileHash` in PowerShell.

## 3. The welcome guide

On a computer, Thistle opens a short guide the first time. You can pick a look, bring over bookmarks and passwords, and choose how strict protection is. Skip anything you like: it's all under the Thistle button later.

![The welcome guide, choosing a look](https://raw.githubusercontent.com/Edx-X11/Thistle/main/docs/welcome.png)

## 4. The Thistle button

Nearly everything is there, on the toolbar.

| Press | For |
|---|---|
| Moods | [Your own looks, pictures and sounds](Moods) |
| Time machine | [Old copies of a page, and saving new ones](Time-Machine) |
| Patch chat | [Rooms between browsers](The-Patch) |
| Feeds | [New posts from sites you follow](Feeds) |
| Page scripts | [Changing how sites look and work](Page-Scripts) |
| Chrome extensions | [Converting one](Extensions) |
| Vault | [Passwords](The-Vault) |
| Workspaces, Protection, Memory | [Keeping tabs in order](Workspaces) |

## Look up an address

Select an address on any page, right-click it, and choose **Find on Thistle Maps**. A link to Google Maps, Apple Maps or OpenStreetMap has **Open on Thistle Maps**.

## Keep a page, from 0.1.8

Press the Thistle button on any website and look under **Keep this page**. You can copy or save it as Markdown, which note apps such as Obsidian read, or save its tables for a spreadsheet. **Save as a picture** draws the whole page from top to bottom, even the part you can't see.

In Markdown, menus, hidden parts and anything typed into a form are left out. Select some text first to keep only that. It all happens on your computer.

## Bookmarks and finding words on a phone, from 0.1.8

On Android, press the three dots beside the address bar:

- **Add bookmark** keeps the page, and **Bookmarks** lists them. To bring yours from another browser, save its bookmarks as a file there, then open **Bookmarks**, press the three dots and choose **Bring in from a file**.
- **Find in page** looks for words and counts them.
- **Desktop version** asks a website for the version computers get.
- **Save as PDF** puts the page in Downloads.

Press and hold a link to open it behind the page you're on, copy it or share it.

The same things are in the menu on iPhone. PDFs go to the **Thistle** folder in the Files app, and you swipe a bookmark to the left to remove it.

## On Android, from 0.1.6

The number beside the address bar opens your tabs, each with a picture of its page. Press one to go to it, or its cross to close it. The three dots hold the Patch, Feeds, Weather, Vault, Page scripts and **Settings**:

| Setting | What it does |
|---|---|
| Theme | Light, dark, or the same as your phone |
| Address bar | At the bottom, or at the top |
| Text size on websites | 80% to 200% |
| Search with, New tabs open | Your search engine, and any page you like for new tabs |
| Keep my tabs | Brings your tabs back after Thistle has been closed |
| Tracking protection, Secure connections only | How much is blocked. If a site breaks, try Standard |
| Clear browsing data | Signs you out of websites. Your Vault, feeds and scripts stay |
| Make Thistle the main browser | Links in other apps open here |

## Updating

Thistle checks for a new version once a day and shows a mark on its button. Download it and install over the top. Your things stay where they are.
