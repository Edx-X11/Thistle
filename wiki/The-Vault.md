# The Vault

- Everything is one file, encrypted with **AES-256-GCM**. The key comes from your master password with **PBKDF2-HMAC-SHA256**, 600,000 rounds, through the browser's own SubtleCrypto.
- The key stays in memory, can't be exported, and goes when the Vault locks: when you press Lock, after 15 minutes without use, or when Thistle closes.
- The master password can't be reset.

## Moving in

Export your passwords as CSV from your old browser or password manager, press **Import a CSV**, then delete that file. Chrome, Edge, Brave, Opera, Vivaldi, Firefox, Safari, Bitwarden, 1Password, LastPass and KeePassXC files work. Bookmarks and history come over from the main menu: Bookmarks, then Import from another browser.

## Filling in

On desktop, press the Thistle button on a sign-in page. Logins are only offered on the site they were saved for, over HTTPS. **Save this page's login** keeps what you've typed. 

On a phone, from 0.1.8, press **Fill password** in the menu on a sign-in page, unlock the Vault and pick a login. You go straight back to the page with it filled in. The same screen can save what you've typed. On iPhone the Vault locks again as soon as that screen closes.

## Passkeys

Passkeys are handled by your system or a security key. The Vault doesn't store them.

It hasn't had an outside security review. Keep a backup, and keep your most important logins somewhere else too until it has.
