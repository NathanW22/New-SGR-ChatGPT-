"""Build a portable, checksummed SGR update from the curated source tree."""
import argparse
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from update_game import VERSION, MANIFEST, digest, release, require

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = {"analysis_options.yaml","AGENTS.md","README.md","UPDATE-GAME.md","pubspec.yaml","pubspec.lock",
              ".metadata",".gitignore","SGR-Gate-Dispatch.html"}
DIRS = {"android","windows","tools","test","lib","assets","examples","docs",".github"}


def bump(previous, kind):
    major, minor, patch = map(int, previous.split("."))
    return {"small":f"{major}.{minor}.{patch+1}", "feature":f"{major}.{minor+1}.0",
            "major":f"{major+1}.0.0"}[kind]


def build(out):
    from asset_skills import audit,sha
    index=audit(ROOT/'assets/workshop')
    tracked={info['output']['sha256'] for info in index.values()}
    for name in ['docs/SGR-Story-Forge.html','SGR-Gate-Dispatch.html','docs/SGR-Portrait-Studio.html',
                 'assets/concept/portrait-direction.png','assets/concept/night-freight.png','assets/concept/contact-network.png','tools/preview/contacts.html','docs/SGR-NPC-Compiler.html', *[f'assets/contacts/{i}.png' for i in range(24)]]:
        require(sha((ROOT/name).read_bytes()) in tracked,'Record the new asset revision before release: '+name)
    content = {}
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if rel.parts[0] not in DIRS and rel.as_posix() not in ROOT_FILES:
            continue
        if set(rel.parts)&{"__pycache__","build",".gradle","ephemeral",".dart_tool",".idea","saves"}:
            continue
        if p.is_file() and p.name not in ("local.properties","key.properties") and p.suffix not in (".pyc",".zip"):
            require(not p.is_symlink(),"Linked file in package")
            content[rel.as_posix()] = p.read_bytes()
    require(ROOT_FILES <= content.keys(),"Incomplete foundation")
    require(re.search(r"sgrVersion\s*=\s*'"+re.escape(VERSION)+"'",content["lib/core/release.dart"].decode()),
            "Runtime version mismatch")
    require(("; "+VERSION+"</b>").encode() in content["SGR-Gate-Dispatch.html"],"Rebuild browser preview")
    meta={"game":"star_gate_runner","version":VERSION,"protocol":1,"sqlite":3,
          "command":"update game","instructions":"UPDATE-GAME.md",
          "files":{n:digest(b) for n,b in content.items()}}
    with ZipFile(out,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in content.items():
            z.writestr(n,b)
        z.writestr(MANIFEST,json.dumps(meta,indent=2))
    release(out)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--next",choices=["small","feature","major"])
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if args.next:
        print(bump(VERSION,args.next))
    else:
        out=args.output or Path(f"SGR-{VERSION}.zip")
        build(out)
        print(out)


# SGR ASSET SKILL 1
# gate-dispatch-version@11d95be7a57dffec61e7f48568486dee5c39c4da70c3f109423639375e8cdd3f
# Output SHA-256 6aeb7b8af694c7bd0227b7c11439462560e55aa5a767290a01b23a18a8070ac7
# Tool Python text replacement
# Source status source
# How Update visible release label only; no runtime rebuild.
# Original source. No parent asset skills.
# Provides [workflow] Version label maintenance
# See stamp.json for settings, input order and exact source hashes.
