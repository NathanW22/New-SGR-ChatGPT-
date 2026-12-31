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

# SGR ASSET SKILL 1
# device-exchange-1240@50f152174bd43584b71fb65bd520f5afbaa573da0eba1362b4aa359473c46c93
# Output SHA-256 8299f293a3b540f83fb714974a48a1e11350c1f46fc15960e0f59784564fa5ad
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Follow skills/device-exchange.md. Regenerate the twelve synthetic cases and test both hosts before packaging.
# Original source. No parent asset skills.
# Provides [data] Lock the decision vocabulary and case counts.
# Provides [workflow] Compare and publish a new copy only.
# See stamp.json for settings, input order and exact source hashes.
