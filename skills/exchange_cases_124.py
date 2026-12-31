"""Generate the D-020 contract fixtures for both hosts. No campaign input."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'test/fixtures/device_exchange.v1.json'


def fixture():
    rows = []
    for direction in ('to_device', 'from_device'):
        for scenario, result in [('fresh','accept'), ('repeat','unchanged'), ('stale','hold'),
                                 ('diverged','hold'), ('partial','reject'), ('pending_edit','reject')]:
            rows.append(dict(id=f'DX{len(rows)+1:03d}', direction=direction, scenario=scenario, result=result))
    return dict(schema='device.exchange.v1', source='tools/campaign_handoff.py', revision='57d63e5', rows=rows)


if __name__ == '__main__':
    data = json.dumps(fixture(), indent=2) + '\n'
    if sys.argv[1:] == ['--verify']:
        if OUTPUT.read_text(encoding='utf-8') != data:
            raise SystemExit('Review device exchange cases before refreshing')
    elif len(sys.argv) == 1:
        OUTPUT.write_text(data, encoding='utf-8')
    else:
        raise SystemExit('Use --verify or no arguments')
