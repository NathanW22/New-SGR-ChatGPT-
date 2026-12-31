#!/usr/bin/env python3
"""Trigger automation suite (A-036).

Nathan's directive: scripts that run automatically from game engine
triggers to provide stability and efficiency. This module sits beside
the shared generators (tools/generate.dart NPC/Gate,
tools/gear_import.py sheet compiler, tools/gear_browser_export.py)
and owns the small deterministic recomputations that otherwise get
re-derived by hand, by the narrator, or not at all after every state
change.

Contract for every automation:
  * Pure: state dict in, result dict out. No file, network, clock or
    unseeded random access; determinism comes from explicit seeds.
  * Idempotent: running twice on the same input returns the same
    output and never double-applies (unique-loot draws carry a
    draw_id; ticks take elapsed time as an input, not a wall clock).
  * Never blocks gameplay: malformed or partial input yields a
    `flags` list in the narrator-flag shape (kind/subject/detail)
    plus a safe default result, never an exception to the caller.
    The engine complies with the safe result now and the flag is
    investigated later, mirroring docs/narrator-flags.md.
  * Engine calculates, AI narrates: every number here is computed
    from declared tables (accord.heat.v1 bands, corruption stages,
    trait thresholds); the narrator receives results, not formulas.

Wiring each trigger into the engine (when save_load fires, where
equip changes commit, how results persist) is LENGTH for ChatGPT;
the registry, goldens and validator are supplied in
test/fixtures/trigger_automation.v1.json and docs/trigger-automation.md
so wiring is mechanical.

Usage:
  python3 -B tools/trigger_automation.py --options
  python3 -B tools/trigger_automation.py <automation> --input state.json
  python3 -B tools/trigger_automation.py <automation> < state.json
  python3 -B tools/trigger_automation.py --check   fixture goldens
  (--dry-run is accepted everywhere; this tool never writes state.)
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / 'test/fixtures/trigger_automation.v1.json'
SCHEMA = 'trigger.automation.v1'
CURRENT_SAVE_SCHEMA = 3

# accord.heat.v1 bands (A-028): id, low, high, decay/hr LOS-broken.
HEAT_BANDS = (
    ('clear', 0, 0, 0), ('noted', 1, 9, 6), ('inquiry', 10, 24, 4),
    ('wanted', 25, 44, 3), ('hunted', 45, 69, 2),
    ('sealed_hunt', 70, 89, 1), ('aurek_manhunt', 90, 100, 1),
)
# Artifact corruption stages (A-026).
CORRUPTION_STAGES = (
    ('untouched', 0, 0), ('touched', 1, 24), ('marked', 25, 49),
    ('shadowed', 50, 74), ('hollowed', 75, 99), ('consumed', 100, 100),
)
FLAG_CAP_PER_SCENE = 2


def _flag(kind, subject, detail):
    return {'kind': kind, 'subject': subject, 'detail': detail}


def _num(value, default=0):
    return value if isinstance(value, (int, float)) \
        and not isinstance(value, bool) else default


def _clamp(value, low, high):
    return max(low, min(high, value))


def _band(value, table):
    for row in table:
        if row[1] <= value <= row[2]:
            return row
    return table[-1] if value > table[-1][2] else table[0]


def save_integrity(state):
    """Trigger: save load. Orphan-ID + schema report; never mutates."""
    flags = []
    known = set(state.get('known_ids') or [])
    refs = state.get('references') or []
    orphans = sorted({r for r in refs if r not in known})
    schema = state.get('schema_version')
    if type(schema) is not int or schema < 0:
        flags.append(_flag('save_schema', 'schema_version',
                           'missing or non-integer; treat as legacy'))
        schema = 0
    migration = 'none' if schema == CURRENT_SAVE_SCHEMA else \
        'upgrade' if schema < CURRENT_SAVE_SCHEMA else 'future_save'
    if migration == 'future_save':
        flags.append(_flag('save_schema', 'schema_version',
                           f'save schema {schema} newer than engine '
                           f'{CURRENT_SAVE_SCHEMA}; load read-only'))
    if orphans:
        flags.append(_flag('orphan_ids', 'references',
                           f'{len(orphans)} unresolved ids quarantined'))
    return {
        'ok': not flags,
        'schema_version': schema, 'migration': migration,
        'references_checked': len(refs), 'orphan_ids': orphans,
        'repair_actions': [
            {'id': oid, 'action': 'quarantine_not_delete'}
            for oid in orphans],
        'flags': flags,
    }


def equip_recompute(state):
    """Trigger: equip change. Set/attunement/armor-stack recompute."""
    flags = []
    equipped = state.get('equipped') or []
    armor_stack = sum(_num(i.get('bonus')) for i in equipped
                      if i.get('slot') == 'armor')
    hands = [i for i in equipped if i.get('slot') in
             ('main_hand', 'off_hand', 'two_handed')]
    if any(i.get('slot') == 'two_handed' for i in hands) \
            and len(hands) > 1:
        flags.append(_flag('equip_conflict', 'hands',
                           'two-handed weapon with second hand item'))
    sets = {}
    for item in equipped:
        owner = item.get('owner_set')
        if owner:
            sets.setdefault(owner, []).append(item.get('id'))
    complete = []
    for owner, ids in sorted(sets.items()):
        needed = _num((state.get('set_sizes') or {}).get(owner))
        if needed and len(ids) >= needed:
            complete.append(owner)
    return {
        'armor_stack': armor_stack,
        'equipped_count': len(equipped),
        'complete_sets': complete,
        'attunement_active': bool(complete),
        'flags': flags,
    }


def corruption_tick(state):
    """Trigger: corruption change / scene end. Stage + reactions."""
    flags = []
    before = _clamp(_num(state.get('corruption')), 0, 100)
    delta = _num(state.get('delta'))
    if state.get('sealed_containment') and delta > 0:
        delta = 0
    if delta > 0 and not state.get('witnessed_condition'):
        flags.append(_flag('corruption_unwitnessed', 'delta',
                           'gain without witnessed condition refused'))
        delta = 0
    after = _clamp(before + delta, 0, 100)
    stage_before = _band(before, CORRUPTION_STAGES)[0]
    stage_after = _band(after, CORRUPTION_STAGES)[0]
    changed = stage_before != stage_after
    return {
        'corruption': after, 'stage': stage_after,
        'stage_changed': changed,
        'portrait_refresh': changed,
        'reaction_queue': ['npc_notice'] if changed
        and after >= 25 else [],
        'aura_active': after >= 100,
        'flags': flags,
    }


def heat_tick(state):
    """Trigger: time advance. Heat decay + band + jurisdiction exit."""
    heat = _clamp(_num(state.get('heat')), 0, 100)
    hours = max(0, _num(state.get('hours')))
    band = _band(heat, HEAT_BANDS)
    outside = state.get('outside_search_radius')
    lost = state.get('los_broken') is True
    unknown = lost and hours > 0 and type(outside) is not bool
    decay = band[3] * hours if lost and outside is True else 0
    after = _clamp(heat - decay, 0, 100)
    notoriety_gain = 0
    if state.get('jurisdiction_exit') is True and after and not unknown:
        notoriety_gain = after // 2
        after -= notoriety_gain
    return {
        'heat': after, 'band': _band(after, HEAT_BANDS)[0],
        'band_before': band[0], 'decayed': heat - after
        - notoriety_gain, 'notoriety_gain': notoriety_gain,
        'flags': [_flag('unknown_radius', 'outside_search_radius',
                        'preserve heat until search radius is known')] if unknown else [],
    }


def pick_available(available, seed, draw_id):
    # Stable selection over ordered IDs. The owning engine commits the result.
    digest = hashlib.sha256(
        f'{seed}|{draw_id}|{len(available)}'.encode()).hexdigest()
    return available[int(digest[:12], 16) % len(available)]


def unique_loot_draw(state):
    """Trigger: gate loot draw. Unique items draw once per save."""
    flags = []
    pool = state.get('pool') or []
    drawn = set(state.get('drawn_ids') or [])
    draw_id = state.get('draw_id')
    receipts = state.get('draw_receipts', {})
    done = state.get('completed_draws', [])
    if not isinstance(draw_id, str) or not draw_id.strip() or not isinstance(receipts, dict):
        return dict(item_id=None, already_drawn=False, drawn_ids=sorted(drawn),
                    flags=[_flag('invalid_draw', 'draw_id', 'require a stable draw ID and ledger')])
    if draw_id in receipts or draw_id in done:
        item = receipts.get(draw_id)
        if draw_id not in receipts and done == [draw_id]:
            item = state.get('previous_item_id')
        if not isinstance(item, str) or item not in drawn:
            item = None
            flags.append(_flag('missing_receipt', draw_id, 'hold for ledger reconciliation'))
        return dict(item_id=item, already_drawn=True, drawn_ids=sorted(drawn), flags=flags)
    if (any(not isinstance(x,str) or not x.strip() or x not in drawn
            for x in receipts.values()) or len(set(receipts.values()))!=len(receipts)):
        return dict(item_id=None, already_drawn=False, drawn_ids=sorted(drawn),
                    flags=[_flag('invalid_ledger', draw_id, 'check prior draw receipts')])
    available = [i for i in pool if i not in drawn]
    if not available:
        flags.append(_flag('unique_pool_empty', 'pool',
                           'all unique entries already drawn'))
        return {'item_id': None, 'already_drawn': False,
                'drawn_ids': sorted(drawn), 'flags': flags}
    seed = str(state.get('seed', ''))
    pick = pick_available(available, seed, draw_id)
    return {'item_id': pick, 'already_drawn': False,
            'drawn_ids': sorted(drawn | {pick}), 'flags': flags}


def settle_draw(ledger, draw_id, pool, seed):
    """Pure candidate snapshot. Publish only through the owning grant transaction."""
    result = unique_loot_draw(dict(ledger, draw_id=draw_id, pool=pool, seed=seed))
    if result['flags'] or result['already_drawn']:
        return ledger, result
    item = result['item_id']
    return dict(ledger, drawn_ids=result['drawn_ids'],
                inventory=[*ledger.get('inventory', []), item],
                draw_receipts={**ledger.get('draw_receipts', {}), draw_id:item}), result


def board_refresh(state):
    """Trigger: day rollover. Contract/vendor board expiry+rotation."""
    day = _num(state.get('day'))
    entries = state.get('entries') or []
    live = [e for e in entries
            if _num(e.get('expires_day'), 10 ** 9) >= day]
    expired = [e.get('id') for e in entries if e not in live]
    seed = str(state.get('seed', ''))
    live.sort(key=lambda e: hashlib.sha256(
        f'{seed}|{day}|{e.get("id")}'.encode()).hexdigest())
    cap = int(_num(state.get('cap'), len(live))) or len(live)
    return {'board': [e.get('id') for e in live[:cap]],
            'expired_ids': sorted(x for x in expired if x),
            'flags': []}


def context_assemble(state):
    """Trigger: narrator call. Tag-matched card selection on budget."""
    tags = set(state.get('scene_tags') or [])
    budget = state.get('token_budget')
    cards = state.get('cards') or []
    if (type(budget) is not int or budget < 0 or not isinstance(cards, list)
            or any(not isinstance(c, dict) or type(c.get('tokens')) is not int
                   or c['tokens'] <= 0 for c in cards)):
        return dict(card_ids=[], tokens_used=0, tokens_total_catalogue=0, tokens_saved=0,
                    flags=[_flag('invalid_budget', 'cards', 'check budget and all card costs')])
    ranked = sorted(
        cards,
        key=lambda c: (-len(tags & set(c.get('tags') or [])),
                       _num(c.get('tokens')), str(c.get('id'))))
    chosen, spent = [], 0
    for card in ranked:
        if not tags & set(card.get('tags') or []):
            continue
        cost = _num(card.get('tokens'))
        if spent + cost <= budget:
            chosen.append(card.get('id'))
            spent += cost
    total = sum(_num(c.get('tokens')) for c in cards)
    return {'card_ids': chosen, 'tokens_used': spent,
            'tokens_total_catalogue': total,
            'tokens_saved': total - spent, 'flags': []}


def flag_bundle(state):
    """Trigger: scene end / export. Dedupe + cap narrator flags."""
    seen, kept = set(), []
    for flag in state.get('flags') or []:
        key = (flag.get('kind'), flag.get('subject'))
        if key in seen:
            continue
        seen.add(key)
        kept.append(flag)
    kept.sort(key=lambda f: (-_num(f.get('severity')),
                             str(f.get('kind')), str(f.get('subject'))))
    return {'flags': kept[:FLAG_CAP_PER_SCENE],
            'overflow_count': max(0, len(kept) - FLAG_CAP_PER_SCENE),
            'deduped_count': len(state.get('flags') or []) - len(kept)}


def telemetry_aggregate(state):
    """Trigger: session end. Balance review aggregation."""
    events = state.get('events') or []
    by_type = {}
    for event in events:
        bucket = by_type.setdefault(
            event.get('type', 'unknown'),
            {'count': 0, 'payout_total': 0, 'wins': 0})
        bucket['count'] += 1
        bucket['payout_total'] += _num(event.get('payout'))
        bucket['wins'] += 1 if event.get('win') else 0
    for bucket in by_type.values():
        bucket['payout_avg'] = round(
            bucket['payout_total'] / bucket['count'], 2) \
            if bucket['count'] else 0
        bucket['win_rate'] = round(
            bucket['wins'] / bucket['count'], 4) \
            if bucket['count'] else 0
    return {'events': len(events), 'by_type': by_type, 'flags': []}


def trait_flaw_offer(state):
    """Trigger: habit threshold. Earned-flaw offer evaluation."""
    habits = state.get('habits') or {}
    owned = set(state.get('owned_traits') or [])
    declined = state.get('declined') or {}
    offers = []
    for offer in state.get('offers') or []:
        habit = offer.get('habit')
        if offer.get('trait_id') in owned:
            continue
        if _num(habits.get(habit)) < _num(offer.get('threshold'), 1):
            continue
        if _num(state.get('day')) - _num(
                declined.get(offer.get('trait_id')), -10 ** 9) < 7:
            continue
        offers.append(offer.get('trait_id'))
    return {'offers': sorted(offers), 'flags': []}


AUTOMATIONS = {
    'save_integrity': save_integrity,
    'equip_recompute': equip_recompute,
    'corruption_tick': corruption_tick,
    'heat_tick': heat_tick,
    'unique_loot_draw': unique_loot_draw,
    'board_refresh': board_refresh,
    'context_assemble': context_assemble,
    'flag_bundle': flag_bundle,
    'telemetry_aggregate': telemetry_aggregate,
    'trait_flaw_offer': trait_flaw_offer,
}


def run(name, state):
    """Run one automation; never raise to the caller."""
    fn = AUTOMATIONS.get(name) if isinstance(name, str) else None
    if fn is None:
        return {'flags': [_flag('unknown_automation', name,
                                'not in registry; no-op')]}
    try:
        return fn(state if isinstance(state, dict) else {})
    except Exception as exc:  # failure policy: flag, never block
        return {'flags': [_flag('automation_error', name, str(exc))]}


def check_fixture(path=FIXTURE):
    fixture = json.loads(Path(path).read_text(encoding='utf-8'))
    errors = []
    if fixture.get('schema') != SCHEMA:
        errors.append('schema must be trigger.automation.v1')
    for case in fixture.get('golden_cases') or []:
        got = run(case['automation'], case['input'])
        if got != case['expected']:
            errors.append(f"{case['id']}: {got} != {case['expected']}")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('automation', nargs='?')
    parser.add_argument('--input')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--options', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    if args.options:
        print(json.dumps(sorted(AUTOMATIONS), indent=1))
        return 0
    if args.check:
        errors = check_fixture()
        for error in errors:
            print(error)
        print(f'{len(errors)} errors')
        return 1 if errors else 0
    if not args.automation:
        parser.print_usage(sys.stderr)
        return 2
    raw = Path(args.input).read_text(encoding='utf-8') \
        if args.input else sys.stdin.read()
    state = json.loads(raw) if raw.strip() else {}
    print(json.dumps(run(args.automation, state), indent=1,
                     sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
