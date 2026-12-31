# Privacy

Thistle has no accounts of ours, no analytics and no server of its own. This is what it connects to besides the sites you open.

## By itself

| Connects to | Why | Turn it off |
|---|---|---|
| GitHub, once a day | To see if there's a newer Thistle. Nothing about you is sent | It can't be turned off yet |
| Mozilla's add-on site | Installs uBlock Origin and Ruffle the first time, and updates your extensions | Remove them in **Add-ons and themes**, or turn off updates there |
| uBlock Origin's list hosts | Its filter lists | In its settings |
| Mozilla's settings service | The engine's security lists: blocked add-ons, bad certificates and known trackers | Best left on |
| Mozilla's connection check and push service | To notice Wi-Fi that wants a sign-in, and to deliver notifications from sites you allowed | In `about:config`: `network.captive-portal-service.enabled` and `dom.push.connection.enabled` |

Mozilla's telemetry, studies, sponsored tiles and suggested stories are off.

Websites are told you use "Firefox/153.0 Thistle/…", because many only work with browser names they know. Thistle doesn't count its users or report anything about you.

## Only when you use it

| When you use | It connects to |
|---|---|
| Weather, the weather bot, or a mood that asks for the weather | Open-Meteo, with the place |
| The Patch | Public WebTorrent trackers and STUN servers, to find people. Then the people in the room, who can see your IP address. From 0.1.6, public Nostr relays too: they say who is here and carry scrambled messages when a direct connection fails |
| Time machine | The Internet Archive. Pages you list for saving are public: see [Time machine](Time-Machine) |
| Feeds | The sites you follow |
| Chrome extensions | Google, to fetch the extension and look for updates |
| The mood gallery | Thistle's website, on GitHub |
| Your location, when a site asks and you allow it | Your device. If that doesn't work, beaconDB |

## On your device

Passwords, scripts, moods, pictures, feeds, chat accounts and settings stay in your Thistle profile. The [Vault](The-Vault) is encrypted. The rest isn't, so anyone who can open your computer account can read it.

## What Thistle doesn't have

Firefox and Chrome warn about known scam and malware sites using Google's Safe Browsing. That needs a key from Google, which Thistle doesn't have, so **you don't get those warnings**. Be careful with links, as uBlock Origin only catches some.
