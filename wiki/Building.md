# Building

| Part | How |
|---|---|
| Desktop | See the README |
| Android | `gradle -p android assembleDebug`, with Java 17 and the Android SDK |
| iOS | On a Mac: `brew install xcodegen`, `python3 tools/ios_pages.py`, `cd ios && THISTLE_VERSION=0.1.0 xcodegen`, then open `Thistle.xcodeproj` |

## Tests

```sh
npm install --no-save playwright ws && npx playwright install chromium
node tests/conformance.mjs     # RBIScript gives the same output as rbis
node tests/browser.mjs         # scripts, Patch, Vault, feeds, weather, workspaces
python3 tools/ios_pages.py && node tests/ios_pages.mjs
```

## Where things are

`extension/` is the built-in extension, `weather/` is EDX Live Weather (refresh it with `tools/update_weather.py`), `desktop/` is what's added to Firefox, and `tools/thistle.py` puts it there. The name, version line and addresses are in `thistle.json`.
