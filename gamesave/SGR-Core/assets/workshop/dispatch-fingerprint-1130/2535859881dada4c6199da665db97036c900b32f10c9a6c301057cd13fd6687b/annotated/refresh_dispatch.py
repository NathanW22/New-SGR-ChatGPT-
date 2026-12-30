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
# dispatch-fingerprint-1130@2535859881dada4c6199da665db97036c900b32f10c9a6c301057cd13fd6687b
# Output SHA-256 6170ce7b4fe16fee5bcd64caf89d01767112c572584a5816df71e360bc5faa80
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/refresh_dispatch.py immediately after the offline build. Verify with tools/drift_check.py.
# Original source. No parent asset skills.
# Provides [data] Dispatch output and transitive source fingerprints.
# See stamp.json for settings, input order and exact source hashes.
