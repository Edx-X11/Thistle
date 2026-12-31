#!/bin/bash
# Seals the Thistle app inside a .dmg, on a Mac:  tools/mac_seal.sh thistle-0.1.5-macos-arm64.dmg
# This isn't a paid Apple signature, so a Mac still asks once. Without the seal it says a downloaded Thistle is
# "damaged", and gives no way to open it.
set -euo pipefail
dmg="$1"; w="$(mktemp -d)"; mkdir "$w/in" "$w/new"
hdiutil attach "$dmg" -nobrowse -readonly -mountpoint "$w/in"
ditto "$w/in" "$w/new"; name="$(diskutil info "$w/in" | sed -n 's/.*Volume Name: *//p')"; hdiutil detach "$w/in" || hdiutil detach -force "$w/in"
rm -rf "$w/new/.Trashes" "$w/new/.fseventsd"; app="$(ls -d "$w"/new/*.app)"
echo "before: $(codesign --verify --deep --strict "$app" 2>&1 || true)"
xattr -cr "$app"; codesign --force --deep --timestamp=none --sign - "$app"
codesign --verify --deep --strict --verbose=2 "$app"; codesign -dv "$app" 2>&1 | grep -E "Identifier|Signature|Sealed"
rm -f "$dmg"; for i in 1 2 3; do hdiutil create -volname "${name:-Thistle}" -srcfolder "$w/new" -fs HFS+ -format UDBZ -ov "$dmg" && break; sleep 5; done
ls -la "$dmg"
