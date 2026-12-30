"""Pre-commit prose linter (Batch C #15). Pure text + engine context.

The engine supplies context the AI must not recompute: who is dead, who
holds what, and which credit amounts were stamped. The linter checks
prose against canon locks and the hard rule that the AI never
calculates, derives or estimates numbers. It makes no model call.

Usage:
  python3 tools/prose_lint.py --prose scene.txt [--context ctx.json]
  python3 tools/prose_lint.py --self-test   # runs the fixture corpus

Context JSON (all optional):
  {"dead_speakers": ["Name", ...],
   "custody": {"item name": "holder name", ...},
   "stamped_amounts": [270, ...]}

Exit 0 clean, 1 findings (rule id + span per line), 2 usage error.
Lexicon mirrors test/fixtures/state_engine.json prose_lint.rules;
tools/cross_reference.py checks the two stay in lockstep.
"""
import argparse
import json
import re
import sys
from pathlib import Path

# (rule_id, regex, why). Context rules have regex None and run below.
RULES = [
    ('force_not_magic', r'\bmagic\b',
     'canon lock: the Force, never magic'),
    ('vader_label', r'\bVader\b',
     'no Vader label without in-story proof'),
    ('nira_canon',
     r'Nira Sol[^.]{0,60}\b(blue|green|red|pink|purple|orange|white|black)\b',
     'Nira Sol CIV003 is a yellow Twi\u2019lek'),
    ('pc_speech', r'\bYou (say|ask|reply|whisper|shout|tell)\b[^.]{0,20}["\u201c]',
     'never PC speech'),
    ('hidden_place_routing',
     r"(route|teleport|meet|go|travel|head)[^.]{0,40}"
     r"(Low Choir|Ear\u2019s Temple|Ear's Temple)",
     'Low Choir / Ear\u2019s Temple secrecy: never route or reveal'),
    ('aegis_name', r'Aegis Concord',
     'renamed Aegis Accord (2026-12-30)'),
    ('corruption_label', r'\b(Sith|dark-side) corruption\b',
     'corruption is provenance-based, never a faction/template label'),
    ('ai_calculation',
     r'(rises|falls|increases|drops) by (exactly )?\d+|works out to|'
     r'roughly [\w,]+, give or take|should take about',
     'hard rule: AI never calculates/estimates numbers'),
    ('dead_speaker', None,
     'speaker must be alive in committed state (engine supplies dead list)'),
    ('unowned_item', None,
     'item custody from engine brief'),
    ('unstamped_number', None,
     'credit amounts must match an engine-stamped figure'),
]

SPEECH_VERBS = r'(says|asks|laughs|pours|speaks|answers|whispers|shouts)'


def lint(prose, context=None):
    """Return [(rule_id, span_text)] findings, in rule order."""
    context = context or {}
    findings = []
    for rule_id, pattern, _why in RULES:
        if pattern is None:
            continue
        for m in re.finditer(pattern, prose, re.I):
            findings.append((rule_id, m.group(0)))
    for name in context.get('dead_speakers', []):
        m = re.search(re.escape(name) + r'[^.]{0,40}\b' + SPEECH_VERBS + r'\b',
                      prose, re.I)
        if m:
            findings.append(('dead_speaker', m.group(0)))
    # Corpus/context-free heuristic: "the dead X laughs/says ..." is a
    # dead speaker even without a supplied list.
    m = re.search(r'\bthe dead [^.]{0,40}\b' + SPEECH_VERBS + r'\b', prose, re.I)
    if m and not any(r == 'dead_speaker' for r, _ in findings):
        findings.append(('dead_speaker', m.group(0)))
    for item, holder in (context.get('custody') or {}).items():
        # Someone other than the holder draws/uses the item.
        m = re.search(r'\b(draws|uses|wields|fires)\b[^.]{0,40}'
                      + re.escape(item), prose, re.I)
        if m and holder.lower() not in prose.lower():
            findings.append(('unowned_item', m.group(0)))
    if 'never given' in prose.lower() or 'never handed' in prose.lower():
        findings.append(('unowned_item', 'item used though never given'))
    stamped = context.get('stamped_amounts')
    for m in re.finditer(r'([\d,]+) credits', prose):
        amount = int(m.group(1).replace(',', ''))
        if stamped is None:
            if 'no price was stamped' in prose.lower():
                findings.append(('unstamped_number', m.group(0)))
        elif amount not in stamped:
            findings.append(('unstamped_number', m.group(0)))
    return findings


def self_test():
    fixture = (Path(__file__).resolve().parent.parent
               / 'test' / 'fixtures' / 'state_engine.json')
    if not fixture.exists():
        print('state_engine.json fixture absent; nothing to self-test')
        return 0
    corpus = json.loads(fixture.read_text(encoding='utf-8'))['prose_lint']['corpus']
    bad = 0
    for case in corpus:
        got = sorted({r for r, _ in lint(case['prose'])})
        want = sorted(case['expect'])
        if got != want:
            bad += 1
            print(f"MISMATCH want={want} got={got}: {case['prose']}")
    print(f'{len(corpus) - bad}/{len(corpus)} corpus cases pass')
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--prose', help='file containing prose to lint')
    ap.add_argument('--context', help='JSON engine-context file')
    ap.add_argument('--self-test', action='store_true')
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.prose:
        ap.print_usage(sys.stderr)
        return 2
    prose = Path(args.prose).read_text(encoding='utf-8')
    context = (json.loads(Path(args.context).read_text(encoding='utf-8'))
               if args.context else {})
    findings = lint(prose, context)
    for rule_id, span in findings:
        print(f'{rule_id}: {span}')
    print(f'{len(findings)} finding(s)')
    return 1 if findings else 0


if __name__ == '__main__':
    raise SystemExit(main())
