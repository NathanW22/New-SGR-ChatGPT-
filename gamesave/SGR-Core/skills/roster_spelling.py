"""Reproduce the ATLAS spelling correction from the archived 1.9.1 roster."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE, = (ROOT / 'assets/workshop/roster-191').glob('*/output/seed.json')


def corrected(data):
    original = b'''"species": "Twi'lek"'''
    if data.count(original) != 1:
        raise ValueError('Expected exactly one reviewed species variant')
    return data.replace(original, '"species": "Twi’lek"'.encode())


if __name__ == '__main__':
    expected = corrected(SOURCE.read_bytes())
    if sys.argv[1:] == ['--verify']:
        if expected != next((ROOT/'assets/workshop/roster-1120').glob('*/output/seed.json')).read_bytes():
            raise ValueError('Review roster changes before updating the recipe')
        print('Verified the single species correction and all unchanged roster bytes')
    elif len(sys.argv)==1:
        sys.stdout.buffer.write(expected)
    else:
        raise SystemExit('Run without arguments to emit JSON or use --verify')
