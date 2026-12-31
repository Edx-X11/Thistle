# The Patch

Pick a name and a room. Rooms exist while somebody is in them, and nothing is kept.

`/join #room [password]`, `/part`, `/nick`, `/me`, `/who`, `/ignore`, `/unignore`, `/clear`, `/help`

## How it works

Browsers find each other through public WebTorrent trackers, which pass on the WebRTC handshake. After that, messages go straight between browsers, and people pass them on to each other, so a room works when two members can't connect directly. 

From 0.1.6, if two people's networks won't let them connect, their messages go through public [Nostr](https://nostr.com/) relays instead. The line above the chat says "through a relay" when that happens. The relays pass messages on without storing them, and see scrambled text, a new random key each time, and your IP address. Rooms where everyone is connected directly only use them to say who's here.

## If nobody turns up

- Check you're in the same room, and that a private room has the same password on both.
- Both devices need the right date and time. More than ten minutes out and messages are ignored.
- On a Mac, allow Thistle under **System Settings, Privacy & Security, Local Network** to connect directly at home. It works without, through a relay.
- On a phone, keep the chat open. Phones pause pages in the background.

## What is and isn't private

- **People in a room can learn your IP address.** So can the trackers. A VPN hides it.
- Connections are encrypted. In an open room anyone who knows its name can join and read, relays included.
- A room with a password is encrypted with a key made from it (PBKDF2, AES-256-GCM). Use a long password: a tracker or relay could try guessing short ones.
- Nobody moderates open rooms. **Ignore** hides someone from you.

## Accounts

An account is a signing key kept on your device, so people see the same fingerprint every time. The password encrypts it. The authenticator code (Google Authenticator, Microsoft Authenticator, Aegis and others) is checked on your device as well.

Nobody runs a central list, so there are limits:

- Two people can pick the same name. The Patch warns you when a name you've met turns up with a different fingerprint.
- The code stops someone at your keyboard who knows your password. It can't stop someone who has copied your files **and** knows your password.
- To use the account elsewhere, save a backup and open it there. Lose the password and the account is gone.

## Rooms

Any name works. Some to try: `#thistle`, `#coding`, `#rbiscript`, `#linux`, `#vrchat`, `#games`, `#music`, `#watch` and `#weather`. `/rooms` lists them.

## Code

Press **Code**, or type `/code java`. It keeps its lines and gets coloured. RBIScript has a **Run** button, which runs it on your computer with no access to pages, files or the network, and stops it after five seconds.

## Watch together

Open a page with a video, then press **Watch** in the chat beside it. Others press **Join in**, and their video follows yours when you play, pause or skip. Only the address and the time are shared, so everyone needs to be able to open that page themselves. Desktop only.

## The weather bot

It runs inside your own Thistle, with no server, and only you see what it says. It posts in `#weather` every half hour.

| Type | What happens |
|---|---|
| `/weather` | The weather for your list now |
| `/weather Oban` | One place |
| `/weather add Oban`, `/weather remove Tokyo` | Change the list. It starts with Glasgow, Dresden, London, New York and Tokyo |
| `/weather on`, `/weather off` | Have it post in this room too, or stop |
| `/weather every 60` | How often, in minutes |
