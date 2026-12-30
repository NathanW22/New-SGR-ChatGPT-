"""Produce a self-contained Dart host and its redistribution notices on Linux x64."""
from pathlib import Path
import json
import platform
import shutil
import subprocess
from urllib.parse import urlparse, unquote

ROOT = Path(__file__).resolve().parents[1]
if platform.system()!='Linux' or platform.machine()!='x86_64':
    raise SystemExit('Build on x86-64 Linux')
sdk = Path(shutil.which('dart')).resolve().parents[1]
notices = ['Dart SDK '+(sdk/'version').read_text(),(sdk/'LICENSE').read_text()]
for pkg in json.loads((ROOT/'.dart_tool/package_config.json').read_text())['packages']:
    if pkg['name'] in ('path','crypto','typed_data','collection'):
        path = Path(unquote(urlparse(pkg['rootUri']).path))
        notices.extend([path.name,(path/'LICENSE').read_text()])
(ROOT/'tools/HOST-LICENSES.txt').write_text('\n\n'.join(notices))
subprocess.run(['dart','compile','exe','tools/host.dart','-o','tools/sgr-host-linux-x64'],cwd=ROOT,check=True)

# SGR ASSET SKILL 1
# portable-host-1120@c806037130711f85ea138acb7ae8bad7624fddf403a5f8325d2493677a23ff16
# Output SHA-256 314ba760eb87974e1affd96f045c4bb7ec45be7dd439c872d2e2bd0e2eaade2d
# Tool Dart 3.14.4 and Python 3
# Source status source
# How On Linux x64 run flutter pub get with the locked packages and python3 tools/build_host.py using Dart 3.14.4. Retain original binary for byte identity.
# Original source. No parent asset skills.
# Provides [workflow] Dispatch native generators and replay checks without the SDK.
# See stamp.json for settings, input order and exact source hashes.
