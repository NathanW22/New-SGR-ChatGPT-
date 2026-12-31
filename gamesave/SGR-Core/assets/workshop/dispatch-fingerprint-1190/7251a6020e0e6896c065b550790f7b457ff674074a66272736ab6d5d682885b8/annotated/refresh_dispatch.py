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
# dispatch-fingerprint-1190@7251a6020e0e6896c065b550790f7b457ff674074a66272736ab6d5d682885b8
# Output SHA-256 06aaf412fa9951c246294aee2807316608e49f87b5985fd72d7ef5c571b7b179
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/refresh_dispatch.py immediately after the offline build. Verify with tools/drift_check.py.
# Original source. No parent asset skills.
# Provides [data] Dispatch output and transitive source fingerprints.
# See stamp.json for settings, input order and exact source hashes.
