# Releasing

Change the number in `VERSION` on `main`. The Release workflow builds everything and publishes what succeeded. To try the builds without releasing, open **Actions**, **Release**, **Run workflow**.

If GitHub had no Mac free, the Mac builds may miss the release. Once they're built, run **Add to a release** with that Release run's number: it tests them and adds the ones that pass.

## Security updates

**Firefox security update** runs every morning. For it to open pull requests, turn on **Settings, Actions, General, Allow GitHub Actions to create and approve pull requests**. Merge them promptly: they fix security holes. Legacy's line, 115, ends in March 2027: take the `legacy-` systems out of `release.yml` then, or keep them for the odd update. When Mozilla ends the 153 line, moving to the next one means changing `thistle.json` and fixing anything `apply` complains about.

## Moods people share

They arrive as pull requests that add a file to `moods/`. CI runs each one and fails if it has a mistake. Read it, then merge: it joins the gallery by itself.

## Android signing key

Without one, each APK is signed with a throwaway key and can't update the last. On a Mac or Linux, [download the project](https://github.com/Edx-X11/Thistle/archive/refs/heads/main.zip), open a terminal in its folder and run:

```sh
bash tools/make_key.sh
```

It makes the key in **Documents/Thistle key**, then copies each name and value for you to paste into GitHub: `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD` and `ANDROID_KEY_ALIAS`. Back up that folder. If it's lost, nobody can update the app on their phone again.

To check them, run [Check the Android key](https://github.com/Edx-X11/Thistle/actions/workflows/key.yml).

## Windows and macOS

The builds aren't signed with paid certificates, so both systems warn before opening them the first time.
