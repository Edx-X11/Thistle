# Questions and fixes

## Before you switch

Thistle is new and mostly the work of one person. Some honest limits:

- It hasn't had an outside security review.
- It doesn't have Google's scam-site warnings. See [Privacy](Privacy).
- Updates aren't automatic. Thistle tells you, and you download them.
- It's tested automatically on Linux and Windows, and on Macs when GitHub has one free. The phone apps are only built, not tested on phones.

It's a good second browser while it finds its feet.

## Common questions

**Is it really its own browser?** It's built from Firefox's source, with Thistle's own features, looks and defaults added. That's why sites and Firefox extensions work.

**Do I need to know RBIScript?** No. Everything works without it, and moods have a form.

**Can I sync between devices?** You can sign in to a Mozilla account in Settings, like in Firefox, on a computer. That covers bookmarks and open tabs. Moods, scripts and the Vault don't sync, but each can be exported.

**Does Netflix work?** Services with copy protection may refuse to play, because they only trust browsers approved by Google. Use another browser for those.

**Which chat rooms have people in them?** Rooms only exist while someone's there. Agree on a time with friends, or try `#thistle`.

## Something's wrong

| Problem | Try |
|---|---|
| A site looks broken | Set Protection to **Light** under the Thistle button. If that fixes it, a tracker blocker was the cause |
| Nobody appears in a chat room | Both of you need the same room name and password. Strict protection, some VPNs and some work or school networks stop direct connections |
| "The Archive is busy" | The Internet Archive limits how much one person can save. Thistle tries again in an hour. [Your own free keys](Time-Machine) help |
| A converted Chrome extension does nothing | Look at what the converter said might not work. Mozilla's add-on site may have a proper version |
| A Flash game won't start | Ruffle plays most older games, not all. Check [its compatibility page](https://ruffle.rs/compatibility) |
| No sound from a mood | Check **Mute sounds** on the Moods page |
| Videos don't play on Linux | Install your system's FFmpeg package |
| You forgot the Vault password | It can't be reset. Use a backup if you have one |

Still stuck? [Report it](https://github.com/Edx-X11/Thistle/issues), with your system and the version from **About Thistle**.
