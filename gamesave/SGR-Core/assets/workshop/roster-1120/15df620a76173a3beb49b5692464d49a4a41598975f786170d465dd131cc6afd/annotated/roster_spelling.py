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
        if expected != (ROOT/'assets/seed.json').read_bytes():
            raise ValueError('Review roster changes before updating the recipe')
        print('Verified the single species correction and all unchanged roster bytes')
    elif len(sys.argv)==1:
        sys.stdout.buffer.write(expected)
    else:
        raise SystemExit('Run without arguments to emit JSON or use --verify')

# SGR ASSET SKILL 1
# roster-1120@15df620a76173a3beb49b5692464d49a4a41598975f786170d465dd131cc6afd
# Output SHA-256 1680282b2238944cc776679bead127c315fd16d75dd53992cb1a3297a0f5ac0b
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 -B skills/roster_spelling.py to reproduce PR 12 (788262fb) from the archived roster. Compare with --verify.
# Use roster-191@53dde96d6bbbd6d2b7a1208c9ce7bdfb50b8e7e0223bd9e762c0baf842f97c03 [data] Keep the prior roster and location lore.
# Provides [data] Reviewed species labels and stable NPC and location IDs.
# See stamp.json for settings, input order and exact source hashes.
