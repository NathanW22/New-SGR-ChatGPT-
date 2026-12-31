"""Build from the original four rows and reviewed additions."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = [
  {
    "id": "PE001",
    "site": "freight",
    "warning": 6,
    "duration": 18,
    "trace": 90,
    "sign": "A refrigerated trolley waits between two lines of uniforms. Both supervisors are waving signed orders.",
    "active": "The lift cage stops halfway up. Relief workers and customs officers exchange fire across the loading floor. The coolant alarm sounds.",
    "aftermath": "The uniforms are gone. A clinic porter stacks spoiled packs beside the idle lift.",
    "option": "Connect the trolley to the emergency coolant line",
    "minutes": 4,
    "item": "Repair kit",
    "result": "The temperature steadies. A porter wheels the cold packs under cover. The argument over the lift continues."
  },
  {
    "id": "PE002",
    "site": "market",
    "warning": 5,
    "duration": 22,
    "trace": 45,
    "sign": "Vendors slide their stalls apart to clear a lane. Someone is tuning a string instrument.",
    "active": "Apprentices race their homemade droids between the stalls. One machine drags a loose steering cable.",
    "aftermath": "Someone has hung the crooked steering cable from the losing team's empty stall.",
    "option": "Help the apprentice reseat the steering cable",
    "minutes": 3,
    "item": None,
    "result": "The droid clears the final turn. Its builder catches it at the line, laughing."
  },
  {
    "id": "PE003",
    "site": "transit",
    "warning": 4,
    "duration": 12,
    "trace": 60,
    "sign": "A tram shudders against its stops. The platform attendant reaches for the breakers.",
    "active": "Smoke curls out of the forward carriage. Passengers press against a jammed side door.",
    "aftermath": "An empty carriage sits behind fresh barriers. Medics tend passengers beside a broken window.",
    "option": "Open the marked emergency exit from the platform",
    "minutes": 2,
    "item": None,
    "result": "The side door folds clear. Passengers move onto the platform as the crew cuts power."
  },
  {
    "id": "PE004",
    "site": "alley",
    "warning": 3,
    "duration": 9,
    "trace": 35,
    "sign": "A courier turns into the lane. A lookout on the roof folds a bright cloth out of sight.",
    "active": "Two masked figures rush the courier. A metal dispatch tube spins across the paving.",
    "aftermath": "A snapped strap lies in the gutter. The shutters are still closed.",
    "option": "Trigger the public alarm beside the shutter",
    "minutes": 1,
    "item": None,
    "result": "The alarm brings shopkeepers to their doors. The courier ducks inside as the masked figures scatter."
  }
]


def compile_events():
    additions=json.loads((ROOT/'test/fixtures/public_event.templates.v1.json').read_bytes())
    rows=BASE+additions['rows']
    if (additions['schema']!='public_event.templates.v1' or
            [r['id'] for r in rows]!=[f'PE{i:03d}' for i in range(1,33)]):
        raise ValueError('Review the incident bank before rebuilding')
    return json.dumps(dict(schema='public_event.v1',rows=rows),indent=2)+'\n'


if __name__=='__main__':
    output=ROOT/'assets/public_events.json'
    data=compile_events().encode()
    if sys.argv[1:]==['--verify']:
        if output.read_bytes()!=data:
            raise SystemExit('Public event bank drift')
    elif not sys.argv[1:]:
        output.write_bytes(data)
    else:
        raise SystemExit('Use --verify or no arguments')

# SGR ASSET SKILL 1
# public-rotation-1230@df35eb9cddbe291fe5d9be9f9dbda808dc7ecd20c2c94554ba3d3e2c80e0558d
# Output SHA-256 57fb82fc7883928bc3e1423fd505b33510565825d89694a11c19c0f3f891e2a1
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 -B skills/public_events_121.py and repeat with --verify. Test every site and accepted response.
# Original source. No parent asset skills.
# Provides [data] Preserve original rows and append reviewed public incidents in ID order.
# See stamp.json for settings, input order and exact source hashes.
