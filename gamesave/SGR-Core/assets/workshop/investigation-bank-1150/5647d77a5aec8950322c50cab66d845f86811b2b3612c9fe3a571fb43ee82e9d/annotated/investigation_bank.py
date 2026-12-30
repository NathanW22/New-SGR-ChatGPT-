"""Compile original investigation hooks and the reviewed Accord stage owners."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
# title, hook, contested entry, witness, record, independent trace, subject, location
ROWS = {
    'freight': ('The second seal',
        'Two different crews have signed for the same consignment. Inside the crate, loose bolts rattle against a false floor.',
        'the second release', 'freight porter', 'dispatch ribbon', 'loader counter', 'release agent', 'any'),
    'relief': ('The empty ward',
        'A clinic keeps billing for a ward that went dark last month. Tonight a delivery of fresh blankets turns up at its locked doors.',
        'the final admission', 'night orderly', 'ward register', 'bed pressure sensor', 'billing agent', 'any'),
    'payroll': ('A dead shift draws pay',
        'Half a shift of missing workers collected pay today. The coins are still warm in a sealed counting tray.',
        'the wage withdrawal', 'pay clerk', 'payroll strip', 'cash drawer journal', 'shift paymaster', 'any'),
    'relay': ('Seven seconds of silence',
        'An emergency call ends in seven seconds of dead air. The response crew insists the caller withdrew the request.',
        'the cancellation', 'relay operator', 'signal spool', 'repeater buffer', 'relay supervisor', 'any'),
    'debt': ('A price on the wrong door',
        'A collector has posted a debt notice on a shelter. The embossed signature belongs to a trustee who never learned to write.',
        'the transfer of debt', 'shelter steward', 'debt instrument', 'stamp press counter', 'collections officer', 'any'),
    'warrant': ('The borrowed badge',
        'An unmarked escort presents a custody order. The seal looks right, but the paper smells of fresh solvent.',
        'the custody authorization', 'intake clerk', 'custody slate', 'seal reader', 'escort captain', 'any'),
    'lease': ('The hour before bidding',
        'At Coronet the reserve berth has an owner before the auction bell. A tug waits outside the fuel boom with its last engine running.',
        'the reserve lease', 'Coronet bid clerk', 'sealed tender', 'auction clock', 'lease officer', 'Corellia'),
    'pylon': ('A lap before dawn',
        'The Nine Pylons race marshal has paid out two winners. Both pilots produce the same image of the finish line.',
        'the winning lap', 'track marshal', 'finish strip', 'pylon timing drum', 'payout steward', 'Corellia'),
    'intake': ('A cell with two shadows',
        'On Kaelor one bunk receives two meals. The second tray comes back empty even on days the cell is sealed.',
        'the second intake', 'galley orderly', 'intake register', 'meal hatch counter', 'transport officer', 'Kaelor'),
}


def build():
    data = json.loads((ROOT/'test/fixtures/aegis_accord.json').read_bytes())
    fields = 'title hook entry witness record trace subject zone'.split()
    jobs = {k:dict(zip(fields, row, strict=True)) for k,row in ROWS.items()}
    owners = {v['stage']:v['owner'] for v in data['warrant_lifecycle']}
    return (json.dumps(dict(recipe='investigation-bank-1130', cases=jobs, officers=owners),
                       indent=2, ensure_ascii=False, sort_keys=True)+'\n').encode()


if __name__ == '__main__':
    if sys.argv[1:]==['--verify']:
        if (ROOT/'assets/intel_cases.json').read_bytes()!=build():
            raise ValueError('Investigation bank drift')
    elif len(sys.argv)==1:
        sys.stdout.buffer.write(build())
    else:
        raise SystemExit('Use --verify or redirect stdout to assets/intel_cases.json')

# SGR ASSET SKILL 1
# investigation-bank-1150@5647d77a5aec8950322c50cab66d845f86811b2b3612c9fe3a571fb43ee82e9d
# Output SHA-256 4f0134ecacbfe26417f44f1e0a42cb4847c62fccf8a724243bef2eed6cae9e3d
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 -B skills/investigation_bank.py to rebuild the scenario bank and approved stage owners. Compare using --verify.
# Original source. No parent asset skills.
# Provides [data] Location locks, records, sources, reference clocks and Accord signatories.
# See stamp.json for settings, input order and exact source hashes.
