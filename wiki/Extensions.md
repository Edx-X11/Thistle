# Extensions

## Firefox extensions

They work as they do in Firefox. Get them from [Mozilla's add-on site](https://addons.mozilla.org/firefox/).

## Flash

[Ruffle](https://ruffle.rs/) installs itself on computers and plays old Flash games and animations without Flash Player. Older ones work best; some made with ActionScript 3, Flash's later language, may not. Turn it off in Add-ons and themes if you don't want it.

## RBIScript

Thistle's own page scripts. See [Page scripts](Page-Scripts).

## Chrome extensions

On a computer, press the Thistle button, then **Chrome extensions**. Paste the extension's address from the Chrome Web Store, or choose a `.crx` or `.zip` file. Thistle:

1. checks the file is signed by the key its ID is made from
2. rewrites it for this engine, and lists anything that looks Chrome-only
3. asks before installing it, with the permissions it wants

If the same extension is on Mozilla's add-on site, use that version.

**What may not work:** hidden "offscreen" pages, Chrome's debugger, recording tabs or the screen, Chrome Google sign-in, and links to programs that only expect Chrome. Chrome themes and Chrome apps can't be converted.

**Updates:** Thistle looks once a day. An update that wants more permissions isn't installed until you convert it again and agree.

**Safety:** other unsigned add-ons stay blocked. The exception only covers files converted here that you said yes to, matched by their SHA-256. Mozilla hasn't checked them, so only add ones you trust.
