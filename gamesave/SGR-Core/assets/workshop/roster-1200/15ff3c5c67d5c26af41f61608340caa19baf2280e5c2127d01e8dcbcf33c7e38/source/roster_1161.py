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
