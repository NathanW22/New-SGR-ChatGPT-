"""Apply PR 28's reviewed differences to the immutable 1.16.0 roster."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE, = (ROOT/'assets/workshop/roster-1160').glob('*/output/seed.json')


def build():
    data = json.loads(SOURCE.read_bytes())
    changes = json.loads(Path(__file__).with_suffix('.json').read_bytes())
    for pool, rows in changes.items():
        key = {'npcs':'npc_id', 'locations':'location_id'}[pool]
        known = {r[key]:r for r in data[pool]}
        seen = set()
        for row in rows:
            uid = row[key]
            if uid in seen:
                raise ValueError(f'Duplicate amendment {uid}')
            seen.add(uid)
            if uid in known:
                known[uid].update(row)
            else:
                data[pool].append(row)
    return json.dumps(data, indent=2, ensure_ascii=False).encode() + b'\n'


if __name__ == '__main__':
    if sys.argv[1:] == ['--verify']:
        if build() != (ROOT/'assets/seed.json').read_bytes():
            raise ValueError('Roster drift')
    elif len(sys.argv)==1:
        sys.stdout.buffer.write(build())
    else:
        raise SystemExit('Use --verify or redirect stdout to assets/seed.json')

# SGR ASSET SKILL 1
# roster-1202@991c24ade0bab53229012cad476434ffa977c8867bef7d524ec25a5ed910c2c4
# Output SHA-256 13fc03c33e030c0b2bab4eb76445c9ca70ced88275114ddabd7363210458b5f8
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 -B skills/roster_1161.py to reproduce voice revisions, location notes and additional residents from the archived roster. Compare with --verify.
# Use roster-1160@27beb2c831b19e2a93da626dd31620895cfc22605f2aaff4059509f421d3f039 [data] Keep the prior roster and location lore.
# Provides [data] Reviewed species labels and stable NPC and location IDs.
# See stamp.json for settings, input order and exact source hashes.
