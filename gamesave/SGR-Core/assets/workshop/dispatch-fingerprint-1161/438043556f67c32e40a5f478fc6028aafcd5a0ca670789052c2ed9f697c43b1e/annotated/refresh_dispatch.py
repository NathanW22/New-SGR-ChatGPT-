"""Record the completed Dispatch build and the source files it used."""
import json
from pathlib import Path
from drift_check import DISPATCH, FINGERPRINT, _sha, dispatch_closure, closure_fingerprint

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    paths=dispatch_closure(ROOT)
    data=dict(note="After rebuilding Dispatch with tools/preview/build.py, run python3 tools/refresh_dispatch.py and register the release.",
              dispatch=DISPATCH,dispatch_sha256=_sha((ROOT/DISPATCH).read_bytes()),
              sources=paths,closure_fingerprint=closure_fingerprint(ROOT,paths))
    (ROOT/FINGERPRINT).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')

# SGR ASSET SKILL 1
# dispatch-fingerprint-1161@438043556f67c32e40a5f478fc6028aafcd5a0ca670789052c2ed9f697c43b1e
# Output SHA-256 b48091fabb9e793e3e8ceee446b346dd878f8b08d96c61bbbe0d42e45cfbce38
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/refresh_dispatch.py immediately after the offline build. Verify with tools/drift_check.py.
# Original source. No parent asset skills.
# Provides [data] Dispatch output and transitive source fingerprints.
# See stamp.json for settings, input order and exact source hashes.
