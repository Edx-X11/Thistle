#!/usr/bin/env python3
"""Gets the macOS SDK that Thistle Legacy is built with from Apple, using the address and checksum in Firefox's source."""
import pathlib, re, subprocess, sys
FX = pathlib.Path(__file__).resolve().parent.parent / "firefox-legacy"
to = pathlib.Path.home() / ".mozbuild/MacOSX.sdk"
if not to.exists():
    url, want, inside = re.search(r"- (https://swcdn\.apple\.com/\S+\.pkg)\s+- ([0-9a-f]{64})\s+- (\S+\.sdk)", (FX / "taskcluster/ci/toolchain/macos-sdk.yml").read_text()).groups()
    code = f"import sys; sys.path[:0] = ['taskcluster/scripts/misc', 'python/mozbuild']; from unpack_sdk import unpack_sdk; unpack_sdk({url!r}, {want!r}, {inside!r}, {str(to)!r})"
    code = code.replace("from unpack_sdk import unpack_sdk", "import importlib; unpack_sdk = importlib.import_module('unpack-sdk').unpack_sdk")
    subprocess.run([sys.executable, "mach", "--no-interactive", "python", "--virtualenv", "build", "-c", code], cwd=FX, check=True)
print(to, "has", len(list(to.iterdir())), "folders")
