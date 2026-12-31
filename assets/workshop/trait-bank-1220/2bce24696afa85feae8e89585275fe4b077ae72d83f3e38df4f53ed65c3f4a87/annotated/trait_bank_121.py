"""Compile the original trait cards into a validated preview bank. No saves or random draws."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from trait_lab import BANK, Bank, unique

# The authoring file is the single editable source. Every line is read in each build.
def compile_cards():
    cards = json.loads((ROOT/'skills/trait_cards_121.json').read_text(encoding='utf-8'),
                       object_pairs_hook=unique)
    Bank(cards)
    return json.dumps(cards, indent=2, ensure_ascii=False, sort_keys=True)+'\n'


if __name__ == '__main__':
    data = compile_cards()
    if sys.argv[1:] == ['--verify']:
        if data.encode() != BANK.read_bytes():
            raise SystemExit('Trait fixture drift. Rebuild from the reviewed cards.')
    elif not sys.argv[1:]:
        BANK.write_text(data, encoding='utf-8')
    else:
        raise SystemExit('Use --verify or no arguments')


# SGR ASSET SKILL 1
# trait-bank-1220@2bce24696afa85feae8e89585275fe4b077ae72d83f3e38df4f53ed65c3f4a87
# Output SHA-256 8a8bae07685f078a4fa8210e6281cf69fe17c81169cd191b341ef9a58096c77e
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 -B skills/trait_bank_121.py then --verify. Run the trait lab tests and check every incident link.
# Original source. No parent asset skills.
# Provides [data] Validated background, milestone and efficiency cards with source, resolver and reproduction examples.
# See stamp.json for settings, input order and exact source hashes.
