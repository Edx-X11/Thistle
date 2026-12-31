#!/usr/bin/env python3
"""Runs tools/make_key.sh the way a person would, pressing Enter at each question, and opens the key it makes. Uses a throwaway folder and a stand-in clipboard."""
import base64, os, pathlib, pty, subprocess, sys, tempfile
t = pathlib.Path(tempfile.mkdtemp()); b = t / "bin"; b.mkdir()
for n, s in (("pbcopy", f'cat > "{t}/clip.$(ls {t} | grep -c clip)"'), ("open", "echo opened")): (b / n).write_text(f"#!/bin/bash\n{s}\n"); (b / n).chmod(0o755)
pid, fd = pty.fork()
if not pid: os.environ["PATH"] = f"{b}:/usr/bin:/bin"; os.execv("/bin/bash", ["bash", str(pathlib.Path(__file__).parent.parent / "tools/make_key.sh"), str(t / "my key")])
buf, n = b"", 0
while True:
    try: d = os.read(fd, 4096)
    except OSError: break
    if not d: break
    buf += d
    while buf.count(b"press Enter here. ") > n: n += 1; os.write(fd, b"\n")
code = os.waitpid(pid, 0)[1]; clip = [(t / f"clip.{i}").read_text() for i in range(7)]
assert code == 0 and n == 6, (code, n, buf.decode()); assert clip[0::2][:3] == ["ANDROID_KEYSTORE_BASE64", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS"] and clip[6] == "", clip[0::2]
(t / "k").write_bytes(base64.b64decode(clip[1])); r = subprocess.run(["keytool", "-list", "-keystore", str(t / "k"), "-storepass:env", "P", "-alias", clip[5]], env={**os.environ, "P": clip[3]}, capture_output=True, text=True)
assert r.returncode == 0 and "PrivateKeyEntry" in r.stdout, r.stdout + r.stderr; assert (t / "my key").stat().st_mode & 0o77 == 0, "others can read the folder"
print("ok   it makes a key, hands over all three values, and Android's tools can open it")
