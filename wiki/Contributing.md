# Contributing

You don't need to be a programmer.

- **Share a mood.** Make one, press **Share**, and send it from GitHub. [How moods work](Moods)
- **Report a problem.** Say what you did, what happened, your system and your version. [Open an issue](https://github.com/Edx-X11/Thistle/issues)
- **Suggest a room, a script or a feature** in the same place.
- **Tell someone.** It helps more than you'd think.

## Code

1. Fork the repository and make your change. [Building](Building) says where things are.
2. Run the tests. Most changes only need `node tests/browser.mjs`, which takes about a minute.
3. Open a pull request saying what it's for. CI runs everything again.

Changes to the extension don't need Firefox compiled. `tests/refresh.py` puts them into a Thistle you've already downloaded.

Thistle's code is under the MPL 2.0, and some files are MIT. EDX Live Weather is under the GPL 3.0.
