"""Cross-reference validator for shipped SGR data.

One read-only checker over the tables every system joins against:
seed NPCs/locations, faction catalog/doctrine/names, gate sites, civic
polities, faction gear, the generated gear registry and gate loot
pools, generic STOCK, faction kits, crate themes/skills/beats
vocabularies, and the
story bank (including environment() inference, actor bridges and
forge pool lockstep), flight incidents, pressure fixtures,
gear-import provenance and the sheet conversion fixtures,
gate variety pools, location lore depth, narrator flavour cards,
the Aegis Accord crime/warrant/prison fixture, the 1.13/1.14
shipped tables (intel cases, regions, journeys, spotlight,
commerce, routes, contact web, Corellia, faction ledger, story
focus, capabilities, consequences, casebook, world sim,
decision), crate-theme resolution, vocabulary/secrecy agreement,
the shipped-table fixture, doc stamps, and the Batch A
context-diet fixture (selection goldens, delta envelope, ledger,
salvage corpus, unified policy), the engine input fixtures, and the
portrait observation fixture (D-007 synthetic 5x4 matrix), and the
reunion knowledge fixture (D-010 synthetic 3x2x2 matrix). It
parses Dart/Python/JSON data files as text (no imports of game code)
so it can run anywhere.

Checks are presence-aware: a table that is absent on this branch (for
example the gear registry before its PR merges) is reported as skipped
rather than failing CI for an unmerged PR, while a half-present pair
(registry without loot pools, catalog without STOCK wiring) is an
error. On a combined tree every check runs.

Run directly for a report; tools/test_cross_reference.py wraps it for CI.
Known, deliberate exceptions live in WAIVERS with reasons — an error is
only suppressed when its (check, key) pair is listed there, and the
test suite fails if a waiver stops being used (stale waiver).
"""
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

# (check, key) -> reason. Every waiver is a deliberate, reviewed exception.
WAIVERS = {}

# Reviewed story-place labels that are deliberately not seed locations.
# Unlike a waiver (a suppressed error), a label here is a checked record:
# its kind must be known, it must not shadow a LOC name, and an unused
# label is a stale-record error.
PLACE_LABELS = {
    'Outer Rim': ('region',
                  'Regional label for the frontier case; the military '
                  'fronts are LOC025 Outer Rim Fronts, a different, '
                  'narrower place.'),
    'Forgotten moon': ('unlisted',
                       'Deliberately unlisted sanctuary moon; naming or '
                       'routing it would invent canon.'),
    'Gate perimeter': ('generic',
                       'Generic approach to any Gate, not one site.'),
}
PLACE_KINDS = {'region', 'unlisted', 'generic'}

# Reviewed seed species strings that are not in the NPC compiler catalog
# pool (lib/core/npc_catalog.dart `species`). The catalog pool is what the
# generator may draw; adding a string there would claim body/appearance
# assumptions and shift seeded draws, so seed-only identities are
# reviewed here instead: every seed species must join the catalog pool or
# carry a record below, records must stay in use, and deliberately
# distinct identities (Dathomirian vs Dathomirian Zabrak, the Precursor
# fragments vs the catalog construct) are never merged.
# value: (classification, reason)
SPECIES_REVIEW = {
    'Precursor-human hybrid': ('distinct', 'Zara Ven alone. Keep her ancestry out of ordinary rolls.'),
    'Sith Pureblood': ('distinct', 'Darth Vethis. Identity does not confer rank or powers.'),
    'Dathomirian': ('distinct',
                    'Nightsister-clan identity in seed; not generatable '
                    'until body/appearance assumptions are reviewed.'),
    'Dathomirian (Rattataki appearance)':
        ('distinct', 'Named-character appearance qualifier; kept '
                     'distinct from both Dathomirian rows.'),
    'Falleen': ('distinct', 'Named-character species, not in the '
                            'generator pool.'),
    'Hutt': ('distinct', 'Cartel species in seed; a generatable Hutt '
                         'needs reviewed body/appearance assumptions.'),
    'Weequay': ('distinct', 'Named-character species, not in the '
                            'generator pool.'),
    "Yoda's species": ('distinct', 'Deliberately unnamed in canon; '
                                   'never give it a catalog name.'),
    'Human (clone)': ('variant:Human', 'Clone provenance qualifier on '
                                       'a Human row.'),
    'Human (dark-side tainted)':
        ('variant:Human', 'Provenance/taint qualifier, not a species '
                          'change; corruption is by provenance.'),
    'Human (former Nightsister)':
        ('variant:Human', 'History qualifier on a Human row.'),
    'Human-replica droid': ('construct', 'Replica droid, not Human.'),
    'Kaleesh cyborg': ('distinct', 'Named-character cyborg identity.'),
    'Precursor fragment (non-corporeal)':
        ('construct', 'Fragment identity, distinct from the catalog '
                      'Precursor construct the generator draws.'),
    'Pure Precursor fragment (non-corporeal)':
        ('construct', 'Purest fragment identity; kept distinct from '
                      'the other fragment row.'),
    'Various': ('group', 'Group entry, not one body or species.'),
}

# Reviewed gear tier/pool records (2026-12-30, Move 5 audit).
# Registry `named` means the sheet row carries the `legendary` tag; it
# does not by itself prove a canon owner. Nathan's rule is narrower:
# a named canon-owner item is always S rank and hand-placed loot only.
# The 57 named rows split 52 S (canon-owner hilts/robes/gear) + 5 A.
# Each A row below was reviewed against its name/lore/description and
# has no canon owner: it is a legendary generic (species weapon,
# salvaged droid part, faction beskar, royal regalia), so A tier with
# the +3 named bump (bonus 12, one step under named-canon S at 15) is
# legitimate and no sheet tier change is made. Any future named row
# below S must either be re-tiered S in the sheets or gain a record
# here with the no-canon-owner reasoning; an unrecorded one fails.
# Symmetrically, unnamed S rows are endgame generics only when
# reviewed: the 11 below are all rare heavy/sniper military weapons
# with no owner in name or lore. A new unnamed S row fails until it
# is reviewed here (or, if it is canon-owner gear, given the
# `legendary` tag in the sheets so it becomes named S hand-placed).
# Records are keyed by stable sheet ID and carry the registry name:
# a renamed, re-tiered, re-tagged or deleted item makes its record
# stale and fails, so the set cannot fossilize.
# value: (registry name, classification, reason)
NAMED_TIER_REVIEW = {
    'WPN-2041': ('Amphistaff', 'legendary-generic',
                 'Yuuzhan Vong species weapon type, no individual '
                 'owner in name or lore; A legendary hand-placed.'),
    'ARM-5065': ('Droideka Shield Generator (Salvaged)',
                 'legendary-generic',
                 'Salvaged destroyer-droid part, generic by '
                 'construction; no canon owner.'),
    'ARM-5024': ('Mandalorian Chest Plate (Beskar)',
                 'legendary-generic',
                 'Faction beskar plate with no named wearer; not a '
                 'canon character\'s armor as sheeted.'),
    'ARM-5014': ('Mandalorian Helmet (Beskar)', 'legendary-generic',
                 'Faction beskar helmet with no named wearer; not a '
                 'canon character\'s helmet as sheeted.'),
    'WPN-3082': ('Baragwin Assault Gun', 'unnamed-s-rare',
                 'Old Republic era heavy weapon class, no owner.'),
    'WPN-3060': ('DC-15x Sniper Rifle', 'unnamed-s-rare',
                 'Clone sniper rifle model, issued gear, no owner.'),
    'WPN-3086': ('FWMB-10 Megablaster', 'unnamed-s-rare',
                 'Merr-Sonn repeater model, issued gear, no owner.'),
    'WPN-3075': ('HH-15 Projectile Launcher', 'unnamed-s-rare',
                 'Merr-Sonn launcher model, issued gear, no owner.'),
    'WPN-3088': ('Heavy Repeating Blaster', 'unnamed-s-rare',
                 'Emplaced squad repeater; description says generic.'),
    'WPN-3096': ('Long-Range Sniper Rifle', 'unnamed-s-rare',
                 'Agent long-rifle class, no named marksman.'),
    'WPN-3089': ('Mandalorian Heavy Repeater', 'unnamed-s-rare',
                 'Neo-Crusader support weapon class, no owner.'),
    'WPN-3072': ('NT-242 Long-Range Rifle', 'unnamed-s-rare',
                 'Rebel marksman rifle model, issued gear, no owner.'),
    'WPN-3076': ('PLX-1 Portable Missile Launcher', 'unnamed-s-rare',
                 'Plex launcher model, issued gear, no owner.'),
    'WPN-3071': ('Valken-38x Sniper Rifle', 'unnamed-s-rare',
                 'Imperial sniper rifle model, issued gear, no owner.'),
    'WPN-3085': ('Z-6 Rotary Blaster Cannon', 'unnamed-s-rare',
                 'Clone rotary cannon model, issued gear, no owner.'),
}
NAMED_TIER_CLASSES = {'legendary-generic', 'unnamed-s-rare'}

# Reviewed pool exclusions: unnamed registry items deliberately in no
# loot pool. Empty today -- after the duel-accessory Elite role fix
# (tools/gear_import.py) every unnamed item is pooled, and CLO-6033
# Echani Duelist Silks, previously the only unreachable generic, is
# in the B/A/S/EX Elite pools. An unnamed item that drops out of
# every pool fails unless recorded here with a reason; a record for
# an item that is pooled, named, renamed or deleted is stale.
# value: (registry name, reason)
POOL_EXCLUSION_REVIEW = {}

TIERS = {'E', 'D', 'C', 'B', 'A', 'S'}
RARITIES = {'common', 'uncommon', 'rare', 'legendary'}
GRADES = {'Worn', 'Serviceable', 'Reinforced', 'Precision', 'Masterwork',
          'Ascendant', 'Singular'}
# perkEffects domains: the four check domains plus 'growth', which is
# deliberately not a gear/check effect (limitless force potential).
PERK_DOMAINS = {'social', 'duel', 'force', 'engineering', 'growth'}

EFFECTS = {'saber', 'blaster', 'armor', 'aim', 'duel', 'force', 'social',
           'engineering'}
SLOTS = {'head', 'chest', 'legs', 'feet', 'main', 'off', 'back', 'neck',
         'ring', 'ring1', 'ring2', 'utility', 'utility1', 'utility2',
         'utility3'}
STANDING_GATES = {0, 5, 15, 30, 55, 80}
CASE_FIELDS = ['title', 'locations', 'details', 'beat', 'object', 'actor',
               'line', 'goal', 'tests', 'truths', 'faction', 'stages',
               'fallback', 'reward', 'actions']
PLACEHOLDERS = ['<redacted>', 'TBD', 'TODO', 'FIXME', 'Lorem ipsum']

# --- Batch 1 (truth + guardrails) reviewed records -------------------
# Like PLACE_LABELS / SPECIES_REVIEW, these are checked records, not
# waivers: each entry must stay in use and accurate, a stale entry is
# an error, and anything outside the record fails. WAIVERS stays {}.

# Crate THEMES (tools/progression.py) grant name-keyed items. At
# 1.14.0 all 15 names resolved in no gear table; Batch 3 replaced
# them with names that resolve in the registry, GEAR, SIGNATURES or
# the faction CATALOG, so the known-unresolved set is empty and any
# unresolved theme name is an error.
CRATE_THEME_KNOWN_UNRESOLVED = set()

# Intel officers (assets/intel_cases.json): three warrant stages are
# deliberately not a fixed seed NPC. The hunter is assigned per case
# (tools/intel.py generate() draws AEGI013/AEGI014), so the bank
# records the placeholder 'assigned hunter' for exactly these
# stages. Inventing a fixed officer would be new canon; any other
# placeholder, or this one at another stage, is an error, and a
# stage that gains a real officer makes this record stale.
INTEL_OFFICER_PLACEHOLDER = 'assigned hunter'
INTEL_PLACEHOLDER_STAGES = {'cornered', 'taken', 'tracked'}

# Intel zone coverage (A-021): 21 cases over 14 PLACES zones left
# 20 of 34 seed locations drawing only the 6 'any' cases. The bank
# now carries 33 cases over 26 zones; every PLACES zone must hold
# at least one zoned case, and hidden/member-only sites never
# become intel zones (a case there would route players to them).
INTEL_ZONE_FLOOR = 26
INTEL_HIDDEN_ZONES = {'Precursor Vault (Unknown)',
                      'Bleeding Cathedral Site (Ilum or hidden '
                      'Sith world)', 'The Low Choir',
                      'The Ear’s Temple'}


def intel_coverage_errors(cases_map, places):
    """A-021 checks; returns [(check, key, message)]. Pure: no I/O."""
    errors = []
    zoned = {}
    for theme, row in sorted(cases_map.items()):
        zone = row.get('zone') if isinstance(row, dict) else None
        if zone != 'any':
            zoned.setdefault(zone, []).append(theme)
    if len(places) < INTEL_ZONE_FLOOR:
        errors.append(('intel.coverage', 'PLACES',
                       f'intel PLACES has {len(places)} zones, '
                       f'below the {INTEL_ZONE_FLOOR}-zone floor'))
    for zone in sorted(set(places) - set(zoned)):
        errors.append(('intel.coverage', zone,
                       f'PLACES zone {zone!r} holds no zoned intel '
                       f'case; its locations draw only any cases'))
    for zone in sorted(set(zoned) & INTEL_HIDDEN_ZONES):
        errors.append(('intel.coverage', zone,
                       f'hidden site {zone!r} must not be an intel '
                       f'zone'))
    return errors

# Vocabulary agreement (docs/vocabulary.md is the single source).
# Two tier ladders coexist by design: Gate generation and gear cap
# at S; inhabitants, loot pools, GATE_XP and world-sim gate threads
# carry EX above S. EX is never a gear tier.
TIER_LADDER_E_S = ['E', 'D', 'C', 'B', 'A', 'S']
TIER_LADDER_E_EX = ['E', 'D', 'C', 'B', 'A', 'S', 'EX']
# Seed NPC ID prefixes (28). A prefix is the faction code except
# the recorded exceptions: SEN/CLONE serve REPU, CIV is unaffiliated
# (NONE), and ARC-* identities keep their own factions.
ID_PREFIX_FACTION = {
    'AEGI': 'AEGI', 'ARC': None, 'ARCA': 'ARCA', 'BLAC': 'BLAC',
    'CIV': 'NONE', 'CLONE': 'REPU', 'CORP': 'CORP', 'CRIM': 'CRIM',
    'EXIL': 'EXIL', 'FORB': 'FORB', 'HUNT': 'HUNT', 'HUTT': 'HUTT',
    'JEDI': 'JEDI', 'MAND': 'MAND', 'MERG': 'MERG', 'NIGH': 'NIGH',
    'NOCT': 'NOCT', 'PREC': 'PREC', 'REDR': 'REDR', 'REPU': 'REPU',
    'RUNR': 'RUNR', 'SEN': 'REPU', 'SEPA': 'SEPA', 'SHBR': 'SHBR',
    'SHCO': 'SHCO',
    'SITH': 'SITH', 'VAGA': 'VAGA', 'WAYF': 'WAYF',
}
# Location `type` is free text today; these are the 10 values in
# use. A new value is a vocabulary change: record it here and in
# docs/vocabulary.md in the same PR.
LOCATION_TYPES = {
    'Planet', 'Moon', 'Region', 'Station', 'Facility', 'Site',
    'Gate Site', 'Site (unlisted)', 'City (Tatooine)',
    'Site (Nar Shaddaa, under LOC007)',
}
# Hidden sites: narrator-only, never public routing (LOC032 Low
# Choir, LOC033 Ear's Temple, plus LOC027/LOC028). The secrecy
# surface table in docs/vocabulary.md states where the names may
# and may not print; the checks below enforce the machine-readable
# half (hidden set, cards, prose lint, password containment).
HIDDEN_SITES = {'LOC027', 'LOC028', 'LOC032', 'LOC033'}
SECRECY_SURFACES = [
    'assets/seed.json', 'lib/core/narrative_context.dart',
    'lib/core/sandbox_context.dart', 'lib/core/story_bank.dart',
    'tools/prose_lint.py', 'player-facing choices',
    'narrator guidance', 'docs/vocabulary.md',
]
# Doc stamp convention: contributor docs carry a stamp naming the
# main version they were last reviewed against. A count without a
# stamp is a fossil waiting to happen (see docs/vocabulary.md).
DOC_STAMP_RE = (r'Stamp: last reviewed against main '
                r'(\d+\.\d+\.\d+\+\d+) \([0-9a-f]{7,40}\), '
                r'\d{4}-\d{2}-\d{2}')
STAMPED_DOCS = ['docs/data-authoring.md', 'docs/error-messages.md',
                'docs/investigations.md', 'docs/narrator-contract.md',
                'docs/parity-matrix.md', 'docs/vocabulary.md',
                'docs/width-targets.md', 'test/fixtures/README.md']


class Report:
    def __init__(self):
        self.errors = []   # (check, key, message)
        self.waived = []   # (check, key, message, reason)
        self.skipped = []  # check families absent on this branch

    def error(self, check, key, message):
        reason = WAIVERS.get((check, key))
        if reason:
            self.waived.append((check, key, message, reason))
        else:
            self.errors.append((check, key, message))

    def ok(self):
        return not self.errors


def _read(root, rel):
    path = root / rel
    return path.read_text(encoding='utf-8') if path.exists() else ''


def _py_literal(src, name):
    """Extract a top-level `NAME = <literal>` assignment via ast."""
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == name
                for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def _dart_map_keys(src, pattern):
    return re.findall(pattern, src, re.M)


def _json_no_dupes(text):
    """json.loads that also reports duplicate object keys.

    Item tables are name-keyed, so a duplicated name in the JSON text
    would silently overwrite the earlier entry at load time.
    """
    dupes = []

    def hook(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                dupes.append(key)
            obj[key] = value
        return obj

    return json.loads(text, object_pairs_hook=hook), dupes


def _catalog_classes(catalog_src):
    """Faction code -> class list, parsed from npc_catalog.dart text."""
    classes = {}
    for m in re.finditer(r'"([A-Z]{4})": \{', catalog_src):
        seg = catalog_src[m.start():m.start() + 4000]
        cm = re.search(r'"classes": \[(.*?)\]', seg, re.S)
        if cm:
            classes[m.group(1)] = re.findall(r'"([^"]+)"', cm.group(1))
    return classes


# --- D-006 / D-008 pre-fill fixtures (docs/width-targets.md) -------------
# career.exercises.v1 pins the alternate exercise per aim by approved ID:
# preparation, constrained rehearsal, verification, in that order. The
# live PATHS/GENERAL sequences in tools/ambitions.py stay the default
# until ChatGPT wires versioned selection with a legacy default.
CAREER_EXISTING_PATHS = {
    'Build a business': ('Cost a pilot order', 'Estimate break-even volume',
                         'Draft a supplier fallback'),
    'Master a discipline': ('Isolate a weak technique',
                            'Repeat it under time pressure',
                            'Run a blind proficiency test'),
    'Protect family': ('Map evacuation routes', 'Run a blackout drill',
                       'Rehearse a failed rendezvous'),
    'Discover lost knowledge': ('Index practice fragments',
                                'Compare contradictory copies',
                                'Build a translation key'),
    'Earn recognition': ('Rehearse a demonstration', 'Prepare a portfolio',
                         'Practice answering objections'),
    'Pay off a debt': ('Review expenses', 'Draft an installment budget',
                       'Test a reduced-income plan'),
    'Find a missing friend': ('Rehearse a trace on invented records',
                              'Test a false lead',
                              'Practice a discreet inquiry'),
    'Secure a home': ('Compare sample leases', 'Model a deposit plan',
                      'Check a mock housing contract'),
    'Explore distant worlds': ('Chart a simulated jump',
                               'Model a fuel shortage',
                               'Plot an emergency return'),
    'Mentor a successor': ('Draft an introductory lesson',
                           'Design a supervised drill',
                           'Prepare a final assessment'),
    'Expose corruption': ('Audit a practice ledger',
                          'Test a false allegation',
                          'Rehearse witness protection'),
    'Retire peacefully': ('Review recurring costs',
                          'Price a reduced workload',
                          'Design a handover checklist'),
}
CAREER_GENERAL = ('Practice a core technique', 'Identify a recurring error',
                  'Retest under pressure')
CAREER_INCOME = {'Build a business', 'Pay off a debt', 'Secure a home',
                 'Retire peacefully'}
CAREER_APPROVED = {
    'EX001': ('Build a business', ('Sketch a sample offer', 'Rehearse a supply delay', 'Audit a mock invoice')),
    'EX002': ('Master a discipline', ('Record a baseline attempt', 'Practice with a handicap', 'Compare a timed retest')),
    'EX003': ('Protect family', ('List essential contacts', 'Drill a silent departure', 'Verify contact check-ins')),
    'EX004': ('Discover lost knowledge', ('Sort sample excerpts', 'Reconcile variant spellings', 'Test the key on a passage')),
    'EX005': ('Earn recognition', ('Outline a sample talk', 'Present to a mock panel', 'Review recorded feedback')),
    'EX006': ('Pay off a debt', ('Catalogue sample obligations', 'Simulate a missed payment', 'Verify a revised schedule')),
    'EX007': ('Find a missing friend', ('Build a mock timeline', 'Follow a decoy trail', 'Check an inquiry script')),
    'EX008': ('Secure a home', ('List housing requirements', 'Inspect a sample dwelling', 'Verify sample occupancy terms')),
    'EX009': ('Explore distant worlds', ('Prepare a sample manifest', 'Navigate a simulated detour', 'Verify return contingencies')),
    'EX010': ('Mentor a successor', ('Assess sample starting skills', 'Coach a timed exercise', 'Review a learner self-assessment')),
    'EX011': ('Expose corruption', ('Map sample approval chains', 'Trace a planted discrepancy', 'Verify a redacted summary')),
    'EX012': ('Retire peacefully', ('Inventory sample commitments', 'Trial a lighter schedule', 'Verify a succession note')),
}
# transfer.parity.v1 pins one synthetic round trip per view x direction.
# Owners: tools/campaign_handoff.py + lib/core/campaign_folder.dart;
# ChatGPT owns the transfer adapters. No new runtime verbs.
TRANSFER_PRESERVE = 'clock|resources|actors|knowledge|choices|ui'
TRANSFER_VIEWS = ('Intel', 'Galaxy', 'Missions', 'Ship', 'History')
TRANSFER_DIRECTIONS = ('portable-to-linked', 'linked-to-portable')
TRANSFER_SCENARIOS = ('resume', 'interrupted', 'retry')
TRANSFER_APPROVED = {
    'TP001': ('Intel', 'portable-to-linked', 'resume'),
    'TP002': ('Galaxy', 'portable-to-linked', 'interrupted'),
    'TP003': ('Missions', 'portable-to-linked', 'retry'),
    'TP004': ('Ship', 'portable-to-linked', 'resume'),
    'TP005': ('History', 'portable-to-linked', 'interrupted'),
    'TP006': ('Intel', 'linked-to-portable', 'retry'),
    'TP007': ('Galaxy', 'linked-to-portable', 'resume'),
    'TP008': ('Missions', 'linked-to-portable', 'interrupted'),
    'TP009': ('Ship', 'linked-to-portable', 'retry'),
    'TP010': ('History', 'linked-to-portable', 'resume'),
}


# A-008 force.vocabulary.v1: Force/ichor wording draft accepted for
# 1.17 (docs/assignments.md). ChatGPT: draft wording, preserve legacy
# IDs, test aliases before renaming. The four old values below are
# still the shipped catalog/site strings; renaming them touches the
# Dispatch closure (rebuild + fingerprint, LENGTH) and saved
# class/path/foe-family strings (alias resolution on load), so this
# record pins the replacement wording and the exact shipped counts.
# Any new magick/sorcerer occurrence fails; a count dropping below
# the record means a rename landed and the record is stale.
# value: (old, new, kind, owner)
FORCE_VOCAB_APPROVED = {
    'FV001': ('Sorcerer', 'Dark Ritualist', 'class', 'SITH'),
    'FV002': ('Sith Sorcerer', 'Sith Ritualist', 'class', 'SITH'),
    'FV003': ('Dathomiri Magick', 'Dathomiri Ichor', 'path', 'NIGH'),
    'FV004': ('magick-twisted sentries', 'ichor-twisted sentries',
              'foe-family', 'LOC005'),
}
# Exact magick/sorcerer occurrence counts in shipped surfaces at
# 1.18.0+36 (e3fa50a). Historical docs (update-proposal), the
# gamesave mirror and assets/workshop archives are excluded: they
# are provenance records, never edited. Compiled HTML counts are
# the Dispatch/NPC-compiler/portrait-studio builds of the lib rows.
FORCE_VOCAB_SHIPPED = {
    'lib/core/npc_catalog.dart': {'magick': 1, 'sorcerer': 2},
    'lib/core/inhabitants.dart': {'magick': 1, 'sorcerer': 0},
    'lib/core/sites.dart': {'magick': 1, 'sorcerer': 0},
    'SGR-Gate-Dispatch.html': {'magick': 3, 'sorcerer': 2},
    'docs/SGR-NPC-Compiler.html': {'magick': 2, 'sorcerer': 4},
    'docs/SGR-Portrait-Studio.html': {'magick': 1, 'sorcerer': 2},
    'tools/preview/npc-original.html': {'magick': 1, 'sorcerer': 2},
}
# Alias resolution contract for saved strings: exact, case-sensitive
# old value resolves to the new value; the new value and every
# unrelated value resolve to themselves (FV110 pins case-sensitivity
# so a lowercase free-text mention is never rewritten).
FORCE_VOCAB_ALIASES = {
    'FV101': ('class', 'Sorcerer', 'Dark Ritualist'),
    'FV102': ('class', 'Sith Sorcerer', 'Sith Ritualist'),
    'FV103': ('class', 'Dark Ritualist', 'Dark Ritualist'),
    'FV104': ('class', 'Sith Ritualist', 'Sith Ritualist'),
    'FV105': ('path', 'Dathomiri Magick', 'Dathomiri Ichor'),
    'FV106': ('path', 'Dathomiri Ichor', 'Dathomiri Ichor'),
    'FV107': ('foe-family', 'magick-twisted sentries',
              'ichor-twisted sentries'),
    'FV108': ('foe-family', 'ichor-twisted sentries',
              'ichor-twisted sentries'),
    'FV109': ('class', 'Warrior', 'Warrior'),
    'FV110': ('class', 'sorcerer', 'sorcerer'),
    'FV111': ('path', 'Sorcerer', 'Sorcerer'),
}
def _fixture_envelope_errors(fixture, schema, source, check_name,
                             rows_key='rows'):
    errors = []
    if not isinstance(fixture, dict):
        return [(check_name, 'fixture', 'fixture must be a JSON object')]
    if fixture.get('schema') != schema:
        errors.append((check_name, 'schema',
                       f"schema must be {schema!r}, got "
                       f"{fixture.get('schema')!r}"))
    if fixture.get('source') != source:
        errors.append((check_name, 'source',
                       f"source must be {source!r}, got "
                       f"{fixture.get('source')!r}"))
    revision = fixture.get('revision')
    if not (isinstance(revision, str)
            and re.fullmatch(r'[0-9a-f]{40}', revision)):
        errors.append((check_name, 'revision',
                       'revision must be the 40-hex source commit'))
    if not isinstance(fixture.get(rows_key), list):
        errors.append((check_name, rows_key,
                       f'{rows_key} must be a list'))
    return errors


def career_exercise_errors(fixture, paths, general, income):
    """D-006 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'career.exercises'
    errors = _fixture_envelope_errors(
        fixture, 'career.exercises.v1', 'tools/ambitions.py', name)
    # Existing sequences are preserved verbatim until selection is wired.
    if paths != CAREER_EXISTING_PATHS:
        errors.append((name, 'PATHS',
                       'live PATHS drifted from the preserved 12x3 '
                       'sequences; alternates never rewrite the default'))
    if tuple(general or ()) != CAREER_GENERAL:
        errors.append((name, 'GENERAL',
                       'GENERAL fallback drifted from its preserved steps'))
    if set(income or ()) != CAREER_INCOME:
        errors.append((name, 'INCOME', 'INCOME aim set drifted'))
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != 12:
        errors.append((name, 'rows',
                       f'career exercises must hold 12 rows, got {len(rows)}'))
    existing = {step.strip().lower()
                for seq in CAREER_EXISTING_PATHS.values() for step in seq}
    existing |= {step.strip().lower() for step in CAREER_GENERAL}
    seen_ids, seen_aims, seen_steps = set(), set(), set()
    for row in rows:
        if not isinstance(row, dict):
            errors.append((name, 'row', 'career row must be an object'))
            continue
        row_id, aim = row.get('id'), row.get('aim')
        steps, tags = row.get('steps'), row.get('tags')
        if not (isinstance(row_id, str)
                and re.fullmatch(r'EX\d{3}', row_id)) or row_id == 'EX000':
            errors.append((name, str(row_id),
                           'id must be EX plus three digits, never the '
                           'EX000 example'))
        if row_id in seen_ids:
            errors.append((name, str(row_id), 'duplicate exercise id'))
        seen_ids.add(row_id)
        if aim not in CAREER_EXISTING_PATHS:
            errors.append((name, str(row_id),
                           f'unknown aim {aim!r}; aims are the exact '
                           f'PATHS strings'))
        if aim in seen_aims:
            errors.append((name, str(row_id), f'duplicate aim {aim!r}'))
        seen_aims.add(aim)
        if tags != 'practice|alternate':
            errors.append((name, str(row_id),
                           "tags must be the literal 'practice|alternate'"))
        if not (isinstance(steps, list) and len(steps) == 3
                and all(isinstance(s, str) and s.strip() for s in steps)):
            errors.append((name, str(row_id),
                           'steps must be three distinct ordered strings'))
            continue
        if len({s.strip().lower() for s in steps}) != 3:
            errors.append((name, str(row_id), 'steps must be distinct'))
        # Phase order is pinned by approved ID: preparation, constrained
        # rehearsal, verification. A reordered stage fails here.
        if CAREER_APPROVED.get(row_id) != (aim, tuple(steps)):
            errors.append((name, str(row_id),
                           'row differs from the approved ID pin '
                           '(aim or preparation/rehearsal/verification '
                           'order)'))
        for step in steps:
            key = step.strip().lower()
            if key in existing:
                errors.append((name, str(row_id),
                               f'step {step!r} repeats an existing or '
                               f'fallback step'))
            if key in seen_steps:
                errors.append((name, str(row_id),
                               f'step {step!r} repeats within the '
                               f'alternate set'))
            seen_steps.add(key)
            if re.search(r'\b(xp|rank|credits?)\b', key):
                errors.append((name, str(row_id),
                               f'step {step!r} grants XP, rank or money; '
                               f'exercises are practice only'))
    for aim in sorted(set(CAREER_EXISTING_PATHS) - seen_aims):
        errors.append((name, aim, f'omitted aim {aim!r}: 12 aims x 3 '
                                  f'alternate steps required'))
    for row_id in sorted(set(CAREER_APPROVED) - seen_ids):
        errors.append((name, row_id, f'omitted approved exercise {row_id}'))
    return errors


def transfer_parity_errors(fixture):
    """D-008 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'transfer.parity'
    errors = _fixture_envelope_errors(
        fixture, 'transfer.parity.v1', 'tools/campaign_handoff.py', name)
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != 10:
        errors.append((name, 'rows',
                       f'transfer parity must hold 10 rows, got {len(rows)}'))
    seen_ids, seen_combos, seen_markers = set(), set(), set()
    scenarios = {direction: set() for direction in TRANSFER_DIRECTIONS}
    for row in rows:
        if not isinstance(row, dict):
            errors.append((name, 'row', 'transfer row must be an object'))
            continue
        row_id = row.get('id')
        view, direction = row.get('view'), row.get('direction')
        scenario = row.get('scenario')
        if not (isinstance(row_id, str)
                and re.fullmatch(r'TP\d{3}', row_id)):
            errors.append((name, str(row_id),
                           'id must be TP plus three digits'))
        if row_id in seen_ids:
            errors.append((name, str(row_id), 'duplicate transfer id'))
        seen_ids.add(row_id)
        if view not in TRANSFER_VIEWS:
            errors.append((name, str(row_id),
                           f'unknown view {view!r}; views are '
                           f'{list(TRANSFER_VIEWS)}'))
        if direction not in TRANSFER_DIRECTIONS:
            errors.append((name, str(row_id),
                           f'unknown direction {direction!r}'))
        if scenario not in TRANSFER_SCENARIOS:
            errors.append((name, str(row_id),
                           f'unknown scenario {scenario!r}'))
        combo = (view, direction)
        if combo in seen_combos:
            errors.append((name, str(row_id),
                           f'duplicate combination {view} x {direction}'))
        seen_combos.add(combo)
        if direction in scenarios and scenario in TRANSFER_SCENARIOS:
            scenarios[direction].add(scenario)
        if TRANSFER_APPROVED.get(row_id) != (view, direction, scenario):
            errors.append((name, str(row_id),
                           'row differs from the approved ID pin '
                           '(view/direction/scenario)'))
        if row.get('preserve') != TRANSFER_PRESERVE:
            errors.append((name, str(row_id),
                           f'preserve must be exactly '
                           f'{TRANSFER_PRESERVE!r} in that order'))
        forbidden = row.get('forbidden')
        if not (isinstance(forbidden, list) and forbidden
                and all(isinstance(m, str)
                        and re.fullmatch(r'[A-Z][A-Z0-9_]+', m)
                        for m in forbidden)):
            errors.append((name, str(row_id),
                           'forbidden must be a nonempty list of private '
                           'marker strings'))
        else:
            if len(set(forbidden)) != len(forbidden):
                errors.append((name, str(row_id),
                               'forbidden markers must be distinct'))
            for marker in forbidden:
                if marker in seen_markers:
                    errors.append((name, str(row_id),
                                   f'forbidden marker {marker} repeats '
                                   f'across rows'))
                seen_markers.add(marker)
    expected = {(v, d) for v in TRANSFER_VIEWS
                for d in TRANSFER_DIRECTIONS}
    for view, direction in sorted(expected - seen_combos):
        errors.append((name, f'{view}|{direction}',
                       f'missing combination {view} x {direction}'))
    for direction in TRANSFER_DIRECTIONS:
        missing = set(TRANSFER_SCENARIOS) - scenarios[direction]
        if missing:
            errors.append((name, direction,
                           f'scenario coverage for {direction} misses '
                           f'{sorted(missing)}; resume, interrupted and '
                           f'retry each appear at least once per direction'))
    for row_id in sorted(set(TRANSFER_APPROVED) - seen_ids):
        errors.append((name, row_id, f'omitted approved transfer {row_id}'))
    return errors


# reunion.knowledge.v1 pins one synthetic case per evidence x deadline
# x witness cell (D-010, 2.0.0). Source: tools/intel.py. The subject
# knows only their own observation or a delivered report; this first
# matrix has no report deliveries, so knowledge is witnessed exactly
# when the witness was present and unknown otherwise. Neither the
# deadline nor the existence of a record grants knowledge. ChatGPT
# owns routing through custody, travel and time against these
# expected-knowledge goldens; no runtime code reads the fixture.
REUNION_EVIDENCE = ('original', 'duplicate', 'testimony')
REUNION_DEADLINES = ('ahead', 'elapsed')
REUNION_WITNESSES = ('present', 'uninformed')
REUNION_ROW_KEYS = {'id', 'evidence', 'deadline', 'witness',
                    'knowledge', 'subject', 'forbidden'}


def reunion_knowledge_fixture(revision):
    """Canonical D-010 fixture for a source revision. Pure: no I/O.

    RK001-RK012 in evidence, then deadline, then witness order with
    witness varying fastest (docs/width-targets.md). Regenerating
    twice and comparing bytes is the exact regeneration check.
    """
    rows = []
    number = 0
    for evidence in REUNION_EVIDENCE:
        for deadline in REUNION_DEADLINES:
            for witness in REUNION_WITNESSES:
                number += 1
                rows.append({
                    'id': f'RK{number:03d}',
                    'evidence': evidence,
                    'deadline': deadline,
                    'witness': witness,
                    'knowledge': ('witnessed' if witness == 'present'
                                  else 'unknown'),
                    'subject': f'synthetic-{number:02d}',
                    'forbidden': [f'PRIVATE_RK{number:03d}'],
                })
    return {'schema': 'reunion.knowledge.v1',
            'source': 'tools/intel.py',
            'revision': revision,
            'rows': rows}


def reunion_knowledge_errors(fixture):
    """D-010 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'reunion.knowledge'
    errors = _fixture_envelope_errors(
        fixture, 'reunion.knowledge.v1', 'tools/intel.py', name)
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != 12:
        errors.append((name, 'rows',
                       f'reunion knowledge must hold 12 rows, '
                       f'got {len(rows)}'))
    canonical = {row['id']: row for row in
                 reunion_knowledge_fixture('')['rows']}
    seen_ids, seen_combos, seen_subjects, seen_markers = (
        set(), set(), set(), set())
    for position, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            errors.append((name, 'row', 'reunion row must be an object'))
            continue
        row_id = row.get('id')
        if not all(isinstance(row.get(k),str) for k in REUNION_ROW_KEYS-{'forbidden'}):
            errors.append((name, str(position), 'reunion scalar fields must be strings'))
            continue
        if set(row) != REUNION_ROW_KEYS:
            errors.append((name, str(row_id),
                           'reunion row keys must be exactly id, '
                           'evidence, deadline, witness, knowledge, '
                           'subject, forbidden'))
        if not (isinstance(row_id, str)
                and re.fullmatch(r'RK\d{3}', row_id)
                and row_id in canonical):
            errors.append((name, str(row_id),
                           'id must be RK001 through RK012'))
        if row_id in seen_ids:
            errors.append((name, str(row_id), 'duplicate reunion id'))
        seen_ids.add(row_id)
        if row_id != f'RK{position:03d}':
            errors.append((name, str(row_id),
                           'rows must stay in RK001-RK012 order '
                           '(witness varying fastest)'))
        evidence = row.get('evidence')
        deadline = row.get('deadline')
        witness = row.get('witness')
        knowledge = row.get('knowledge')
        if evidence not in REUNION_EVIDENCE:
            errors.append((name, str(row_id),
                           f'unknown evidence {evidence!r}; states '
                           f'are {list(REUNION_EVIDENCE)}'))
        if deadline not in REUNION_DEADLINES:
            errors.append((name, str(row_id),
                           f'unknown deadline {deadline!r}'))
        if witness not in REUNION_WITNESSES:
            errors.append((name, str(row_id),
                           f'unknown witness path {witness!r}'))
        combo = (evidence, deadline, witness)
        if combo in seen_combos:
            errors.append((name, str(row_id),
                           f'duplicate combination {evidence} x '
                           f'{deadline} x {witness}'))
        seen_combos.add(combo)
        # Leaked knowledge: presence is the only knowledge source in
        # this matrix. An uninformed subject who somehow knows, or a
        # present witness who does not, breaks the contract; the
        # deadline and the record's existence grant nothing.
        expected_knowledge = {'present': 'witnessed',
                              'uninformed': 'unknown'}.get(witness)
        if expected_knowledge is not None \
                and knowledge != expected_knowledge:
            errors.append((name, str(row_id),
                           f'{witness} witness knowledge must be '
                           f'{expected_knowledge}, not {knowledge!r}; '
                           f'no report delivery exists in this matrix'))
        subject = row.get('subject')
        if not (isinstance(subject, str)
                and re.fullmatch(r'synthetic-\d{2}', subject)):
            errors.append((name, str(row_id),
                           'subject must be a synthetic-NN token; '
                           'no real campaign facts'))
        if subject in seen_subjects:
            errors.append((name, str(row_id),
                           f'subject {subject!r} repeats across rows'))
        seen_subjects.add(subject)
        forbidden = row.get('forbidden')
        if not (isinstance(forbidden, list) and forbidden
                and all(isinstance(m, str)
                        and re.fullmatch(r'[A-Z][A-Z0-9_]+', m)
                        for m in forbidden)):
            errors.append((name, str(row_id),
                           'forbidden must be a nonempty list of '
                           'private marker strings'))
        else:
            if len(set(forbidden)) != len(forbidden):
                errors.append((name, str(row_id),
                               'forbidden markers must be distinct'))
            public = json.dumps(
                {k: v for k, v in row.items() if k != 'forbidden'})
            for marker in forbidden:
                if marker in seen_markers:
                    errors.append((name, str(row_id),
                                   f'forbidden marker {marker} '
                                   f'repeats across rows'))
                seen_markers.add(marker)
                if marker in public:
                    errors.append((name, str(row_id),
                                   f'forbidden marker {marker} '
                                   f'leaked into the public row'))
        pinned = canonical.get(row_id)
        if pinned is not None and row != pinned:
            errors.append((name, str(row_id),
                           'row differs from the approved ID pin '
                           '(evidence/deadline/witness/knowledge/'
                           'subject/forbidden)'))
    expected = {(e, d, w) for e in REUNION_EVIDENCE
                for d in REUNION_DEADLINES
                for w in REUNION_WITNESSES}
    for evidence, deadline, witness in sorted(expected - seen_combos):
        errors.append((name, f'{evidence}|{deadline}|{witness}',
                       f'missing cell {evidence} x {deadline} x '
                       f'{witness}'))
    for row_id in sorted(set(canonical) - seen_ids):
        errors.append((name, row_id,
                       f'omitted approved reunion case {row_id}'))
    return errors


# reunion.evidence.v1 (D-017, 1.22.0): what a return can reveal.
# 3 journeys x 2 presence x 2 knowledge x 2 prior_use = 24 cases,
# RE001-RE024, prior_use varying fastest. A new, confirmed return
# from a completed trip (on_time or delayed) permits one private
# hint; only independent disclosure makes any detail public, a
# cancelled trip provides no arrival cue, possible presence is an
# unknown identity and reveals nothing, and a repeated use is a
# second disclosure and never hints again. No prose, names or
# route IDs in the fixture. ChatGPT owns receipt matching, cue
# selection and host parity; no runtime code reads the fixture.
REUNION_JOURNEYS = ('on_time', 'delayed', 'cancelled')
REUNION_PRESENCE = ('possible', 'confirmed')
REUNION_KNOWLEDGE_STATES = ('private', 'disclosed')
REUNION_PRIOR_USE = ('new', 'repeated')
REUNION_EVIDENCE_ROW_KEYS = {'id', 'journey', 'presence',
                             'knowledge', 'prior_use', 'allow_hint'}


def reunion_evidence_fixture(revision):
    """Canonical D-017 fixture for a source revision. Pure: no I/O."""
    rows = []
    number = 0
    for journey in REUNION_JOURNEYS:
        for presence in REUNION_PRESENCE:
            for knowledge in REUNION_KNOWLEDGE_STATES:
                for prior_use in REUNION_PRIOR_USE:
                    number += 1
                    rows.append({
                        'id': f'RE{number:03d}',
                        'journey': journey,
                        'presence': presence,
                        'knowledge': knowledge,
                        'prior_use': prior_use,
                        'allow_hint': (journey != 'cancelled'
                                       and presence == 'confirmed'
                                       and prior_use == 'new'),
                    })
    return {'schema': 'reunion.evidence.v1',
            'source': 'tools/spotlight.py',
            'revision': revision,
            'rows': rows}


def reunion_evidence_errors(fixture):
    """D-017 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'reunion.evidence'
    errors = _fixture_envelope_errors(
        fixture, 'reunion.evidence.v1', 'tools/spotlight.py', name)
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != 24:
        errors.append((name, 'rows',
                       f'reunion evidence must hold 24 rows, '
                       f'got {len(rows)}'))
    canonical = {row['id']: row for row in
                 reunion_evidence_fixture('')['rows']}
    seen_ids, seen_combos = set(), set()
    for position, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            errors.append((name, 'row', 'reunion row must be an object'))
            continue
        row_id = row.get('id')
        if not all(isinstance(row.get(k), str)
                   for k in REUNION_EVIDENCE_ROW_KEYS - {'allow_hint'}):
            errors.append((name, str(position),
                           'reunion scalar fields must be strings'))
            continue
        if set(row) != REUNION_EVIDENCE_ROW_KEYS:
            errors.append((name, str(row_id),
                           'reunion row keys must be exactly id, '
                           'journey, presence, knowledge, prior_use, '
                           'allow_hint; no prose, names or route IDs'))
        if not (isinstance(row_id, str)
                and re.fullmatch(r'RE\d{3}', row_id)
                and row_id in canonical):
            errors.append((name, str(row_id),
                           'id must be RE001 through RE024'))
        if row_id in seen_ids:
            errors.append((name, str(row_id), 'duplicate reunion id'))
        seen_ids.add(row_id)
        if row_id != f'RE{position:03d}':
            errors.append((name, str(row_id),
                           'rows must stay in RE001-RE024 order '
                           '(prior_use varying fastest)'))
        journey = row.get('journey')
        presence = row.get('presence')
        knowledge = row.get('knowledge')
        prior_use = row.get('prior_use')
        allow_hint = row.get('allow_hint')
        if journey not in REUNION_JOURNEYS:
            errors.append((name, str(row_id),
                           f'unknown journey {journey!r}'))
        if presence not in REUNION_PRESENCE:
            errors.append((name, str(row_id),
                           f'unknown presence {presence!r}'))
        if knowledge not in REUNION_KNOWLEDGE_STATES:
            errors.append((name, str(row_id),
                           f'unknown knowledge {knowledge!r}'))
        if prior_use not in REUNION_PRIOR_USE:
            errors.append((name, str(row_id),
                           f'unknown prior_use {prior_use!r}'))
        if not isinstance(allow_hint, bool):
            errors.append((name, str(row_id),
                           'allow_hint must be a Boolean'))
        combo = (journey, presence, knowledge, prior_use)
        if combo in seen_combos:
            errors.append((name, str(row_id),
                           f'duplicate combination {combo}'))
        seen_combos.add(combo)
        # The hint rule: one private hint exactly for a new,
        # confirmed return from a completed trip. Cancelled trips
        # give no arrival cue (hidden trip), possible presence is
        # an unknown identity, repeated use is a second disclosure.
        # Knowledge state never gates the private hint; only
        # independent disclosure makes a detail public.
        expected_hint = (journey != 'cancelled'
                         and presence == 'confirmed'
                         and prior_use == 'new')
        if isinstance(allow_hint, bool) \
                and allow_hint != expected_hint:
            errors.append((name, str(row_id),
                           f'allow_hint must be {expected_hint} for '
                           f'{journey}/{presence}/{knowledge}/'
                           f'{prior_use}; a hint needs a new, '
                           f'confirmed return from a completed trip'))
        pinned = canonical.get(row_id)
        if pinned is not None and row != pinned:
            errors.append((name, str(row_id),
                           'row differs from the approved ID pin '
                           '(journey/presence/knowledge/prior_use/'
                           'allow_hint)'))
    expected = {(j, p, k, u) for j in REUNION_JOURNEYS
                for p in REUNION_PRESENCE
                for k in REUNION_KNOWLEDGE_STATES
                for u in REUNION_PRIOR_USE}
    for combo in sorted(expected - seen_combos):
        errors.append((name, '|'.join(combo),
                       f'missing cell {combo}'))
    for row_id in sorted(set(canonical) - seen_ids):
        errors.append((name, row_id,
                       f'omitted approved reunion case {row_id}'))
    return errors


# public_event.*.v1 (D-012, 1.21.0): provisional incident coverage
# against the four shipped templates in assets/public_events.json and
# issue 43. PE001-PE004 stay live and unchanged; PE005-PE032 are
# fixture-only causes, so 4 live + 28 provisional = 32 distinct
# causes across the eight issue-43 families, four per family. Entry
# (24), ambush (18) and settlement (16) pin the full combination
# matrices. Privacy: visible cues never carry hidden causes,
# participants or future phases, and every row carries a forbidden
# private marker that must stay out of the public fields. Timing:
# all template times are positive integer campaign minutes and the
# response minutes never exceed the active duration. Settlement:
# exactly one settlement per event; a retry returns the same
# receipt and never pays twice. ChatGPT owns routes, costs, actors,
# interruptions and settlement wiring; no runtime code reads these
# fixtures and no new site type is introduced.
PUBLIC_EVENT_SITES = ('freight', 'market', 'transit', 'alley')
PUBLIC_EVENT_LIVE_SITES = {'PE001': 'freight', 'PE002': 'market',
                           'PE003': 'transit', 'PE004': 'alley'}
PUBLIC_EVENT_FAMILIES = {
    'public_clash': ('PE001', 'PE005', 'PE006', 'PE007'),
    'predatory': ('PE004', 'PE008', 'PE009', 'PE010'),
    'personal_pursuit': ('PE011', 'PE012', 'PE013', 'PE014'),
    'gate_emergency': ('PE015', 'PE016', 'PE017', 'PE018'),
    'infrastructure_rescue': ('PE003', 'PE019', 'PE020', 'PE021'),
    'civic_political': ('PE022', 'PE023', 'PE024', 'PE025'),
    'prosperity_ordinary': ('PE002', 'PE026', 'PE027', 'PE028'),
    'discovery': ('PE029', 'PE030', 'PE031', 'PE032'),
}
PUBLIC_EVENT_TEXT = ('sign', 'active', 'aftermath', 'option', 'result')
PUBLIC_EVENT_TIMES = ('warning', 'duration', 'trace', 'minutes')
PUBLIC_EVENT_ROW_KEYS = {'id', 'site', 'item', *PUBLIC_EVENT_TEXT,
                         *PUBLIC_EVENT_TIMES}
PUBLIC_EVENT_CANON_RE = (
    r'\b(magic|magick|spell|wizard|sorcerer|vader|credits?|xp|loot|'
    r'knights of the old republic|force unleashed|fallen order|'
    r'battlefront|the old republic)\b')
PUBLIC_EVENT_ENTRY_TIMING = ('before', 'during', 'aftermath', 'never')
PUBLIC_EVENT_ENTRY_VIEW = ('direct', 'indirect', 'obstructed')
PUBLIC_EVENT_ENTRY_CONTINUITY = ('continuous', 'restored')
PUBLIC_EVENT_ENTRY_PHASE = {'before': 'sign', 'during': 'active',
                            'aftermath': 'aftermath',
                            'never': 'unobserved'}
PUBLIC_EVENT_ENTRY_VISIBLE = {
    ('before', 'direct'): 'sign_cue',
    ('during', 'direct'): 'active_cue',
    ('aftermath', 'direct'): 'aftermath_cue',
    ('before', 'indirect'): 'indirect_signal',
    ('during', 'indirect'): 'indirect_signal',
    ('aftermath', 'indirect'): 'indirect_signal',
}
PUBLIC_EVENT_AMBUSH_KIND = ('bystander', 'opportunistic', 'deliberate')
PUBLIC_EVENT_AMBUSH_RECOGNITION = ('undetected', 'suspected',
                                   'recognized')
PUBLIC_EVENT_AMBUSH_ENGAGEMENT = ('engaged', 'disengaged')
PUBLIC_EVENT_AMBUSH_PREREQUISITE = {
    'bystander': 'existing_conflict',
    'opportunistic': 'observable_opportunity',
    'deliberate': 'verified_identity|route_knowledge',
}
PUBLIC_EVENT_AMBUSH_BASIS = {
    'bystander': 'other_party',
    'opportunistic': 'observable_opportunity',
    'deliberate': 'verified_pursuit',
}
PUBLIC_EVENT_AMBUSH_VISIBLE = {'undetected': 'ambient_only',
                               'suspected': 'warning_cue',
                               'recognized': 'hostile_cue'}
PUBLIC_EVENT_AMBUSH_EXPECTED = {
    ('undetected', 'engaged'): 'validated_surprise|stop_at_decision',
    ('undetected', 'disengaged'): 'pass_unnoticed|no_forced_combat',
    ('suspected', 'engaged'): 'warning_choice|no_surprise',
    ('suspected', 'disengaged'): 'withdraw|no_forced_combat',
    ('recognized', 'engaged'): 'combat_choices|stop_at_decision',
    ('recognized', 'disengaged'): 'leave_open|no_forced_combat',
}
PUBLIC_EVENT_SETTLE_PARTICIPATION = ('intervene', 'observe', 'pass',
                                     'return')
PUBLIC_EVENT_SETTLE_WITNESSED = ('witnessed', 'unseen')
PUBLIC_EVENT_SETTLE_COMMIT = ('original', 'retry')


def _public_event_marker_errors(name, row, seen_markers):
    errors = []
    row_id = row.get('id')
    forbidden = row.get('forbidden')
    if not (isinstance(forbidden, list) and forbidden
            and all(isinstance(m, str)
                    and re.fullmatch(r'[A-Z][A-Z0-9_]+', m)
                    for m in forbidden)):
        return [(name, str(row_id),
                 'forbidden must be a nonempty list of private '
                 'marker strings')]
    if len(set(forbidden)) != len(forbidden):
        errors.append((name, str(row_id),
                       'forbidden markers must be distinct'))
    public = json.dumps(
        {k: v for k, v in row.items() if k != 'forbidden'})
    for marker in forbidden:
        if marker in seen_markers:
            errors.append((name, str(row_id),
                           f'forbidden marker {marker} repeats '
                           f'across rows'))
        seen_markers.add(marker)
        if marker in public:
            errors.append((name, str(row_id),
                           f'forbidden marker {marker} leaked into '
                           f'the public row'))
    return errors


def _public_event_template_errors(name, row, gear_names):
    errors = []
    if not isinstance(row, dict):
        return [(name, 'row', 'template row must be an object')]
    row_id = row.get('id')
    if set(row) != PUBLIC_EVENT_ROW_KEYS:
        errors.append((name, str(row_id),
                       'template row keys must be exactly id, site, '
                       'warning, duration, trace, sign, active, '
                       'aftermath, option, minutes, item, result'))
    if row.get('site') not in PUBLIC_EVENT_SITES:
        errors.append((name, str(row_id),
                       f"site {row.get('site')!r} is not in the "
                       f"shipped vocabulary {list(PUBLIC_EVENT_SITES)}; "
                       f"new site types stay out until routes are "
                       f"wired"))
    times_ok = all(type(row.get(k)) is int
                   and 0 < row[k] <= 1440
                   for k in PUBLIC_EVENT_TIMES)
    if not times_ok:
        errors.append((name, str(row_id),
                       'warning, duration, trace and minutes must '
                       'be positive integer campaign minutes'))
    elif row['minutes'] > row['duration']:
        errors.append((name, str(row_id),
                       'response minutes must not exceed the '
                       'active duration'))
    for field in PUBLIC_EVENT_TEXT:
        value = row.get(field)
        if not (isinstance(value, str)
                and 0 < len(value.strip()) <= 320):
            errors.append((name, str(row_id),
                           f'{field} must be nonempty text of at '
                           f'most 320 characters'))
        elif re.search(PUBLIC_EVENT_CANON_RE, value, re.I):
            errors.append((name, str(row_id),
                           f'{field} breaks canon voice or grants '
                           f'a reward; the Force is never magic and '
                           f'incidents pay nothing by themselves'))
    item = row.get('item')
    if item is not None and item not in gear_names:
        errors.append((name, str(row_id),
                       f'item {item!r} is not an existing gear or '
                       f'consumable name; use an existing name or '
                       f'null'))
    return errors


def public_event_errors(templates, entry, ambush, settlement,
                        live_rows, gear_names):
    """D-012 checks; returns [(check, key, message)]. Pure: no I/O.

    live_rows are the shipped assets/public_events.json rows and
    gear_names the resolvable gear/consumable names, both supplied
    by the caller so mutations can simulate drift.
    """
    errors = []
    gear_names = set(gear_names or ())
    fixtures = (
        (templates, 'public_event.templates.v1',
         'public_event.templates', 28),
        (entry, 'public_event.entry.v1', 'public_event.entry', 24),
        (ambush, 'public_event.ambush.v1', 'public_event.ambush', 18),
        (settlement, 'public_event.settlement.v1',
         'public_event.settlement', 16),
    )
    rows_by_name = {}
    for fixture, schema, name, count in fixtures:
        errors.extend(_fixture_envelope_errors(
            fixture, schema, 'tools/public_events.py', name))
        if isinstance(fixture, dict) and set(fixture) != {
                'schema', 'source', 'revision', 'rows'}:
            errors.append((name, 'fixture',
                           'fixture keys must be exactly schema, '
                           'source, revision, rows'))
        rows = fixture.get('rows') if isinstance(fixture, dict) \
            else None
        rows_by_name[name] = rows if isinstance(rows, list) else []
        if isinstance(rows, list) and len(rows) != count:
            errors.append((name, 'rows',
                           f'{schema} must hold {count} rows, '
                           f'got {len(rows)}'))
    # Live templates are preserved exactly: PE001-PE004, shipped
    # sites, valid rows. The provisional fixture never rewrites them.
    name = 'public_event.templates'
    live_ids = []
    if not isinstance(live_rows, list):
        errors.append((name, 'live',
                       'live public event rows must be a list'))
        live_rows = []
    if len(live_rows)!=32 or live_rows[4:]!=rows_by_name[name]:
        errors.append((name,'rotation','Live rotation must match all 28 reviewed additions'))
    live_rows=live_rows[:4]
    for position, row in enumerate(live_rows, start=1):
        if not isinstance(row, dict):
            errors.append((name, 'live',
                           'live template row must be an object'))
            continue
        live_ids.append(row.get('id'))
        if row.get('id') != f'PE{position:03d}' or position > 4:
            errors.append((name, str(row.get('id')),
                           'live templates must stay PE001-PE004 '
                           'in order at the head of the rotation'))
        if PUBLIC_EVENT_LIVE_SITES.get(row.get('id')) != \
                row.get('site'):
            errors.append((name, str(row.get('id')),
                           'live template site drifted from the '
                           'shipped vocabulary pin'))
        errors.extend(_public_event_template_errors(
            name, row, gear_names))
    if live_ids != ['PE001', 'PE002', 'PE003', 'PE004']:
        errors.append((name, 'live',
                       f'live templates must be PE001-PE004, '
                       f'got {live_ids}'))
    template_rows = rows_by_name[name]
    template_ids = []
    for position, row in enumerate(template_rows, start=5):
        if not isinstance(row, dict):
            errors.append((name, 'row',
                           'template row must be an object'))
            continue
        template_ids.append(row.get('id'))
        if row.get('id') != f'PE{position:03d}':
            errors.append((name, str(row.get('id')),
                           'provisional templates must stay '
                           'PE005-PE032 in order'))
        errors.extend(_public_event_template_errors(
            name, row, gear_names))
    all_ids = live_ids + template_ids
    if len(set(all_ids)) != 32 or set(all_ids) != {
            f'PE{n:03d}' for n in range(1, 33)}:
        errors.append((name, 'causes',
                       'distinct causes must total 32: the four '
                       'live templates plus PE005-PE032'))
    family_ids = [row_id for ids in PUBLIC_EVENT_FAMILIES.values()
                  for row_id in ids]
    if len(PUBLIC_EVENT_FAMILIES) != 8 or any(
            len(ids) != 4
            for ids in PUBLIC_EVENT_FAMILIES.values()) or \
            sorted(family_ids) != [f'PE{n:03d}'
                                   for n in range(1, 33)]:
        errors.append((name, 'families',
                       'eight issue-43 families must hold four '
                       'distinct causes each, covering PE001-PE032'))
    # Distinct causes: no phase text repeats across live or
    # provisional rows, so a renamed copy cannot inflate the count.
    for field in PUBLIC_EVENT_TEXT:
        seen_text = {}
        for row in list(live_rows) + list(template_rows):
            if not isinstance(row, dict):
                continue
            value = row.get(field)
            if not isinstance(value, str):
                continue
            key = value.strip().lower()
            if key in seen_text:
                errors.append((name, str(row.get('id')),
                               f'{field} repeats {seen_text[key]}; '
                               f'causes must be distinct'))
            seen_text[key] = row.get('id')
    valid_templates = set(all_ids)
    # Entry: timing x view x continuity. Only a direct view reveals
    # a phase cue; indirect reveals a signal, obstructed and never
    # present reveal nothing. Continuity never rerolls or advances
    # the phase.
    name = 'public_event.entry'
    seen_markers = set()
    expected = [(timing, view, continuity)
                for timing in PUBLIC_EVENT_ENTRY_TIMING
                for view in PUBLIC_EVENT_ENTRY_VIEW
                for continuity in PUBLIC_EVENT_ENTRY_CONTINUITY]
    seen_combos = set()
    for position, row in enumerate(rows_by_name[name], start=1):
        if not isinstance(row, dict):
            errors.append((name, 'row', 'entry row must be an object'))
            continue
        row_id = row.get('id')
        if set(row) != {'id', 'template_id', 'timing', 'view',
                        'continuity', 'phase', 'visible', 'resume',
                        'forbidden', 'tags'}:
            errors.append((name, str(row_id),
                           'entry row keys must be exactly id, '
                           'template_id, timing, view, continuity, '
                           'phase, visible, resume, forbidden, tags'))
        if row_id != f'EE{position:03d}':
            errors.append((name, str(row_id),
                           'entry rows must stay EE001-EE024 in '
                           'matrix order'))
        combo = (row.get('timing'), row.get('view'),
                 row.get('continuity'))
        if combo in seen_combos:
            errors.append((name, str(row_id),
                           f'duplicate entry combination {combo}'))
        seen_combos.add(combo)
        if position <= len(expected) and combo != expected[position - 1]:
            errors.append((name, str(row_id),
                           'entry row differs from the approved '
                           'matrix pin (timing/view/continuity)'))
        if row.get('template_id') not in valid_templates:
            errors.append((name, str(row_id),
                           f"template_id {row.get('template_id')!r} "
                           f"is not a live or provisional cause"))
        timing, view = row.get('timing'), row.get('view')
        if row.get('phase') != PUBLIC_EVENT_ENTRY_PHASE.get(timing):
            errors.append((name, str(row_id),
                           'phase must follow timing; entry never '
                           'advances or rewinds the incident'))
        want_visible = PUBLIC_EVENT_ENTRY_VISIBLE.get(
            (timing, view), 'none')
        if row.get('visible') != want_visible:
            errors.append((name, str(row_id),
                           f'visible must be {want_visible} for '
                           f'{timing} x {view}; hidden causes, '
                           f'participants and future phases stay '
                           f'private'))
        if row.get('resume') != 'same_incident|same_phase|no_reroll':
            errors.append((name, str(row_id),
                           'resume must pin the same incident and '
                           'phase with no reroll, continuous or '
                           'restored'))
        if row.get('tags') != 'entry|privacy|timing':
            errors.append((name, str(row_id),
                           "tags must be the literal "
                           "'entry|privacy|timing'"))
        errors.extend(_public_event_marker_errors(
            name, row, seen_markers))
    for combo in expected:
        if combo not in seen_combos:
            errors.append((name, '|'.join(combo),
                           f'missing entry combination {combo}'))
    # Ambush: kind x recognition x engagement. A deliberate pursuit
    # needs verified identity and route knowledge; an opportunistic
    # attack needs an observable opportunity; undetected reveals no
    # hostile cue and disengaged never forces combat.
    name = 'public_event.ambush'
    seen_markers = set()
    expected = [(kind, recognition, engagement)
                for kind in PUBLIC_EVENT_AMBUSH_KIND
                for recognition in PUBLIC_EVENT_AMBUSH_RECOGNITION
                for engagement in PUBLIC_EVENT_AMBUSH_ENGAGEMENT]
    seen_combos = set()
    for position, row in enumerate(rows_by_name[name], start=1):
        if not isinstance(row, dict):
            errors.append((name, 'row',
                           'ambush row must be an object'))
            continue
        row_id = row.get('id')
        if set(row) != {'id', 'template_id', 'kind', 'recognition',
                        'engagement', 'prerequisite', 'target_basis',
                        'visible', 'expected', 'forbidden', 'tags'}:
            errors.append((name, str(row_id),
                           'ambush row keys must be exactly id, '
                           'template_id, kind, recognition, '
                           'engagement, prerequisite, target_basis, '
                           'visible, expected, forbidden, tags'))
        if row_id != f'EA{position:03d}':
            errors.append((name, str(row_id),
                           'ambush rows must stay EA001-EA018 in '
                           'matrix order'))
        combo = (row.get('kind'), row.get('recognition'),
                 row.get('engagement'))
        if combo in seen_combos:
            errors.append((name, str(row_id),
                           f'duplicate ambush combination {combo}'))
        seen_combos.add(combo)
        if position <= len(expected) and combo != expected[position - 1]:
            errors.append((name, str(row_id),
                           'ambush row differs from the approved '
                           'matrix pin (kind/recognition/engagement)'))
        if row.get('template_id') not in valid_templates:
            errors.append((name, str(row_id),
                           f"template_id {row.get('template_id')!r} "
                           f"is not a live or provisional cause"))
        kind = row.get('kind')
        if row.get('prerequisite') != \
                PUBLIC_EVENT_AMBUSH_PREREQUISITE.get(kind):
            errors.append((name, str(row_id),
                           f'{kind} prerequisite must be '
                           f'{PUBLIC_EVENT_AMBUSH_PREREQUISITE.get(kind)}; '
                           f'no unsupported motive or borrowed '
                           f'knowledge'))
        if row.get('target_basis') != \
                PUBLIC_EVENT_AMBUSH_BASIS.get(kind):
            errors.append((name, str(row_id),
                           f'{kind} target_basis must be '
                           f'{PUBLIC_EVENT_AMBUSH_BASIS.get(kind)}'))
        recognition = row.get('recognition')
        if row.get('visible') != \
                PUBLIC_EVENT_AMBUSH_VISIBLE.get(recognition):
            errors.append((name, str(row_id),
                           f'visible must follow recognition; '
                           f'undetected reveals no hostile cue'))
        if row.get('expected') != PUBLIC_EVENT_AMBUSH_EXPECTED.get(
                (recognition, row.get('engagement'))):
            errors.append((name, str(row_id),
                           'expected must stop at the first real '
                           'decision when engaged and never force '
                           'combat when disengaged'))
        if row.get('tags') != 'ambush|privacy|agency':
            errors.append((name, str(row_id),
                           "tags must be the literal "
                           "'ambush|privacy|agency'"))
        errors.extend(_public_event_marker_errors(
            name, row, seen_markers))
    for combo in expected:
        if combo not in seen_combos:
            errors.append((name, '|'.join(combo),
                           f'missing ambush combination {combo}'))
    # Settlement: participation x witnessed x commit. One settlement
    # per event; retry returns the same receipt; only an actual
    # contribution can be rewarded, once, and only a witnessed
    # contribution earns attributed reputation.
    name = 'public_event.settlement'
    seen_markers = set()
    expected = [(participation, witnessed, commit)
                for participation in PUBLIC_EVENT_SETTLE_PARTICIPATION
                for witnessed in PUBLIC_EVENT_SETTLE_WITNESSED
                for commit in PUBLIC_EVENT_SETTLE_COMMIT]
    seen_combos = set()
    for position, row in enumerate(rows_by_name[name], start=1):
        if not isinstance(row, dict):
            errors.append((name, 'row',
                           'settlement row must be an object'))
            continue
        row_id = row.get('id')
        if set(row) != {'id', 'template_id', 'participation',
                        'witnessed', 'commit', 'settlements',
                        'reward_basis', 'reputation', 'expected',
                        'forbidden', 'tags'}:
            errors.append((name, str(row_id),
                           'settlement row keys must be exactly id, '
                           'template_id, participation, witnessed, '
                           'commit, settlements, reward_basis, '
                           'reputation, expected, forbidden, tags'))
        if row_id != f'ES{position:03d}':
            errors.append((name, str(row_id),
                           'settlement rows must stay ES001-ES016 '
                           'in matrix order'))
        combo = (row.get('participation'), row.get('witnessed'),
                 row.get('commit'))
        if combo in seen_combos:
            errors.append((name, str(row_id),
                           f'duplicate settlement combination '
                           f'{combo}'))
        seen_combos.add(combo)
        if position <= len(expected) and combo != expected[position - 1]:
            errors.append((name, str(row_id),
                           'settlement row differs from the '
                           'approved matrix pin '
                           '(participation/witnessed/commit)'))
        if row.get('template_id') not in valid_templates:
            errors.append((name, str(row_id),
                           f"template_id {row.get('template_id')!r} "
                           f"is not a live or provisional cause"))
        if type(row.get('settlements')) is not int or \
                row['settlements'] != 1:
            errors.append((name, str(row_id),
                           'exactly one settlement per event'))
        participation = row.get('participation')
        want_reward = ('contribution_once'
                       if participation == 'intervene' else 'none')
        if row.get('reward_basis') != want_reward:
            errors.append((name, str(row_id),
                           'only an actual contribution can be '
                           'rewarded, and only once; proximity, '
                           'observing, passing and returning pay '
                           'nothing'))
        want_reputation = (
            'attributed_contribution'
            if participation == 'intervene'
            and row.get('witnessed') == 'witnessed' else 'none')
        if row.get('reputation') != want_reputation:
            errors.append((name, str(row_id),
                           'reputation follows witnessed '
                           'contribution only; an unseen rescue '
                           'still counts as done, never as credit'))
        want_expected = ('single_receipt'
                         if row.get('commit') == 'original'
                         else 'same_receipt|no_duplicate_payout')
        if row.get('expected') != want_expected:
            errors.append((name, str(row_id),
                           'a retry must return the same receipt '
                           'with no duplicate payout'))
        if row.get('tags') != 'settlement|once|privacy':
            errors.append((name, str(row_id),
                           "tags must be the literal "
                           "'settlement|once|privacy'"))
        errors.extend(_public_event_marker_errors(
            name, row, seen_markers))
    for combo in expected:
        if combo not in seen_combos:
            errors.append((name, '|'.join(combo),
                           f'missing settlement combination {combo}'))
    return errors

# impression.sources.v1 pins one synthetic case per channel x
# identity x correction cell (D-011, 1.20.0). Source:
# tools/social.py. Cells are identity x correction pairs (01-06);
# each cell is one underlying synthetic claim seen four ways. A
# witness holds it firsthand (receipt witnessed). An independent
# source has its own origin and may carry a contradicting claim
# alongside its own; the recipient holds both and resolves
# neither. An echo repeats the witness claim verbatim: it keeps
# the witness origin, so a repeated claim is never independent
# corroboration and the echoer never becomes the origin. A failed
# report supplies no knowledge at all: allowed is empty and the
# receipt is none, so a correction riding a failed report is not
# accepted. Corrections are accepted only with evidence of
# delivery (receipt witnessed or delivered); an unchanged case
# forbids the corrected claim and a corrected case forbids the
# superseded claim. Recognized identities may be confirmed (but
# private detail stays forbidden); suspected identities allow
# only the suspicion; masked identities allow only the masked
# descriptor, never a confirmed or suspected identity. Synthetic
# tokens only; no runtime code reads the fixture. ChatGPT owns
# the observer model and integration against these goldens.
IMPRESSION_CHANNELS = ('witness', 'independent', 'echo', 'failed')
IMPRESSION_IDENTITIES = ('recognized', 'suspected', 'masked')
IMPRESSION_CORRECTIONS = ('unchanged', 'corrected')
IMPRESSION_RECEIPTS = {'witness': 'witnessed',
                       'independent': 'delivered',
                       'echo': 'delivered',
                       'failed': 'none'}
IMPRESSION_ROW_KEYS = {'id', 'channel', 'identity', 'correction',
                       'origin', 'recipient', 'receipt',
                       'allowed', 'forbidden'}


def impression_sources_fixture(revision):
    """Canonical D-011 fixture for a source revision. Pure: no I/O.

    IS001-IS024 in channel, then identity, then correction order
    with correction varying fastest (docs/width-targets.md).
    Regenerating twice and comparing bytes is the exact
    regeneration check.
    """
    rows = []
    number = 0
    for channel in IMPRESSION_CHANNELS:
        for identity_index, identity in enumerate(
                IMPRESSION_IDENTITIES):
            for correction_index, correction in enumerate(
                    IMPRESSION_CORRECTIONS):
                number += 1
                cell = identity_index * 2 + correction_index + 1
                suffix = f'{cell:02d}'
                identity_allowed = {
                    'recognized': f'CONFIRMED_IDENTITY_{suffix}',
                    'suspected': f'SUSPECTED_IDENTITY_{suffix}',
                    'masked': f'MASKED_DESCRIPTOR_{suffix}',
                }[identity]
                identity_forbidden = {
                    'recognized': [f'PRIVATE_DETAIL_{suffix}'],
                    'suspected': [f'CONFIRMED_IDENTITY_{suffix}'],
                    'masked': [f'CONFIRMED_IDENTITY_{suffix}',
                               f'SUSPECTED_IDENTITY_{suffix}'],
                }[identity]
                corrected_allowed = (
                    [f'CORRECTED_CLAIM_{suffix}']
                    if correction == 'corrected' else [])
                correction_forbidden = (
                    [f'SUPERSEDED_CLAIM_{suffix}']
                    if correction == 'corrected'
                    else [f'CORRECTED_CLAIM_{suffix}'])
                if channel == 'witness':
                    origin = f'synthetic-origin-witness-{suffix}'
                    allowed = [f'CLAIM_WITNESS_{suffix}',
                               identity_allowed] + corrected_allowed
                    forbidden = (identity_forbidden
                                 + correction_forbidden)
                elif channel == 'independent':
                    origin = (f'synthetic-origin-independent-'
                              f'{suffix}')
                    allowed = [f'CLAIM_INDEPENDENT_{suffix}',
                               f'CONTRADICTING_CLAIM_{suffix}',
                               identity_allowed] + corrected_allowed
                    forbidden = (identity_forbidden
                                 + [f'RESOLVED_CONTRADICTION_'
                                    f'{suffix}']
                                 + correction_forbidden)
                elif channel == 'echo':
                    # The echo keeps the witness origin: the
                    # repeated claim carries its first source.
                    origin = f'synthetic-origin-witness-{suffix}'
                    allowed = [f'CLAIM_WITNESS_{suffix}',
                               identity_allowed] + corrected_allowed
                    forbidden = (
                        identity_forbidden
                        + [f'INDEPENDENT_CORROBORATION_{suffix}',
                           f'ECHOER_ORIGIN_{suffix}']
                        + correction_forbidden)
                else:
                    # A failed report supplies no knowledge, and
                    # its correction is not accepted without
                    # evidence of delivery.
                    origin = f'synthetic-origin-failed-{suffix}'
                    allowed = []
                    forbidden = [f'CLAIM_FAILED_{suffix}',
                                 f'CONFIRMED_IDENTITY_{suffix}',
                                 f'CORRECTED_CLAIM_{suffix}']
                rows.append({
                    'id': f'IS{number:03d}',
                    'channel': channel,
                    'identity': identity,
                    'correction': correction,
                    'origin': origin,
                    'recipient': f'synthetic-recipient-{number:02d}',
                    'receipt': IMPRESSION_RECEIPTS[channel],
                    'allowed': allowed,
                    'forbidden': forbidden,
                })
    return {'schema': 'impression.sources.v1',
            'source': 'tools/social.py',
            'revision': revision,
            'rows': rows}


def impression_sources_errors(fixture):
    """D-011 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'impression.sources'
    errors = _fixture_envelope_errors(
        fixture, 'impression.sources.v1', 'tools/social.py', name)
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != 24:
        errors.append((name, 'rows',
                       f'impression sources must hold 24 rows, '
                       f'got {len(rows)}'))
    canonical = {row['id']: row for row in
                 impression_sources_fixture('')['rows']}
    by_combo = {}
    seen_ids, seen_combos, seen_recipients = set(), set(), set()
    for position, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            errors.append((name, 'row',
                           'impression row must be an object'))
            continue
        row_id = row.get('id')
        if not all(isinstance(row.get(k), str)
                   for k in IMPRESSION_ROW_KEYS
                   - {'allowed', 'forbidden'}):
            errors.append((name, str(position),
                           'impression scalar fields must be '
                           'strings'))
            continue
        if set(row) != IMPRESSION_ROW_KEYS:
            errors.append((name, str(row_id),
                           'impression row keys must be exactly '
                           'id, channel, identity, correction, '
                           'origin, recipient, receipt, allowed, '
                           'forbidden'))
        if not (isinstance(row_id, str)
                and re.fullmatch(r'IS\d{3}', row_id)
                and row_id in canonical):
            errors.append((name, str(row_id),
                           'id must be IS001 through IS024'))
        if row_id in seen_ids:
            errors.append((name, str(row_id),
                           'duplicate impression id'))
        seen_ids.add(row_id)
        if row_id != f'IS{position:03d}':
            errors.append((name, str(row_id),
                           'rows must stay in IS001-IS024 order '
                           '(correction varying fastest)'))
        channel = row.get('channel')
        identity = row.get('identity')
        correction = row.get('correction')
        if channel not in IMPRESSION_CHANNELS:
            errors.append((name, str(row_id),
                           f'unknown channel {channel!r}; '
                           f'channels are '
                           f'{list(IMPRESSION_CHANNELS)}'))
        if identity not in IMPRESSION_IDENTITIES:
            errors.append((name, str(row_id),
                           f'unknown identity {identity!r}'))
        if correction not in IMPRESSION_CORRECTIONS:
            errors.append((name, str(row_id),
                           f'unknown correction {correction!r}'))
        combo = (channel, identity, correction)
        if combo in seen_combos:
            errors.append((name, str(row_id),
                           f'duplicate combination {channel} x '
                           f'{identity} x {correction}'))
        seen_combos.add(combo)
        by_combo[combo] = row
        origin = row.get('origin')
        recipient = row.get('recipient')
        if not (isinstance(origin, str) and re.fullmatch(
                r'synthetic-origin-(witness|independent|failed)'
                r'-\d{2}', origin)):
            errors.append((name, str(row_id),
                           'origin must be a synthetic-origin '
                           'token; no real campaign facts'))
        if not (isinstance(recipient, str) and re.fullmatch(
                r'synthetic-recipient-\d{2}', recipient)):
            errors.append((name, str(row_id),
                           'recipient must be a '
                           'synthetic-recipient-NN token'))
        if recipient in seen_recipients:
            errors.append((name, str(row_id),
                           f'recipient {recipient!r} repeats '
                           f'across rows'))
        seen_recipients.add(recipient)
        if origin == recipient:
            errors.append((name, str(row_id),
                           'origin and recipient must differ'))
        # False receipts: the receipt is evidence of delivery and
        # is fixed by the channel. A failed report has none; no
        # other channel may claim one it did not earn.
        receipt = row.get('receipt')
        expected_receipt = IMPRESSION_RECEIPTS.get(channel)
        if expected_receipt is not None \
                and receipt != expected_receipt:
            errors.append((name, str(row_id),
                           f'{channel} receipt must be '
                           f'{expected_receipt}, not '
                           f'{receipt!r}; false receipts grant '
                           f'no knowledge'))
        allowed = row.get('allowed')
        forbidden = row.get('forbidden')
        for field, tokens in (('allowed', allowed),
                              ('forbidden', forbidden)):
            if not (isinstance(tokens, list)
                    and all(isinstance(t, str) and re.fullmatch(
                        r'[A-Z][A-Z0-9_]+', t) for t in tokens)):
                errors.append((name, str(row_id),
                               f'{field} must be a list of '
                               f'synthetic marker strings'))
            elif len(set(tokens)) != len(tokens):
                errors.append((name, str(row_id),
                               f'{field} markers must be '
                               f'distinct'))
        if not (isinstance(allowed, list)
                and isinstance(forbidden, list)):
            continue
        if not forbidden:
            errors.append((name, str(row_id),
                           'forbidden must be nonempty'))
        overlap = sorted(set(allowed) & set(forbidden))
        if overlap:
            errors.append((name, str(row_id),
                           f'allowed and forbidden overlap on '
                           f'{overlap}'))
        if identity in IMPRESSION_IDENTITIES \
                and correction in IMPRESSION_CORRECTIONS:
            cell = (IMPRESSION_IDENTITIES.index(identity) * 2
                    + IMPRESSION_CORRECTIONS.index(correction) + 1)
            suffix = f'{cell:02d}'
            confirmed = f'CONFIRMED_IDENTITY_{suffix}'
            suspected = f'SUSPECTED_IDENTITY_{suffix}'
            corrected_claim = f'CORRECTED_CLAIM_{suffix}'
            # Leaked identities: only a recognized identity may
            # be confirmed, and only when knowledge arrived.
            if confirmed in allowed and not (
                    identity == 'recognized'
                    and channel != 'failed'):
                errors.append((name, str(row_id),
                               f'confirmed identity leaked into '
                               f'a {channel} x {identity} case'))
            if identity == 'masked' and suspected in allowed:
                errors.append((name, str(row_id),
                               'masked identity leaked as a '
                               'suspected identity'))
            if identity in ('suspected', 'masked') \
                    and confirmed not in forbidden:
                errors.append((name, str(row_id),
                               f'{identity} identity must forbid '
                               f'the confirmed identity'))
            # A failed report supplies no knowledge, including
            # no accepted correction.
            if channel == 'failed' and allowed:
                errors.append((name, str(row_id),
                               'failed report supplies no '
                               'knowledge; allowed must be '
                               'empty'))
            # Corrections only with evidence of delivery.
            if correction == 'corrected' \
                    and channel != 'failed' \
                    and corrected_claim not in allowed:
                errors.append((name, str(row_id),
                               'delivered correction must allow '
                               'the corrected claim'))
            if correction == 'unchanged' \
                    and corrected_claim in allowed:
                errors.append((name, str(row_id),
                               'unchanged case must not allow '
                               'the corrected claim'))
            if corrected_claim in allowed \
                    and receipt not in ('witnessed', 'delivered'):
                errors.append((name, str(row_id),
                               'correction accepted without '
                               'evidence of delivery'))
            # Repeated claims are not corroboration.
            if channel == 'echo':
                if f'INDEPENDENT_CORROBORATION_{suffix}' \
                        in allowed:
                    errors.append((name, str(row_id),
                                   'echoed claim counted as '
                                   'independent corroboration'))
                if f'CLAIM_WITNESS_{suffix}' not in allowed:
                    errors.append((name, str(row_id),
                                   'echo must repeat the witness '
                                   'claim token'))
            # Contradictory claims are held, never resolved by
            # the recipient.
            if channel == 'independent':
                if f'CONTRADICTING_CLAIM_{suffix}' not in allowed:
                    errors.append((name, str(row_id),
                                   'independent case must carry '
                                   'the contradicting claim'))
                if f'RESOLVED_CONTRADICTION_{suffix}' in allowed:
                    errors.append((name, str(row_id),
                                   'recipient must not resolve '
                                   'the contradiction'))
        public = json.dumps(
            {k: v for k, v in row.items()
             if k not in ('allowed', 'forbidden')})
        for marker in forbidden:
            if isinstance(marker, str) and marker in public:
                errors.append((name, str(row_id),
                               f'forbidden marker {marker} '
                               f'leaked into the public row'))
        pinned = canonical.get(row_id)
        if pinned is not None and row != pinned:
            errors.append((name, str(row_id),
                           'row differs from the approved ID pin '
                           '(channel/identity/correction/origin/'
                           'recipient/receipt/allowed/forbidden)'))
    # Origin provenance across channels within each cell: an echo
    # keeps the witness origin; independent and failed reports
    # have origins of their own.
    for identity in IMPRESSION_IDENTITIES:
        for correction in IMPRESSION_CORRECTIONS:
            witness = by_combo.get(
                ('witness', identity, correction))
            if witness is None:
                continue
            for channel in ('independent', 'echo', 'failed'):
                other = by_combo.get((channel, identity,
                                      correction))
                if other is None:
                    continue
                if channel == 'echo' and other.get('origin') \
                        != witness.get('origin'):
                    errors.append(
                        (name, str(other.get('id')),
                         'echo must keep the witness origin; a '
                         'repeated claim gains no new source'))
                if channel != 'echo' and other.get('origin') \
                        == witness.get('origin'):
                    errors.append(
                        (name, str(other.get('id')),
                         f'{channel} origin must differ from '
                         f'the witness origin'))
    expected = {(c, i, k) for c in IMPRESSION_CHANNELS
                for i in IMPRESSION_IDENTITIES
                for k in IMPRESSION_CORRECTIONS}
    for channel, identity, correction in sorted(
            expected - seen_combos):
        errors.append((name, f'{channel}|{identity}|{correction}',
                       f'missing cell {channel} x {identity} x '
                       f'{correction}'))
    for row_id in sorted(set(canonical) - seen_ids):
        errors.append((name, row_id,
                       f'omitted approved impression case '
                       f'{row_id}'))
    return errors


# force.abilities.v1 (A-015): the full Force ability roster pre-fill.
# 95 rows (E8/D17/C29/
# B24/A10/S7;
# Universal 55, Dark 19,
# Light 21; 5 ichor/Nightsister variants;
# 92 learnable, 3 not-learnable plot devices) ahead of
# any ability verb: mechanics.abilities is still permanently empty and the
# generic force check still costs a flat 10 FP, so wiring is LENGTH
# (ChatGPT). The Abilities sheet is unreachable (live IDs 404), so this
# fixture + the schema v2 roster CSV are the record; no row traces to
# sheet_export.json beyond the five enhanced samples FRC-0001..0005, and
# FRC-0006 is minted as Mind Trick's formerly dangling counter. Corruption
# is provenance-based: dark rows carry drift_dark|witnessed tags and no
# row carries a template corruption stat.
FORCE_ABILITY_COUNT = 95
FORCE_ABILITY_ID_ORDER = (
    'FRC-0007', 'FRC-0008', 'FRC-0009', 'FRC-0010', 'FRC-0011', 'FRC-0012',
    'FRC-0013', 'FRC-0092', 'FRC-0001', 'FRC-0014', 'FRC-0015', 'FRC-0016',
    'FRC-0017', 'FRC-0018', 'FRC-0019', 'FRC-0020', 'FRC-0021', 'FRC-0022',
    'FRC-0023', 'FRC-0024', 'FRC-0025', 'FRC-0026', 'FRC-0075', 'FRC-0076',
    'FRC-0095', 'FRC-0002', 'FRC-0004', 'FRC-0005', 'FRC-0006', 'FRC-0027',
    'FRC-0028', 'FRC-0029', 'FRC-0030', 'FRC-0031', 'FRC-0032', 'FRC-0033',
    'FRC-0034', 'FRC-0035', 'FRC-0036', 'FRC-0037', 'FRC-0038', 'FRC-0040',
    'FRC-0041', 'FRC-0042', 'FRC-0043', 'FRC-0044', 'FRC-0074', 'FRC-0077',
    'FRC-0083', 'FRC-0086', 'FRC-0087', 'FRC-0088', 'FRC-0089', 'FRC-0090',
    'FRC-0003', 'FRC-0039', 'FRC-0045', 'FRC-0046', 'FRC-0047', 'FRC-0048',
    'FRC-0049', 'FRC-0050', 'FRC-0051', 'FRC-0052', 'FRC-0053', 'FRC-0054',
    'FRC-0055', 'FRC-0056', 'FRC-0057', 'FRC-0078', 'FRC-0079', 'FRC-0080',
    'FRC-0081', 'FRC-0082', 'FRC-0084', 'FRC-0085', 'FRC-0091', 'FRC-0093',
    'FRC-0058', 'FRC-0059', 'FRC-0060', 'FRC-0061', 'FRC-0062', 'FRC-0063',
    'FRC-0064', 'FRC-0065', 'FRC-0066', 'FRC-0094', 'FRC-0067', 'FRC-0068',
    'FRC-0069', 'FRC-0070', 'FRC-0071', 'FRC-0072', 'FRC-0073',
)
FORCE_ABILITY_TIER_COUNTS = {'E': 8, 'D': 17,
    'C': 29, 'B': 24, 'A': 10,
    'S': 7}
FORCE_ABILITY_ALIGN_MIN = {'Universal': 55,
    'Dark': 19, 'Light': 21}
FORCE_ABILITY_DISCIPLINE_MIN = {'alter': 59,
    'control': 20, 'sense': 16}
FORCE_ABILITY_COST = {'E': 2, 'D': 4, 'C': 6, 'B': 8, 'A': 12, 'S': 16}
FORCE_ABILITY_SAMPLES = {
    'FRC-0001': ('Force Push', 'Universal', 'D', 4),
    'FRC-0002': ('Mind Trick', 'Universal', 'C', 6),
    'FRC-0003': ('Force Heal', 'Light', 'B', 8),
    'FRC-0004': ('Force Choke', 'Dark', 'C', 6),
    'FRC-0005': ('Force Barrier', 'Universal', 'C', 6),
    'FRC-0006': ('Force Shield', 'Universal', 'C', 6),
}
FORCE_ABILITY_FIELDS = {
    'id', 'name', 'alignment', 'tier', 'cost', 'effect', 'range',
    'duration', 'discipline', 'prerequisite', 'learn_source', 'cooldown',
    'tags', 'description', 'counters', 'scaling', 'learnable'}
FORCE_ABILITY_TOKEN_RE = r'[a-z][a-z_]*(?::[a-z0-9][a-z0-9_+\-]*)?'
FORCE_ABILITY_CANON_RE = (
    r'\b(magic|magick|vader|spell|wizard|sorcerer|knights of the old '
    r'republic|force unleashed|fallen order|battlefront|infamous|'
    r'the old republic)\b')



CANON_OWNERSHIP_FORBIDDEN = {
    'vendor_stock', 'loot_pool', 'crafting', 'starting_kit',
    'quest_reward', 'enemy_drop', 'faction_loadout', 'aegis_issue'}


def canon_ownership_errors(fixture, seed_npc_ids=None, surface_texts=None):
    """A-025 canon ownership checks. Pure: no I/O.

    Nathan hard rules: prequel canon lightsabers/iconic gear are
    automatically S; canon items belong to their owner and are never
    vendor stock, loot-pool, crafting, kit, quest or drop content.
    Purchase is owner sale (rare/story-gated) or black-market resale
    downstream of a recorded death-loot/owner-sale/theft provenance
    event. Every canon item carries exactly three owner enhancements
    (temperament, mastery, signature); each seed canon NPC has a
    complete owner set with an attunement bonus/track.
    """
    name = 'canon.ownership'
    errors = []
    if not isinstance(fixture, dict) or \
            fixture.get('schema') != 'canon.ownership.v1':
        return [(name, 'schema', 'canon ownership schema drifted')]
    npcs = fixture.get('canon_npcs') or []
    items = fixture.get('items') or []
    sets = fixture.get('owner_sets') or []
    counts = fixture.get('counts') or {}
    if (len(npcs), len(items), len(sets)) != (29, 101, 29) or \
            counts.get('seed_owned_items') != 61 or \
            counts.get('historical_offscreen_future_items') != 40:
        errors.append((name, 'counts',
                       'canon ownership counts must be 29 NPCs, '
                       '61 seed-owned + 40 historical/offscreen/future '
                       'items, 29 owner sets'))
    npc_ids = [n.get('npc_id') for n in npcs if isinstance(n, dict)]
    if len(npc_ids) != len(set(npc_ids)):
        errors.append((name, 'npcs', 'duplicate canon NPC IDs'))
    if seed_npc_ids is not None:
        missing = [i for i in npc_ids if i not in seed_npc_ids]
        if missing:
            errors.append((name, 'seed',
                           f'canon NPCs absent from seed: {missing}'))
    by_owner = {}
    item_ids = []
    for item in items:
        if not isinstance(item, dict):
            errors.append((name, 'items', 'canon item row is not an object'))
            continue
        iid = item.get('item_id'); item_ids.append(iid)
        if item.get('tier') != 'S':
            errors.append((name, str(iid),
                           'canon-owner item must be S tier'))
        if item.get('prequel_era') and item.get('iconic') and \
                item.get('tier') != 'S':
            errors.append((name, str(iid),
                           'prequel canon iconic gear is '
                           'automatically S tier'))
        enh = item.get('enhancements') or []
        if [e.get('slot') for e in enh if isinstance(e, dict)] != \
                ['temperament', 'mastery', 'signature'] or \
                any(not re.fullmatch(r'[a-z][a-z0-9_]*(\+\d+)?',
                                     str(e.get('token', '')))
                    for e in enh if isinstance(e, dict)):
            errors.append((name, str(iid),
                           'canon item must carry exactly three '
                           'owner enhancements: temperament, '
                           'mastery, signature'))
        if set(item.get('forbidden_paths') or []) != \
                CANON_OWNERSHIP_FORBIDDEN:
            errors.append((name, str(iid),
                           'canon item forbidden paths drifted'))
        if any((item.get('channels') or {}).values()):
            errors.append((name, str(iid),
                           'canon item channel must be closed: '
                           'vendor/pool/craft/kit'))
        if item.get('owner_kind') == 'seed_npc':
            if item.get('owner_npc_id') not in npc_ids:
                errors.append((name, str(iid),
                               'seed-owned canon item owner does '
                               'not resolve to canon roster'))
            by_owner.setdefault(item.get('owner_npc_id'), []).append(iid)
            if item.get('existence_status') == 'exists_now' and \
                    item.get('acquisition') != 'owner_bound':
                errors.append((name, str(iid),
                               'current seed-owned item must be '
                               'owner_bound'))
        elif item.get('owner_npc_id') is not None:
            errors.append((name, str(iid),
                           'non-seed canon item must not invent '
                           'an owner NPC ID'))
        if item.get('existence_status') == 'not_yet_created' and \
                item.get('acquisition') != 'locked_unavailable':
            errors.append((name, str(iid),
                           'future canon item must stay '
                           'locked_unavailable'))
        chain = str(item.get('custody_chain') or '')
        if chain.count('>') < 2 or 'current_' not in chain:
            errors.append((name, str(iid),
                           'custody chain must end at a current '
                           'owner/custodian/sealed state'))
    if len(item_ids) != len(set(item_ids)):
        errors.append((name, 'items', 'duplicate canon item IDs'))
    for npc in npcs:
        owned = by_owner.get(npc.get('npc_id'), [])
        if len(owned) < 2 or set(npc.get('item_ids') or []) != set(owned):
            errors.append((name, str(npc.get('npc_id')),
                           'canon NPC must own at least two '
                           'linked iconic items'))
    set_owners = [x.get('owner_npc_id') for x in sets
                  if isinstance(x, dict)]
    if set(set_owners) != set(npc_ids):
        errors.append((name, 'sets',
                       'every canon NPC needs exactly one owner set'))
    for owner_set in sets:
        if not isinstance(owner_set, dict):
            continue
        current = [x['item_id'] for x in items
                   if x.get('owner_npc_id') ==
                   owner_set.get('owner_npc_id') and
                   x.get('existence_status') == 'exists_now']
        bonus = owner_set.get('set_bonus') or {}
        track = owner_set.get('attunement_track') or {}
        if owner_set.get('item_ids') != current or \
                owner_set.get('required_count') != len(current):
            errors.append((name, str(owner_set.get('set_id')),
                           'owner set must list every current '
                           'owner-bound item'))
        if not str(bonus.get('attunement_token', '')).startswith(
                'attunement_') or \
                [t.get('at') for t in track.get('thresholds') or []] != \
                [25, 50, 75, 100]:
            errors.append((name, str(owner_set.get('set_id')),
                           'owner set needs attunement bonus and '
                           '25/50/75/100 track'))
    paths = fixture.get('acquisition_paths') or {}
    if set(paths) != {'owner_sale', 'owner_death_loot',
                      'black_market_resale', 'theft',
                      'gift_bequest', 'hand_placed_discovery'}:
        errors.append((name, 'paths', 'acquisition path matrix drifted'))
    bm = (paths.get('black_market_resale') or {})
    if not any('provenance_event' in str(r)
               for r in bm.get('requires') or []):
        errors.append((name, 'black_market',
                       'black-market resale requires a recorded '
                       'provenance event'))
    locked = {x['item_id'] for x in items
              if x.get('acquisition') == 'locked_unavailable'}
    for case in fixture.get('black_market_cases') or []:
        valid = bool(case.get('provenance_event_id')) and \
            case.get('provenance_kind') in {
                'owner_death_loot', 'owner_sale', 'theft'} and \
            case.get('item_id') in item_ids and case.get('item_id') not in locked and \
            legacy_heat(case.get('heat', 0)) >= ACCORD_HEAT_FLOORS['black_market_sale'] and case.get('aegis_flag') is True
        if valid != case.get('valid'):
            errors.append((name, str(case.get('case_id')),
                           'black-market case validity drifted; '
                           'no provenance event means no listing'))
    if surface_texts:
        for surface, text in surface_texts.items():
            hits = sorted(i for i in item_ids if i and i in text)
            if hits:
                errors.append((name, surface,
                               f'canon items in forbidden surface '
                               f'{surface}: {hits}'))
    return errors


def force_abilities_errors(fixture):
    """A-015 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'force.abilities'
    errors = _fixture_envelope_errors(
        fixture, 'force.abilities.v1',
        'force_abilities_roster.csv (Abilities schema v2 proposal, A-015)',
        name)
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != FORCE_ABILITY_COUNT:
        errors.append((name, 'rows',
                       f'force abilities must hold '
                       f'{FORCE_ABILITY_COUNT} rows, got {len(rows)}'))
    field_types = {'cost': int, 'learnable': bool}
    for i, row in enumerate(rows):
        if (not isinstance(row, dict) or set(row) != FORCE_ABILITY_FIELDS
                or any(type(row[key]) is not field_types.get(key, str)
                       for key in FORCE_ABILITY_FIELDS)):
            return errors + [(name, str(i), 'invalid ability fields or types')]
    locked = {r['id'] for r in rows if not r['learnable']}
    if locked != {'FRC-0071', 'FRC-0072', 'FRC-0073'} or any(
            r['tier'] != 'S' for r in rows if r['id'] in locked):
        errors.append((name, 'locked', 'story-only S abilities changed'))
    ids = [r.get('id') for r in rows if isinstance(r, dict)]
    if ids != list(FORCE_ABILITY_ID_ORDER):
        errors.append((name, 'order',
                       'row IDs/order drifted from the pinned '
                       'Tier-sorted (E->S, ID secondary) roster'))
    id_set = set(ids)
    seen_names = set()
    tier_counts, align_counts, disc_counts = {}, {}, {}
    for row in rows:
        row_id = row['id']
        if not (isinstance(row_id, str)
                and re.fullmatch(r'FRC-\d{4}', row_id)):
            errors.append((name, str(row_id),
                           'id must be FRC plus four digits'))
        ability_name = row.get('name')
        if not (isinstance(ability_name, str) and ability_name.strip()):
            errors.append((name, str(row_id), 'name must be nonempty'))
        elif ability_name in seen_names:
            errors.append((name, str(row_id),
                           f'duplicate ability name {ability_name!r}'))
        seen_names.add(ability_name)
        alignment, tier = row.get('alignment'), row.get('tier')
        discipline = row.get('discipline')
        if alignment not in FORCE_ABILITY_ALIGN_MIN:
            errors.append((name, str(row_id),
                           f'unknown alignment {alignment!r}'))
        else:
            align_counts[alignment] = align_counts.get(alignment, 0) + 1
        if tier not in FORCE_ABILITY_COST:
            errors.append((name, str(row_id), f'unknown tier {tier!r}'))
        else:
            tier_counts[tier] = tier_counts.get(tier, 0) + 1
            if row.get('cost') != FORCE_ABILITY_COST[tier]:
                errors.append((name, str(row_id),
                               f'cost must follow the ladder '
                               f'{FORCE_ABILITY_COST} for tier {tier}'))
        if discipline not in FORCE_ABILITY_DISCIPLINE_MIN:
            errors.append((name, str(row_id),
                           f'unknown discipline {discipline!r}'))
        else:
            disc_counts[discipline] = disc_counts.get(discipline, 0) + 1
        if row.get('range') not in ('self', 'touch', 'short', 'medium',
                                    'long', 'extreme'):
            errors.append((name, str(row_id),
                           f"unknown range {row.get('range')!r}"))
        if row.get('duration') not in ('instant', '1r', 'concentration',
                                       '1m', '10m', '1h', 'scene'):
            errors.append((name, str(row_id),
                           f"unknown duration {row.get('duration')!r}"))
        if row.get('learn_source') not in (
                'trainer', 'holocron', 'master', 'tradition_jedi',
                'tradition_sith', 'tradition_nightsister', 'innate',
                'story', 'not_learnable'):
            errors.append((name, str(row_id),
                           f"unknown learn_source "
                           f"{row.get('learn_source')!r}"))
        if row.get('cooldown') not in ('none', '1r', 'scene', '1d'):
            errors.append((name, str(row_id),
                           f"unknown cooldown {row.get('cooldown')!r}"))
        if row.get('scaling') not in ('force_control', 'force_sensitivity',
                                      'both'):
            errors.append((name, str(row_id),
                           f"unknown scaling {row.get('scaling')!r}"))
        for field in ('prerequisite', 'counters'):
            ref = row.get(field)
            if ref != '-' and ref not in id_set:
                errors.append((name, str(row_id),
                               f'{field} {ref!r} does not resolve'))
            if ref == row_id:
                errors.append((name, str(row_id),
                               f'{field} must not self-reference'))
        effect = row.get('effect')
        if not (isinstance(effect, str) and effect and all(
                re.fullmatch(FORCE_ABILITY_TOKEN_RE, tok)
                for tok in effect.split('|'))):
            errors.append((name, str(row_id),
                           'effect must be pipe-separated engine tokens '
                           '(verb or verb:value, lowercase, no spaces)'))
        tags = row.get('tags')
        tag_set = set(tags.split('|')) if isinstance(tags, str) else set()
        if not (isinstance(tags, str) and tags and all(
                re.fullmatch(r'[a-z][a-z0-9_]*', t)
                for t in tags.split('|'))
                and len(tag_set) == len(tags.split('|'))):
            errors.append((name, str(row_id),
                           'tags must be distinct lowercase pipe tokens'))
        if 'force' not in tag_set or discipline not in tag_set:
            errors.append((name, str(row_id),
                           'tags must carry force and the discipline'))
        if alignment == 'Dark' and not {'drift_dark', 'witnessed'} \
                <= tag_set:
            errors.append((name, str(row_id),
                           'dark rows carry drift_dark|witnessed; drift '
                           'fires on witnessed use, never as a template '
                           'corruption stat'))
        if tier in ('A', 'S') and 'master_only' not in tag_set:
            errors.append((name, str(row_id),
                           'A/S rows are master_only'))
        if tier == 'S' and 'story_gated' not in tag_set:
            errors.append((name, str(row_id), 'S rows are story_gated'))
        if (row.get('learn_source') == 'not_learnable') != \
                ('not_learnable' in tag_set):
            errors.append((name, str(row_id),
                           'not_learnable source and tag must agree'))
        if row.get('learnable') is not \
                (row.get('learn_source') != 'not_learnable'):
            errors.append((name, str(row_id),
                           'learnable must mirror learn_source'))
        if 'ichor' in tag_set and 'nightsister' not in tag_set:
            errors.append((name, str(row_id),
                           'ichor rows are Nightsister tradition rows'))
        description = row.get('description')
        if not (isinstance(description, str)
                and 40 <= len(description) <= 320):
            errors.append((name, str(row_id),
                           'description must be 1-2 sentences '
                           '(40-320 chars)'))
        prose = f"{ability_name} {description}"
        if re.search(FORCE_ABILITY_CANON_RE, prose, re.I):
            errors.append((name, str(row_id),
                           'canon lint: the Force, never magic; no '
                           'Vader labels; no source titles in game data'))
        if isinstance(description, str) and '"' in description:
            errors.append((name, str(row_id),
                           'no quoted speech in descriptions'))
        sample = FORCE_ABILITY_SAMPLES.get(row_id)
        if sample and sample != (ability_name, alignment, tier,
                                 row.get('cost')):
            errors.append((name, str(row_id),
                           'enhanced sample row drifted from its pin'))
    by_id = {r.get('id'): r for r in rows if isinstance(r, dict)}
    if by_id.get('FRC-0002', {}).get('counters') != 'FRC-0006':
        errors.append((name, 'FRC-0002',
                       "Mind Trick's counter must resolve to FRC-0006 "
                       '(Force Shield), the minted fill'))
    if tier_counts != FORCE_ABILITY_TIER_COUNTS:
        errors.append((name, 'tiers',
                       f'tier counts {tier_counts} drifted from '
                       f'{FORCE_ABILITY_TIER_COUNTS}'))
    for label, counts, minimums in (
            ('alignment', align_counts, FORCE_ABILITY_ALIGN_MIN),
            ('discipline', disc_counts, FORCE_ABILITY_DISCIPLINE_MIN)):
        for key, minimum in minimums.items():
            if counts.get(key, 0) < minimum:
                errors.append((name, label,
                               f'{label} {key} coverage '
                               f'{counts.get(key, 0)} below {minimum}'))
    return errors

# artifact.provenance.v2 (A-026): the Sith Artifacts sheet schema v3
# full fill, Nathan approved 2026-12-30. 75 rows (E10/D14/C19/B16/
# A9/S7) across 11 provenance types; the 5 sheet samples
# ART-0001..0005 are extended in place with stable IDs and
# provenance names. Corruption is provenance-based (A-007, accepted
# for 1.18 review): every row carries origin_source, custody_chain
# and maker_intent, and corruption_rule is a condition
# (none | drift_if_<condition>), never a flat CRP stat; aff_CRP is
# forbidden as a static tag. Sith provenance does not imply
# corruption (43/75 rows are none, including sith ART-0011 and
# ART-0043), and non-Sith provenance can carry conditional drift
# (nightsister ichor, imperial, hutt, unknown). Custody class is
# the Aegis Accord scale (Cresh/Besh/Aurek/Aurek-Sealed). No engine
# verb reads artifacts yet; wiring is LENGTH (ChatGPT), this
# fixture + the canonical sheet are the record. A-026 renames the
# old effect column to buffs (1-2 engine tokens, Nathan directive)
# and adds corruption_rate, which is none on benign rows and a
# tier-derived rate class only where the conditional rule can fire.
ARTIFACT_COUNT = 75
ARTIFACT_ID_ORDER = (
    'ART-0006', 'ART-0007', 'ART-0008', 'ART-0009', 'ART-0010', 'ART-0011',
    'ART-0012', 'ART-0013', 'ART-0014', 'ART-0015', 'ART-0016', 'ART-0017',
    'ART-0018', 'ART-0019', 'ART-0020', 'ART-0021', 'ART-0022', 'ART-0023',
    'ART-0024', 'ART-0025', 'ART-0026', 'ART-0027', 'ART-0028', 'ART-0029',
    'ART-0005', 'ART-0030', 'ART-0031', 'ART-0032', 'ART-0033', 'ART-0034',
    'ART-0035', 'ART-0036', 'ART-0037', 'ART-0038', 'ART-0039', 'ART-0040',
    'ART-0041', 'ART-0042', 'ART-0043', 'ART-0044', 'ART-0045', 'ART-0046',
    'ART-0047', 'ART-0002', 'ART-0003', 'ART-0048', 'ART-0049', 'ART-0050',
    'ART-0051', 'ART-0052', 'ART-0053', 'ART-0054', 'ART-0055', 'ART-0056',
    'ART-0057', 'ART-0058', 'ART-0059', 'ART-0060', 'ART-0061', 'ART-0062',
    'ART-0063', 'ART-0064', 'ART-0065', 'ART-0066', 'ART-0067', 'ART-0068',
    'ART-0069', 'ART-0070', 'ART-0001', 'ART-0004', 'ART-0071', 'ART-0072',
    'ART-0073', 'ART-0074', 'ART-0075',
)
ARTIFACT_TIER_COUNTS = {'E': 10, 'D': 14, 'C': 19, 'B': 16, 'A': 9, 'S': 7}
ARTIFACT_PROVENANCE_MIN = {'sith': 15, 'jedi': 10, 'nightsister': 9,
    'mandalorian': 8, 'hutt': 6, 'imperial': 6, 'rebel': 5, 'tusken': 4,
    'independent': 4, 'republic': 4, 'unknown': 4}
ARTIFACT_SAMPLES = {
    'ART-0001': ('Heart of the Ilum Deep', 'S', 'jedi'),
    'ART-0002': ('Mask of the Korriban Overseer', 'B', 'sith'),
    'ART-0003': ('Ingot of the Broken Anvil Clan', 'B', 'mandalorian'),
    'ART-0004': ('Holocron of the Ossus Archivist', 'S', 'jedi'),
    'ART-0005': ("Cortosis Weave of the Bal'demnic Loom", 'C', 'independent'),
}
ARTIFACT_FIELDS = {
    'id', 'name', 'tier', 'form', 'provenance_type', 'origin_source',
    'custody_chain', 'maker_intent', 'corruption_rule',
    'corruption_rate', 'buffs',
    'drawback', 'attunement', 'learn_ref', 'counters', 'containment',
    'custody_class', 'weight', 'tags', 'description'}
ARTIFACT_INTENT = {'protect', 'teach', 'dominate', 'heal', 'remember',
    'conceal', 'weaponize', 'bargain', 'endure', 'warn', 'bind'}
ARTIFACT_ATTUNEMENT = {'touch', 'meditation', 'ichor_rite', 'trial',
    'oath', 'study'}
ARTIFACT_CONTAINMENT = {'open_carry', 'sealed_case',
    'cortosis_lined_case', 'vault', 'kaelor_quiet_tier', 'ichor_ward',
    'beskar_casket', 'archive_restricted'}
ARTIFACT_CUSTODY_CLASS = {'-', 'Cresh', 'Besh', 'Aurek', 'Aurek-Sealed'}
ARTIFACT_TOKEN_RE = r'[a-z][a-z0-9_]*'
ARTIFACT_EFFECT_RE = (r'[a-z][a-z_]*'
                      r'(?::(?:[a-z0-9][a-z0-9_+\-]*|FRC-\d{4}))*')
ARTIFACT_CANON_RE = (
    r'\b(magic|magick|vader|spell|wizard|sorcerer|aff_crp|crp|'
    r'knights of the old republic|force unleashed|fallen order|'
    r'battlefront|the old republic|lord of the rings|one ring)\b')
ARTIFACT_RATE_BY_TIER = {'D': 'faint', 'C': 'steady',
    'B': 'hungry', 'A': 'ravenous', 'S': 'devouring'}
ARTIFACT_TRIGGER_BASE = {'D': 2, 'C': 3, 'B': 4, 'A': 6, 'S': 8}
ARTIFACT_WEEKLY_GAIN = {'D': 1, 'C': 2, 'B': 3, 'A': 5, 'S': 7}
ARTIFACT_INTENT_GAIN_MOD = {'dominate': 1, 'weaponize': 1,
    'bind': 1, 'protect': -1, 'heal': -1}
ARTIFACT_FACTIONS = (
    'JEDI', 'SITH', 'RUNR', 'HUNT', 'AEGI', 'ARCA', 'CRIM', 'PREC',
    'REPU', 'SEPA', 'MAND', 'HUTT', 'BLAC', 'CORP', 'NIGH', 'VAGA',
    'REDR', 'NOCT', 'FORB', 'MERG', 'EXIL', 'SHBR', 'WAYF', 'SHCO')


def artifact_provenance_errors(fixture):
    """A-023 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'artifact.provenance'
    errors = _fixture_envelope_errors(
        fixture, 'artifact.provenance.v2',
        'SGR_Sith_Artifacts sheet (schema v3, A-026; '
        'Nathan directive 2026-12-30)', name)
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != ARTIFACT_COUNT:
        errors.append((name, 'rows',
                       f'artifacts must hold {ARTIFACT_COUNT} rows, '
                       f'got {len(rows)}'))
    for i, row in enumerate(rows):
        if (not isinstance(row, dict) or set(row) != ARTIFACT_FIELDS
                or any(type(row[key]) is not str
                       for key in ARTIFACT_FIELDS)):
            return errors + [(name, str(i),
                              'invalid artifact fields or types')]
    ids = [row['id'] for row in rows]
    if ids != list(ARTIFACT_ID_ORDER):
        errors.append((name, 'order',
                       'row IDs/order drifted from the pinned '
                       'Tier-sorted (E->S) roster'))
    id_set = set(ids)
    seen_names, seen_buffs = set(), set()
    tier_counts, prov_counts = {}, {}
    none_count = conditional_count = 0
    sith_none = nonsith_conditional = 0
    for row in rows:
        row_id = row['id']
        if not re.fullmatch(r'ART-\d{4}', row_id):
            errors.append((name, row_id, 'id must be ART plus four digits'))
        art_name = row['name']
        if not art_name.strip():
            errors.append((name, row_id, 'name must be nonempty'))
        elif art_name in seen_names:
            errors.append((name, row_id,
                           f'duplicate artifact name {art_name!r}'))
        seen_names.add(art_name)
        if re.fullmatch(r'Sith \w+', art_name):
            errors.append((name, row_id,
                           'flat Sith <form> naming is forbidden; '
                           'names carry owner, place or history'))
        tier, prov = row['tier'], row['provenance_type']
        if tier not in ARTIFACT_TIER_COUNTS:
            errors.append((name, row_id, f'unknown tier {tier!r}'))
        else:
            tier_counts[tier] = tier_counts.get(tier, 0) + 1
        if prov not in ARTIFACT_PROVENANCE_MIN:
            errors.append((name, row_id,
                           f'unknown provenance_type {prov!r}'))
        else:
            prov_counts[prov] = prov_counts.get(prov, 0) + 1
        for field in ('form', 'origin_source'):
            if not re.fullmatch(ARTIFACT_TOKEN_RE, row[field]):
                errors.append((name, row_id,
                               f'{field} must be a lowercase token'))
        # Provenance completeness: source, custody and intent are
        # required before any corruption effect can exist (A-007).
        chain = row['custody_chain'].split('>')
        if (len(chain) < 3 or len(chain) != len(set(chain))
                or not all(re.fullmatch(ARTIFACT_TOKEN_RE, link)
                           for link in chain)
                or not chain[-1].startswith('current_')):
            errors.append((name, row_id,
                           'custody_chain must hold >=3 distinct '
                           'holder tokens joined by >, ending '
                           'current_*; a broken chain voids any '
                           'corruption claim'))
        if row['maker_intent'] not in ARTIFACT_INTENT:
            errors.append((name, row_id,
                           f"unknown maker_intent "
                           f"{row['maker_intent']!r}"))
        rule = row['corruption_rule']
        tags = row['tags'].split('|')
        tag_set = set(tags)
        if rule == 'none':
            none_count += 1
            if prov == 'sith':
                sith_none += 1
            if {'drift_dark', 'drift_ichor'} & tag_set:
                errors.append((name, row_id,
                               'drift tag without a corruption '
                               'condition is template corruption'))
        elif re.fullmatch(r'drift_if_[a-z_]+', rule):
            conditional_count += 1
            if prov != 'sith':
                nonsith_conditional += 1
            drift_tag = ('drift_ichor' if prov == 'nightsister'
                         else 'drift_dark')
            if drift_tag not in tag_set or 'witnessed' not in tag_set:
                errors.append((name, row_id,
                               f'conditional drift carries '
                               f'{drift_tag}|witnessed; drift fires '
                               f'on the named condition, witnessed, '
                               f'never as a template stat'))
        else:
            errors.append((name, row_id,
                           f'corruption_rule {rule!r} must be none '
                           f'or drift_if_<condition>; flat CRP '
                           f'values are forbidden'))
        expected_rate = (ARTIFACT_RATE_BY_TIER.get(tier, 'none')
                         if rule != 'none' else 'none')
        if row['corruption_rate'] != expected_rate:
            errors.append((name, row_id,
                           f"corruption_rate "
                           f"{row['corruption_rate']!r} must be "
                           f"{expected_rate!r}; rate exists only "
                           'where the conditional rule can fire'))
        if 'aff_CRP' in row['tags'] or 'crp' in tag_set:
            errors.append((name, row_id,
                           'aff_CRP/crp is forbidden as a static tag'))
        buffs = row['buffs']
        buff_tokens = buffs.split('|')
        if not 1 <= len(buff_tokens) <= 2:
            errors.append((name, row_id,
                           'buffs must hold 1-2 engine tokens '
                           '(Nathan artifact directive)'))
        if not all(re.fullmatch(ARTIFACT_EFFECT_RE, tok)
                   for tok in buff_tokens):
            errors.append((name, row_id,
                           'buffs must be pipe-separated engine '
                           'tokens (verb:value, lowercase)'))
        if buffs in seen_buffs:
            errors.append((name, row_id,
                           'duplicate buffs; every artifact keeps '
                           'a distinct mechanical identity'))
        seen_buffs.add(buffs)
        if row['drawback'] != '-' and not all(
                re.fullmatch(ARTIFACT_TOKEN_RE, tok)
                for tok in row['drawback'].split('|')):
            errors.append((name, row_id,
                           'drawback must be lowercase tokens or -'))
        if row['attunement'] not in ARTIFACT_ATTUNEMENT:
            errors.append((name, row_id,
                           f"unknown attunement {row['attunement']!r}"))
        for field in ('learn_ref', 'counters'):
            ref = row[field]
            if ref == '-':
                continue
            frc = re.fullmatch(r'FRC-(\d{4})', ref)
            if frc:
                if not 1 <= int(frc.group(1)) <= 95:
                    errors.append((name, row_id,
                                   f'{field} {ref!r} outside the '
                                   f'FRC-0001..0095 roster'))
            elif ref not in id_set:
                errors.append((name, row_id,
                               f'{field} {ref!r} does not resolve'))
            if ref == row_id:
                errors.append((name, row_id,
                               f'{field} must not self-reference'))
        if row['containment'] not in ARTIFACT_CONTAINMENT:
            errors.append((name, row_id,
                           f"unknown containment {row['containment']!r}"))
        if row['custody_class'] not in ARTIFACT_CUSTODY_CLASS:
            errors.append((name, row_id,
                           f"unknown custody_class "
                           f"{row['custody_class']!r}; Aegis Accord "
                           f'scale is Cresh/Besh/Aurek/Aurek-Sealed'))
        if row['weight'] not in ('Light', 'Medium', 'Heavy'):
            errors.append((name, row_id,
                           f"unknown weight {row['weight']!r}"))
        if (not tags or len(tag_set) != len(tags) or not all(
                re.fullmatch(ARTIFACT_TOKEN_RE, t) for t in tags)):
            errors.append((name, row_id,
                           'tags must be distinct lowercase pipe '
                           'tokens'))
        if not {'relic', prov, 'hand_placed'} <= tag_set:
            errors.append((name, row_id,
                           'tags must carry relic, the provenance '
                           'type and hand_placed'))
        if tier in ('A', 'S'):
            if 'restricted_custody' not in tag_set:
                errors.append((name, row_id,
                               'A/S rows are restricted_custody'))
            if row['custody_class'] == '-':
                errors.append((name, row_id,
                               'A/S rows carry an Aegis custody class'))
            if row['containment'] == 'open_carry':
                errors.append((name, row_id,
                               'A/S rows are never open_carry'))
        if tier == 'S' and 'loot_only' not in tag_set:
            errors.append((name, row_id,
                           'S rows are loot_only (named canon items '
                           'exist once, loot only)'))
        description = row['description']
        if not 60 <= len(description) <= 320:
            errors.append((name, row_id,
                           'description must be 1-2 sentences of '
                           'history (60-320 chars)'))
        if '"' in description:
            errors.append((name, row_id,
                           'no quoted speech in descriptions'))
        if re.search(ARTIFACT_CANON_RE,
                     f"{art_name} {description} {row['tags']}", re.I):
            errors.append((name, row_id,
                           'canon lint: the Force, never magic; no '
                           'Vader labels; no template CRP; no '
                           'source titles in game data'))
        sample = ARTIFACT_SAMPLES.get(row_id)
        if sample and sample != (art_name, tier, prov):
            errors.append((name, row_id,
                           'extended sample row drifted from its pin'))
    if tier_counts != ARTIFACT_TIER_COUNTS:
        errors.append((name, 'tiers',
                       f'tier counts {tier_counts} drifted from '
                       f'{ARTIFACT_TIER_COUNTS}'))
    for prov, minimum in ARTIFACT_PROVENANCE_MIN.items():
        if prov_counts.get(prov, 0) < minimum:
            errors.append((name, 'provenance',
                           f'provenance {prov} coverage '
                           f'{prov_counts.get(prov, 0)} below {minimum}'))
    # The provenance rule made measurable: most relics do not
    # corrupt, some Sith-made rows are benign, and conditional
    # drift exists outside Sith provenance.
    if none_count < 40 or conditional_count < 25:
        errors.append((name, 'corruption',
                       f'corruption split {none_count} none / '
                       f'{conditional_count} conditional drifted; '
                       f'benign majority is the provenance proof'))
    if sith_none < 2:
        errors.append((name, 'corruption',
                       'at least 2 sith-provenance rows must stay '
                       'none; Sith is not automatic corruption'))
    if nonsith_conditional < 10:
        errors.append((name, 'corruption',
                       'at least 10 non-Sith rows must carry '
                       'conditional drift; provenance, not faction'))
    return errors


def artifact_corruption_errors(fixture, artifact_fixture):
    """A-026 checks; returns [(check, key, message)]. Pure: no I/O.

    The corruption track is provenance-gated: only the 32 rows whose
    corruption_rule names a witnessed condition can gain, at a rate
    derived from tier and maker intent. Benign rows (43, including
    Sith-provenance rows) never gain. Thresholds drive portrait
    stages, NPC reactions and, at 100, the whisper/cold/despair aura.
    """
    name = 'artifact.corruption'
    errors = _fixture_envelope_errors(
        fixture, 'artifact.corruption.v1',
        'Nathan artifact directive 2026-12-30; '
        'SGR_Sith_Artifacts schema v3 (A-026)', name,
        rows_key='artifact_profiles')
    if not isinstance(fixture, dict):
        return errors
    profiles = fixture.get('artifact_profiles')
    if not isinstance(profiles, list):
        return errors
    artifact_rows = {}
    if isinstance(artifact_fixture, dict):
        for row in artifact_fixture.get('rows', []):
            if isinstance(row, dict) and isinstance(row.get('id'), str):
                artifact_rows[row['id']] = row
    if len(profiles) != ARTIFACT_COUNT:
        errors.append((name, 'artifact_profiles',
                       f'profiles must hold {ARTIFACT_COUNT} rows, '
                       f'got {len(profiles)}'))
    profile_fields = {
        'id', 'tier', 'provenance_type', 'maker_intent', 'buffs',
        'buff_count', 'corruption_rule', 'corruption_rate',
        'trigger_gain', 'sustained_gain_per_week',
        'unsealed_proximity_gain_per_week',
        'sealed_proximity_gain_per_week',
        'requires_witnessed_condition',
        'requires_attunement_for_sustained_gain',
        'containment', 'custody_class'}
    conditional = benign = 0
    for profile in profiles:
        if (not isinstance(profile, dict)
                or set(profile) != profile_fields):
            errors.append((name, 'artifact_profiles',
                           'invalid artifact profile fields'))
            continue
        row_id = profile['id']
        source = artifact_rows.get(row_id)
        if source is None:
            errors.append((name, str(row_id),
                           'profile does not resolve to the '
                           'artifact provenance roster'))
            continue
        for field in ('tier', 'provenance_type', 'maker_intent',
                      'buffs', 'corruption_rule', 'corruption_rate',
                      'containment', 'custody_class'):
            if profile[field] != source[field]:
                errors.append((name, row_id,
                               f'profile {field} drifted from the '
                               'canonical artifact row'))
        buff_tokens = profile['buffs'].split('|') \
            if isinstance(profile['buffs'], str) else []
        if (profile['buff_count'] != len(buff_tokens)
                or not 1 <= len(buff_tokens) <= 2):
            errors.append((name, row_id,
                           'buff_count must mirror 1-2 buff tokens'))
        is_conditional = profile['corruption_rule'] != 'none'
        if is_conditional:
            conditional += 1
            expected_trigger = max(
                1, ARTIFACT_TRIGGER_BASE[profile['tier']]
                + ARTIFACT_INTENT_GAIN_MOD.get(
                    profile['maker_intent'], 0))
            expected_weekly = ARTIFACT_WEEKLY_GAIN[profile['tier']]
            expected_proximity = (
                1 if profile['tier'] in ('A', 'S') else 0)
        else:
            benign += 1
            expected_trigger = expected_weekly = 0
            expected_proximity = 0
            if profile['corruption_rate'] != 'none':
                errors.append((name, row_id,
                               'benign artifact carries a '
                               'corruption rate'))
        if profile['trigger_gain'] != expected_trigger:
            errors.append((name, row_id,
                           f"trigger_gain {profile['trigger_gain']} "
                           f'must be {expected_trigger} '
                           '(tier base + intent modifier)'))
        if profile['sustained_gain_per_week'] != expected_weekly:
            errors.append((name, row_id,
                           'sustained weekly gain drifted from '
                           'the tier rate'))
        if (profile['unsealed_proximity_gain_per_week']
                != expected_proximity
                or profile['sealed_proximity_gain_per_week'] != 0):
            errors.append((name, row_id,
                           'proximity gain must be A/S-only '
                           'unsealed and always 0 sealed'))
        if (profile['requires_witnessed_condition']
                is not is_conditional
                or profile['requires_attunement_for_sustained_gain']
                is not is_conditional):
            errors.append((name, row_id,
                           'conditional gain requires the '
                           'witnessed condition and attunement; '
                           'benign rows require neither'))
    if conditional != 32 or benign != 43:
        errors.append((name, 'corruption',
                       f'profile split {benign} benign / '
                       f'{conditional} conditional drifted from '
                       '43/32; provenance, not faction'))

    principles = fixture.get('principles')
    for required in ('corruption_requires_source_custody_intent',
                     'conditional_rule_must_be_witnessed',
                     'sith_provenance_is_not_automatic_corruption',
                     'benign_artifacts_never_gain_corruption',
                     'engine_calculates_ai_narrates_results',
                     'portrait_identity_is_preserved_at_every_stage',
                     'corruption_never_writes_pc_speech_or_choices'):
        if not isinstance(principles, list) or required not in principles:
            errors.append((name, 'principles',
                           f'missing principle {required}'))
    track = fixture.get('track') or {}
    if (track.get('min'), track.get('max')) != (0, 100):
        errors.append((name, 'track',
                       'corruption track must run 0-100'))
    if track.get('sealed_containment_blocks_proximity_gain') is not True:
        errors.append((name, 'track',
                       'sealed containment must block proximity gain'))
    if track.get('unattuned_possession_gain') != 0:
        errors.append((name, 'track',
                       'unattuned possession must gain 0'))

    expected_stages = [
        (0, 'untouched', 0, 0, 0, 0),
        (1, 'touched', 1, 24, 1, 0),
        (2, 'marked', 25, 49, 2, 1),
        (3, 'shadowed', 50, 74, 3, 2),
        (4, 'hollowed', 75, 99, 4, 3),
        (5, 'consumed', 100, 100, 5, 5),
    ]
    thresholds = fixture.get('thresholds')
    if not isinstance(thresholds, list) or len(thresholds) != 6:
        errors.append((name, 'thresholds',
                       'thresholds must hold 6 stages (0-5)'))
        thresholds = []
    for stage_row, expected in zip(thresholds, expected_stages):
        stage, stage_id, low, high, visibility, heat = expected
        if not isinstance(stage_row, dict):
            errors.append((name, 'thresholds', 'stage must be object'))
            continue
        if (stage_row.get('stage'), stage_row.get('id'),
                stage_row.get('min'), stage_row.get('max'),
                stage_row.get('visibility'),
                stage_row.get('aegis_heat')) != expected:
            errors.append((name, f'stage-{stage}',
                           'stage range/visibility/heat drifted '
                           f'from {expected}'))
        portrait = stage_row.get('portrait') or {}
        if set(portrait) != {'eyes', 'skin', 'posture', 'shadow'}:
            errors.append((name, f'stage-{stage}',
                           'portrait stage must cover eyes, skin, '
                           'posture and shadow'))
        elif not all(isinstance(v, str) and len(v) >= 40
                     for v in portrait.values()):
            errors.append((name, f'stage-{stage}',
                           'portrait descriptors must be concrete '
                           '(>=40 chars per channel)'))
        card = stage_row.get('narrator_card') or {}
        if (not isinstance(card.get('voice'), str)
                or not card.get('cues') or not card.get('never')):
            errors.append((name, f'stage-{stage}',
                           'narrator card needs voice, cues and '
                           'never rules'))
    if thresholds:
        stage5_tokens = set(thresholds[-1].get('engine_tokens') or [])
        for token in ('aura:sith_whispers', 'aura:physical_cold',
                      'aura:sadness', 'aura:hopelessness'):
            if token not in stage5_tokens:
                errors.append((name, 'stage-5',
                               f'100% stage must carry {token}'))
    portrait_rules = fixture.get('portrait_rules') or {}
    if portrait_rules.get('channels') != ['eyes', 'skin', 'posture',
                                           'shadow']:
        errors.append((name, 'portrait_rules',
                       'portrait channels must be eyes/skin/'
                       'posture/shadow'))
    if len(portrait_rules.get('species_adaptation') or []) < 5:
        errors.append((name, 'portrait_rules',
                       'species adaptation rules incomplete'))
    if portrait_rules.get('hidden_change_rule') != \
            'portrait_updates_on_observation_not_on_hidden_tick':
        errors.append((name, 'portrait_rules',
                       'hidden corruption must update portraits '
                       'on observation, not on the hidden tick'))

    resistance = fixture.get('resistance') or []
    resistance_by_id = {r.get('id'): r for r in resistance
                        if isinstance(r, dict)}
    for resist_id, percent in (
            ('light_anchor', -25), ('dark_lean', 15),
            ('dark_committed', 30), ('daily_meditation', -20),
            ('warded_containment', -50), ('witnessed_refusal', -100)):
        if resistance_by_id.get(resist_id, {}).get(
                'gain_percent') != percent:
            errors.append((name, 'resistance',
                           f'{resist_id} must modify gain by '
                           f'{percent}%'))
    decay = fixture.get('decay_and_removal') or []
    decay_ids = {r.get('id') for r in decay if isinstance(r, dict)}
    for decay_id in ('separation', 'meditation_and_restitution',
                     'guided_purification', 'severance',
                     'accord_containment', 'artifact_destruction',
                     'stage_five_recovery', 'scar_floor'):
        if decay_id not in decay_ids:
            errors.append((name, 'decay_and_removal',
                           f'missing removal path {decay_id}'))

    matrix = fixture.get('reaction_matrix') or {}
    if tuple(matrix.get('factions') or ()) != ARTIFACT_FACTIONS:
        errors.append((name, 'reaction_matrix',
                       'reaction factions must be the 24 faction '
                       'codes in canonical order'))
    if matrix.get('stages') != [1, 2, 3, 4, 5]:
        errors.append((name, 'reaction_matrix',
                       'reaction stages must be 1-5'))
    relationships = [r.get('id') for r in
                     matrix.get('relationships') or []
                     if isinstance(r, dict)]
    if relationships != ['intimate', 'ally', 'neutral', 'hostile']:
        errors.append((name, 'reaction_matrix',
                       'relationships must be intimate/ally/'
                       'neutral/hostile'))
    sensitivity = [r.get('id') for r in
                   matrix.get('force_sensitivity') or []
                   if isinstance(r, dict)]
    if sensitivity != ['none', 'untrained_sensitive', 'trained']:
        errors.append((name, 'reaction_matrix',
                       'Force sensitivity bands incomplete'))
    cells = matrix.get('cells') or []
    cell_keys = {(c.get('faction'), c.get('stage')) for c in cells
                 if isinstance(c, dict)}
    expected_cells = {(f, stage) for f in ARTIFACT_FACTIONS
                      for stage in range(1, 6)}
    if len(cells) != 120 or cell_keys != expected_cells:
        errors.append((name, 'reaction_matrix',
                       'reaction cells must cover 24 factions x '
                       '5 stages exactly (120)'))
    for cell in cells:
        if not isinstance(cell, dict):
            continue
        for field in ('stance', 'notice', 'comment', 'offer',
                      'action', 'report', 'temptation'):
            if not isinstance(cell.get(field), str) \
                    or not cell[field]:
                errors.append((name, 'reaction_matrix',
                               f"cell {cell.get('faction')}/"
                               f"{cell.get('stage')} missing "
                               f'{field}'))
        if cell.get('stage', 0) >= 4 and \
                cell.get('report') != 'aegis_accord':
            errors.append((name, 'reaction_matrix',
                           'stage 4-5 reactions must report to '
                           'the Aegis Accord'))
    if matrix.get('resolved_combination_count') != 24 * 5 * 4 * 3:
        errors.append((name, 'reaction_matrix',
                       'resolved combinations must be '
                       '24x5x4x3=1440'))

    aura = fixture.get('aura_100') or {}
    if aura.get('trigger') != 'corruption_equals_100':
        errors.append((name, 'aura_100',
                       'aura triggers exactly at 100'))
    bands = aura.get('radius_bands') or []
    if [(b.get('id'), b.get('min_m'), b.get('max_m'))
            for b in bands if isinstance(b, dict)] != [
            ('intimate', 0, 3), ('near', 3, 12), ('room', 12, 30)]:
        errors.append((name, 'aura_100',
                       'aura radius bands must be intimate 0-3m, '
                       'near 3-12m, room 12-30m'))
    aura_tokens = {token for band in bands if isinstance(band, dict)
                   for token in band.get('tokens') or []}
    for stem in ('aura:sith_whispers', 'aura:physical_cold',
                 'aura:sadness', 'aura:hopelessness'):
        if not any(token.startswith(stem) for token in aura_tokens):
            errors.append((name, 'aura_100',
                           f'aura bands must carry {stem}'))
    accord = aura.get('aegis_accord') or {}
    if (legacy_heat(accord.get('heat_gain')) != 50
            or accord.get('custody_floor') != 'Aurek'
            or accord.get('doctrine')
            != 'separate_bearer_and_artifact_alive_first'):
        errors.append((name, 'aura_100',
                       'Accord aura response must be heat 5, '
                       'Aurek floor, alive-first separation'))

    cards = fixture.get('narrator_cards') or []
    card_ids = [c.get('id') for c in cards if isinstance(c, dict)]
    if card_ids != ['artifact_attunement', 'corruption_trigger',
                    'threshold_crossing', 'npc_notice', 'aura_100',
                    'recovery']:
        errors.append((name, 'narrator_cards',
                       'narrator cards must cover attunement, '
                       'trigger, threshold, notice, aura, recovery'))

    def stage_for(value):
        for stage, _sid, low, high, _vis, _heat in expected_stages:
            if low <= value <= high:
                return stage
        return None

    cases = fixture.get('golden_cases') or []
    if len(cases) != 24:
        errors.append((name, 'golden_cases',
                       'golden cases must hold 24 rows'))
    profile_by_id = {p['id']: p for p in profiles
                     if isinstance(p, dict) and 'id' in p}
    for case in cases:
        if not isinstance(case, dict):
            errors.append((name, 'golden_cases',
                           'case must be object'))
            continue
        profile = profile_by_id.get(case.get('artifact'))
        if profile is None:
            errors.append((name, str(case.get('id')),
                           'golden case artifact does not resolve'))
            continue
        expected_end = max(0, min(100, case.get('start', 0)
                                  + case.get('expected_gain', 0)))
        if case.get('expected_end') != expected_end:
            errors.append((name, case.get('id'),
                           'expected_end must clamp start+gain '
                           'to 0-100'))
        if case.get('expected_stage') != stage_for(expected_end):
            errors.append((name, case.get('id'),
                           'expected_stage drifted from the '
                           'threshold table'))
        if (profile['corruption_rule'] == 'none'
                and case.get('expected_gain', 0) > 0):
            errors.append((name, case.get('id'),
                           'benign artifact gains corruption in '
                           'a golden case'))
    if re.search(ARTIFACT_CANON_RE, json.dumps(fixture), re.I):
        errors.append((name, 'canon',
                       'canon lint: the Force, never magic; no '
                       'source titles in game data'))
    return errors


def force_vocabulary_errors(fixture, shipped_counts):
    """A-008 checks; returns [(check, key, message)]. Pure: no I/O.

    shipped_counts maps each FORCE_VOCAB_SHIPPED surface to its
    {'magick': n, 'sorcerer': n} occurrence counts, measured by the
    caller so mutations can simulate a new occurrence (excess) and
    a landed rename (stale record) without touching the tree.
    """
    name = 'force.vocabulary'
    errors = _fixture_envelope_errors(
        fixture, 'force.vocabulary.v1', 'docs/vocabulary.md', name)
    if errors:
        return errors
    rows = fixture['rows']
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            errors.append((name, 'row', 'each row must be an object'))
            continue
        row_id = row.get('id')
        if not isinstance(row_id,str):
            errors.append((name,'id','expected string ID'))
            continue
        if row_id in seen:
            errors.append((name, str(row_id),
                           f'duplicate force vocabulary row {row_id}'))
        seen.add(row_id)
        approved = FORCE_VOCAB_APPROVED.get(row_id)
        if approved is None:
            errors.append((name, str(row_id),
                           f'unknown force vocabulary row {row_id}'))
            continue
        old, new, kind, owner = approved
        if (row.get('old'), row.get('new'), row.get('kind'),
                row.get('owner')) != approved:
            errors.append((name, row_id,
                           f'{row_id} must pin {old!r} -> {new!r} '
                           f'({kind}, {owner}), got '
                           f"{row.get('old')!r} -> {row.get('new')!r} "
                           f"({row.get('kind')}, {row.get('owner')})"))
        if not str(row.get('preserved', '')).strip():
            errors.append((name, row_id,
                           f'{row_id} must state the preserved ID'))
        surfaces = str(row.get('surfaces', '')).split('|')
        if not surfaces or any(s not in FORCE_VOCAB_SHIPPED
                               for s in surfaces):
            errors.append((name, row_id,
                           f'{row_id} surfaces must name shipped '
                           f'surfaces only, got {surfaces}'))
    for row_id in sorted(set(FORCE_VOCAB_APPROVED) - seen):
        errors.append((name, row_id,
                       f'omitted approved vocabulary row {row_id}'))
    cases = fixture.get('alias_cases')
    if not isinstance(cases, list):
        errors.append((name, 'alias_cases',
                       'alias_cases must be a list'))
        cases = []
    seen_cases = set()
    resolve = {(_k,old): new for old, new, _k, _o
               in FORCE_VOCAB_APPROVED.values()}
    for case in cases:
        if not isinstance(case, dict):
            errors.append((name, 'alias_case',
                           'each alias case must be an object'))
            continue
        case_id = case.get('id')
        if not isinstance(case_id,str):
            errors.append((name,'id','expected string ID'))
            continue
        if case_id in seen_cases:
            errors.append((name, str(case_id),
                           f'duplicate alias case {case_id}'))
        seen_cases.add(case_id)
        approved = FORCE_VOCAB_ALIASES.get(case_id)
        if approved is None:
            errors.append((name, str(case_id),
                           f'unknown alias case {case_id}'))
            continue
        field, given, resolved = approved
        if (case.get('field'), case.get('input'),
                case.get('resolved')) != approved:
            errors.append((name, case_id,
                           f'{case_id} must pin {field} {given!r} '
                           f'-> {resolved!r}'))
        if resolve.get((field,given), given) != resolved:
            errors.append((name, case_id,
                           f'{case_id} alias {given!r} does not '
                           f'resolve to {resolved!r}'))
    for case_id in sorted(set(FORCE_VOCAB_ALIASES) - seen_cases):
        errors.append((name, case_id,
                       f'omitted alias case {case_id}'))
    for surface, want in FORCE_VOCAB_SHIPPED.items():
        got = shipped_counts.get(surface)
        if got != want:
            errors.append((name, surface,
                           f'{surface} magick/sorcerer counts are '
                           f'{got}, recorded {want}: a new occurrence '
                           f'breaks the Force lock, a drop means the '
                           f'rename landed and this record is stale'))
    for surface in sorted(set(shipped_counts)
                          - set(FORCE_VOCAB_SHIPPED)):
        errors.append((name, surface,
                       f'unrecorded shipped surface {surface}'))
    return errors


def staged_gate_source(root, rel):
    """Read proposed rows as data. Never patch the running engine."""
    proposal = _read(root, 'test/fixtures/gate_sites_121.patch')
    prefix = 'diff --git a/' + rel + ' '
    part = proposal.partition(prefix)[2].partition('diff --git ')[0]
    return _read(root, rel) + '\n' + '\n'.join(
        line[1:] for line in part.splitlines() if line.startswith('+') and not line.startswith('+++')) + '\n'


def gate_site_errors(sites_src, civic_src, commerce_src, inhabitants_src,
                     seed_loc_ids, catalog, doctrine):
    """Gate site / civic / commerce sibling rows (A-020).

    Every public seed location carries one row in each of the three
    tables; the hidden narrator-only sites carry none. A site row is
    10 strings (name, theme, locals, air, rooms, foes, hazards, boss,
    material, relic) with 6 rooms, listed foe families only (Gate
    generation dereferences familyBodies), and 2-3 hazards in
    name|tell|counter shape. Civic partners/rivals must join the
    doctrine table or ties() crashes; commerce goods are unique and
    no polity supplies itself.
    """
    errors = []
    if not all((sites_src, civic_src, commerce_src, inhabitants_src)):
        return errors  # presence-aware: absent table, absent check

    def err(key, message):
        errors.append(('gate_sites', key, message))

    sites = {}
    for m in re.finditer(r'loc\((\d+)\): Site\((.*?)\)\s*[,}]',
                         sites_src, re.S):
        lid = f'LOC{int(m.group(1)):03d}'
        if lid in sites:
            err(lid, f'{lid} has two gate site rows')
        sites[lid] = re.findall(r"'([^']*)'", m.group(2))
    civic = {}
    for m in re.finditer(r'^  (\d+): Polity\((.*?)\)\s*[,}]',
                         civic_src, re.M | re.S):
        lid = f'LOC{int(m.group(1)):03d}'
        if lid in civic:
            err(lid, f'{lid} has two civic rows')
        civic[lid] = re.findall(r"'([^']*)'", m.group(2))
    commerce = {f'LOC{int(n):03d}': (goods, int(supplier))
                for n, goods, supplier in re.findall(
                    r"^  (\d+): \('([^']+)', (\d+)\),",
                    commerce_src, re.M)}
    if len(re.findall(r"^  (\d+): \('([^']+)', (\d+)\),", commerce_src, re.M)) != len(commerce):
        err('commerce', 'Duplicate commerce key')
    public = {lid for lid in seed_loc_ids if lid not in HIDDEN_SITES}
    for label, keys in (('site', set(sites)), ('civic', set(civic)),
                        ('commerce', set(commerce))):
        if keys != public:
            err(label, f'{label} keys {sorted(keys)} != public seed '
                       f'locations {sorted(public)} (hidden '
                       f'{sorted(HIDDEN_SITES)} stay site-less)')
    families = set(re.findall(r"^  '([^']+)': Body\.",
                              inhabitants_src, re.M))
    seen = {'boss': {}, 'material': {}, 'relic': {}}
    for lid, args in sorted(sites.items()):
        if len(args) != 10 or any(not a.strip() for a in args):
            err(lid, f'{lid} site row is not 10 non-empty strings')
            continue
        (name, theme, locals_, air, rooms, foes, hazards,
         boss, material, relic) = args
        for code in locals_.split():
            if code not in catalog:
                err(lid, f'{lid} local {code} is not a catalog faction')
        room_list = rooms.split('/')
        if len(room_list) != 6 or len(set(room_list)) != 6 or not all(x.strip() for x in room_list):
            err(lid, f'{lid} has {len(room_list)} rooms, want 6 unique')
        foe_list = foes.split('/')
        if not 2 <= len(foe_list) <= 6:
            err(lid, f'{lid} has {len(foe_list)} foe families, want 2-6')
        for foe in foe_list:
            if foe not in families:
                err(lid, f'{lid} foe {foe!r} has no familyBodies row '
                         f'(Gate generation would crash)')
        hazard_list = hazards.split('/')
        if not 2 <= len(hazard_list) <= 3:
            err(lid, f'{lid} has {len(hazard_list)} hazards, want 2-3')
        hazard_names = []
        for hazard in hazard_list:
            parts = hazard.split('|')
            if len(parts) != 3 or any(not p.strip() for p in parts):
                err(lid, f'{lid} hazard {hazard!r} is not '
                         f'name|tell|counter')
            else:
                hazard_names.append(parts[0])
        if len(set(hazard_names)) != len(hazard_names):
            err(lid, f'{lid} hazard names repeat')
        for field, value in (('boss', boss), ('material', material),
                             ('relic', relic)):
            if value in seen[field]:
                err(lid, f'{lid} {field} {value!r} repeats '
                         f'{seen[field][value]}')
            seen[field].setdefault(value, lid)
        if re.search(r'(?i)\bmagic\b|\bvader\b',
                     ' '.join(args)):
            err(lid, f'{lid} site row breaks canon locks')
    for lid, args in sorted(civic.items()):
        if len(args) != 9 or any(not a.strip() for a in args):
            err(lid, f'{lid} civic row is not 9 non-empty strings')
            continue
        partners, rivals = args[2].split(), args[3].split()
        for code in partners + rivals:
            if code not in doctrine:
                err(lid, f'{lid} civic tie {code} has no doctrine row')
        if set(partners) & set(rivals):
            err(lid, f'{lid} civic partners and rivals overlap')
    goods_seen = {}
    for lid, (goods, supplier) in sorted(commerce.items()):
        supplier_id = f'LOC{supplier:03d}'
        if supplier_id not in commerce:
            err(lid, f'{lid} supplier {supplier_id} has no commerce row')
        if supplier_id == lid:
            err(lid, f'{lid} supplies itself')
        if goods in goods_seen:
            err(lid, f'commerce good {goods!r} repeats '
                     f'{goods_seen[goods]}')
        goods_seen.setdefault(goods, lid)
    return errors


# --- A-024 item-sourcing fixtures -------------------------------------
# Nathan directive 2026-12-30: loot pools, starting kits and every other
# item source pulled from the canonical tables, fully enhanced. Ten
# provisional fixtures in test/fixtures/ (no engine read; wiring is
# LENGTH, board A-024): ID-keyed enhanced gate loot pools (1,515 =
# PR #53's 1,429 + 86, every rank x role cell >= 20), starting kits
# (48), faction role loadouts (96), enemy family drops (59 x 4), Aegis
# issue/contraband, quest reward bands (18), vendor stock (10 profiles,
# 34 locations, 1,459 pool refs), artifact placement (75/75), mod
# acquisition (107/107) and consumable/material sourcing (67 + 33).
# Internal checks (counts, coverage floors, duplicates, kit legality,
# tier caps from embedded rows) always run. Canonical resolution,
# named/legendary exclusion, tier bands and weight recomputation run
# when the pinned sheet export carries the post-#54 canonical counts
# (SOURCING_CANON_COUNTS); on an older pin check() reports the
# resolution half as skipped, per the presence-aware convention above,
# rather than failing CI for an unmerged PR. Merge order: after #54.
SOURCING_FIXTURES = (
    'gate_loot_pools.idkeyed.v1', 'starting_kits.v1',
    'faction_role_loadouts.v1', 'enemy_family_drops.v1',
    'aegis_issue_contraband.v1', 'quest_reward_bands.v1',
    'vendor_stock.v1', 'artifact_placement.v1',
    'mod_acquisition.v1', 'sourcing.v1')
SOURCING_CANON_COUNTS = {
    'SGR_Weapons': 233, 'SGR_Armor': 98, 'SGR_Accessories': 68,
    'SGR_Consumables': 67, 'SGR_Materials': 33, 'SGR_Mods': 107,
    'SGR_Crafting': 467}
# Canonical anomalies that pre-date these fixtures, recorded as checked
# findings, never waived: when canonical data is present the validator
# fails if a finding stops being accurate, so the record cannot
# fossilize. Nathan/ChatGPT own each disposition (board A-024).
SOURCING_FINDINGS = {
    # A-025 retired both legendary crafting routes. Neither may return.
    # Fixture treats both as loot-only; sheet untouched.
    'legendary_mod_recipes': (),
    # Recipes whose result is a dropped duplicate generic (Nathan's
    # open duplicate call; registry is name-keyed without them).
    'dropped_duplicate_recipes': ('RCP-0079', 'RCP-0158', 'RCP-0259'),
    'dropped_duplicates': ('WPN-2001', 'WPN-3001', 'WPN-3002'),
    # Pinned mod sockets absent from host AllowedAffixes (15).
    'socket_mismatches': 15,
    # Materials no recipe consumes: MAT-3004, MAT-1009, MAT-2008.
    'unused_materials': ('MAT-1009', 'MAT-2008', 'MAT-3004'),
    # Desk STOCK: 131 of 138 engine names have no canonical ID, by
    # design (desk-exclusive, name-keyed); 7 resolve by name.
    'desk_stock_idless': 131,
    # Canonical gap, no pool clause can fix: unnamed S armor and
    # accessories are 0 and the 11 unnamed S weapons are heavy/sniper
    # only, so S/EX Anchor and Guardian pools hold 0 S-tier entries.
    's_ex_anchor_guardian_s_tier': 0,
}
_SOURCING_TIER = {t: i for i, t in enumerate('EDCBAS')}


def _sourcing_refs(fx):
    """Yield (where, item dict) for every embedded kit-style reference."""
    for kit in fx['starting_kits.v1'].get('kits', []):
        for part in ('hands', 'worn', 'consumables'):
            for item in kit.get(part, []):
                yield kit.get('kit_id', 'starting_kit'), item
    for row in fx['faction_role_loadouts.v1'].get('loadouts', []):
        for part in ('hands', 'worn', 'consumables'):
            for item in row.get(part, []):
                yield row.get('loadout_id', 'loadout'), item
    for fam in fx['enemy_family_drops.v1'].get('families', []):
        for item in fam.get('drops', []):
            yield 'family:' + str(fam.get('family')), item
    aegis = fx['aegis_issue_contraband.v1']
    for row in aegis.get('issue_kits', []):
        for part in ('hands', 'worn', 'consumables'):
            for item in row.get(part, []):
                yield 'aegis:' + str(row.get('role')), item
    for row in aegis.get('contraband_by_custody', []):
        for item in row.get('items', []):
            yield 'contraband:' + str(row.get('custody_class')), item
    for row in aegis.get('gang_specialties', []):
        for item in row.get('specialty_items', []):
            yield 'gang:' + str(row.get('gang')), item
    quest = fx['quest_reward_bands.v1']
    for band in quest.get('bands', []):
        for item in band.get('items', []):
            yield 'reward:%s/%s' % (band.get('tier'),
                                    band.get('theme')), item
    for row in quest.get('desk_signature_canonical_suggestions', []):
        yield 'desk:' + str(row.get('faction')), \
            row.get('canonical_suggestion', {})


def sourcing_errors(fx, canon=None, recipes=None, loc_ids=None):
    """A-024 checks; returns [(check, key, message)]. Pure: no I/O.

    fx maps SOURCING_FIXTURES names to parsed fixture documents.
    canon, when given, maps canonical ID -> {name, tier, sheet, tags}
    (tags a list) from the pinned sheet export; recipes maps
    RecipeID -> result ItemID. Without canon only the internal
    checks run (see the A-024 header comment).
    """
    name = 'item.sourcing'
    errors = []

    def err(key, message):
        errors.append((name, str(key), message))

    def resolve(where, item_id, item_name=None, item_tier=None):
        if canon is None:
            return None
        row = canon.get(item_id)
        if row is None:
            err(item_id, '%s: orphan ID %s resolves in no canonical '
                'table' % (where, item_id))
            return None
        if item_name is not None and row['name'] != item_name:
            err(item_id, '%s: %s name %r != canonical %r'
                % (where, item_id, item_name, row['name']))
        if item_tier is not None and row['tier'] != item_tier:
            err(item_id, '%s: %s tier %s != canonical %s'
                % (where, item_id, item_tier, row['tier']))
        return row

    for fixture_name in SOURCING_FIXTURES:
        if not isinstance(fx.get(fixture_name), dict):
            err(fixture_name, 'fixture %s.json missing or not an object'
                % fixture_name)
    if errors:
        return errors

    # --- gate loot pools, ID-keyed and enhanced -----------------------
    loot = fx['gate_loot_pools.idkeyed.v1']
    pools = loot.get('pools', {})
    bands = loot.get('meta', {}).get('tier_bands', {})
    ranks = ['E', 'D', 'C', 'B', 'A', 'S', 'EX']
    roles = ['Anchor', 'Hunter', 'Control', 'Elite', 'Guardian']
    if sorted(pools) != sorted(ranks) or any(
            sorted(pools.get(r, {})) != sorted(roles) for r in ranks):
        err('loot.cells', 'loot pools must be the 7 ranks x 5 roles')
    total, pooled = 0, set()
    for rank in ranks:
        for role in roles:
            entries = pools.get(rank, {}).get(role, [])
            total += len(entries)
            if len(entries) < 20:
                err('loot.floor', 'pool %s/%s has %d entries (< 20 floor)'
                    % (rank, role, len(entries)))
            ids = [e.get('id') for e in entries]
            if len(set(ids)) != len(ids) or None in ids:
                err('loot.dup', 'pool %s/%s has duplicate or ID-less '
                    'entries' % (rank, role))
            for entry in entries:
                pooled.add(entry.get('id'))
                if not entry.get('name') or not isinstance(
                        entry.get('weight'), int) \
                        or entry['weight'] <= 0:
                    err(entry.get('id'), 'pool %s/%s entry %r lacks '
                        'name/positive weight' % (rank, role, entry))
                    continue
                row = resolve('pool %s/%s' % (rank, role),
                              entry['id'], entry['name'])
                if row is None:
                    continue
                if 'legendary' in row['tags']:
                    err(entry['id'], 'named/legendary %s pooled in %s/%s'
                        % (entry['id'], rank, role))
                if row['tier'] not in bands.get(rank, []):
                    err(entry['id'], '%s tier %s outside %s band %s'
                        % (entry['id'], row['tier'], rank,
                           bands.get(rank)))
                rarity = row.get('rarity') or next(
                    (t for t in row['tags'] if t in
                     ('common', 'uncommon', 'rare')), None)
                if rank == 'EX' and rarity != 'rare':
                    err(entry['id'], 'EX pool %s entry %s rarity %r '
                        '!= rare' % (role, entry['id'], rarity))
                if rarity in ('common', 'uncommon', 'rare'):
                    dist = _SOURCING_TIER['S' if rank == 'EX' else rank] \
                        - _SOURCING_TIER[row['tier']]
                    rarity_w = ({'common': 3, 'uncommon': 2, 'rare': 1}
                                if rank in ('E', 'D', 'C') else
                                {'common': 1, 'uncommon': 2,
                                 'rare': 3})[rarity]
                    want = {0: 10, 1: 5, 2: 2}.get(dist, 0) * rarity_w
                    if entry['weight'] != want:
                        err(entry['id'], 'pool %s/%s %s weight %d != '
                            'recomputed %d' % (rank, role, entry['id'],
                                               entry['weight'], want))
    if total != 1515:
        err('loot.total', 'enhanced pools hold %d entries != 1515 '
            '(1429 + 86)' % total)
    if canon is not None:
        dropped = set(SOURCING_FINDINGS['dropped_duplicates'])
        for item_id, row in canon.items():
            if row['sheet'] in ('SGR_Weapons', 'SGR_Armor',
                                'SGR_Accessories') \
                    and 'legendary' not in row['tags'] \
                    and item_id not in dropped \
                    and item_id not in pooled:
                err(item_id, 'unnamed %s pooled nowhere (unreachable)'
                    % item_id)
        for rank in ('S', 'EX'):
            for role in ('Anchor', 'Guardian'):
                s_tier = sum(
                    1 for e in pools[rank][role]
                    if canon.get(e['id'], {}).get('tier') == 'S')
                if s_tier != SOURCING_FINDINGS[
                        's_ex_anchor_guardian_s_tier']:
                    err('loot.s_gap', '%s/%s now holds %d S-tier '
                        'entries; SOURCING_FINDINGS canonical-gap '
                        'record is stale, re-review A-024'
                        % (rank, role, s_tier))

    # --- kits, loadouts, drops, Aegis, quest bands --------------------
    def check_hands(hands, where, cap):
        if len(hands) > 2:
            err(where, '%s holds %d hand items (> 2)' % (where,
                                                         len(hands)))
        ids = [h.get('item_id') for h in hands]
        if len(set(ids)) != len(ids):
            err(where, '%s repeats a hand item; dual wield needs two '
                'distinct either-hand weapons' % where)
        for hand in hands:
            if hand.get('sheet') != 'SGR_Weapons':
                err(hand.get('item_id'), '%s hand item %s is not a '
                    'weapon' % (where, hand.get('item_id')))
            if hand.get('equip_slot') == 'two_handed' \
                    and len(hands) != 1:
                err(hand.get('item_id'), 'two-handed %s in %s must '
                    'occupy both hands alone'
                    % (hand.get('item_id'), where))
            if hand.get('equip_slot') == 'either_hand' \
                    and hand.get('hand') != 'either':
                err(hand.get('item_id'), 'either-hand %s in %s lacks '
                    'hand=either' % (hand.get('item_id'), where))
            if _SOURCING_TIER.get(hand.get('tier'), 9) \
                    > _SOURCING_TIER[cap]:
                err(hand.get('item_id'), '%s tier %s over cap %s in %s'
                    % (hand.get('item_id'), hand.get('tier'), cap,
                       where))

    kits = fx['starting_kits.v1'].get('kits', [])
    if len(kits) != 48 or len({(k.get('faction'), k.get('variant'))
                               for k in kits}) != 48 \
            or len({k.get('faction') for k in kits}) != 24:
        err('starting_kits', 'starting kits must cover 24 factions x '
            '2 variants (48)')
    for kit in kits:
        check_hands(kit.get('hands', []), kit.get('kit_id'), 'D')
        if not kit.get('consumables'):
            err(kit.get('kit_id'), 'starting kit %s grants no '
                'consumables' % kit.get('kit_id'))
        for item in kit.get('worn', []) + kit.get('consumables', []):
            if _SOURCING_TIER.get(item.get('tier'), 9) \
                    > _SOURCING_TIER['D']:
                err(item.get('item_id'), 'starting kit %s item %s '
                    'tier %s over D cap' % (kit.get('kit_id'),
                                            item.get('item_id'),
                                            item.get('tier')))
        for item in kit.get('consumables', []):
            if item.get('sheet') != 'SGR_Consumables':
                err(item.get('item_id'), 'starting kit %s consumable '
                    '%s is not from SGR_Consumables'
                    % (kit.get('kit_id'), item.get('item_id')))
    loadouts = fx['faction_role_loadouts.v1'].get('loadouts', [])
    if len(loadouts) != 96 or len({(r.get('faction'), r.get('stage'))
                                   for r in loadouts}) != 96:
        err('loadouts', 'faction role loadouts must cover 24 factions '
            'x 4 stages (96)')
    for row in loadouts:
        check_hands(row.get('hands', []), row.get('loadout_id'),
                    row.get('max_tier', 'E'))
        if row.get('stage') in ('veteran', 'leadership') \
                and len(row.get('hands', [])) != 2:
            err(row.get('loadout_id'), '%s %s loadout must carry a '
                'dual-wield pair' % (row.get('loadout_id'),
                                     row.get('stage')))
    families = fx['enemy_family_drops.v1'].get('families', [])
    if len(families) != 59 or len({f.get('family')
                                   for f in families}) != 59:
        err('family_drops', 'enemy family drops must cover 59 families')
    for fam in families:
        drops = fam.get('drops', [])
        if len(drops) != 4 or sum(d.get('weight', 0)
                                  for d in drops) != 100:
            err(fam.get('family'), 'family %s must hold 4 drops with '
                'weights summing to 100' % fam.get('family'))
        for item in drops:
            if _SOURCING_TIER.get(item.get('tier'), 9) \
                    > _SOURCING_TIER['C']:
                err(item.get('item_id'), 'family drop %s tier %s over '
                    'C flavour cap' % (item.get('item_id'),
                                       item.get('tier')))
    aegis = fx['aegis_issue_contraband.v1']
    if len(aegis.get('issue_kits', [])) != 8 \
            or [c.get('custody_class') for c in
                aegis.get('contraband_by_custody', [])] != \
            ['Cresh', 'Besh', 'Aurek', 'Aurek-Sealed'] \
            or len(aegis.get('gang_specialties', [])) != 7:
        err('aegis', 'Aegis fixture must hold 8 issue roles, 4 custody '
            'classes in order and 7 gang specialties')
    for row in aegis.get('issue_kits', []):
        check_hands(row.get('hands', []), 'aegis:' + str(row.get('role')),
                    row.get('max_tier', 'E'))
    quest = fx['quest_reward_bands.v1']
    bands_q = quest.get('bands', [])
    if len(bands_q) != 18 or len({(b.get('tier'), b.get('theme'))
                                  for b in bands_q}) != 18:
        err('quest_bands', 'quest reward bands must cover 6 tiers x 3 '
            'themes (18)')
    for band in bands_q:
        for item in band.get('items', []):
            if item.get('tier') != band.get('tier'):
                err(item.get('item_id'), 'reward band %s/%s item %s '
                    'tier %s != band tier' % (band.get('tier'),
                                              band.get('theme'),
                                              item.get('item_id'),
                                              item.get('tier')))
            row = resolve('reward band', item.get('item_id'),
                          item.get('name'), item.get('tier'))
            if row is not None and ('legendary' in row['tags']
                                    or 'loot_only' in row['tags']):
                err(item.get('item_id'), 'named/loot-only %s in quest '
                    'reward band' % item.get('item_id'))
    if len(quest.get('desk_signature_canonical_suggestions', [])) != 24:
        err('desk_suggestions', 'desk signature suggestions must cover '
            '24 factions')
    for where, item in _sourcing_refs(fx):
        resolve(where, item.get('item_id'), item.get('name'),
                item.get('tier'))

    # --- vendor stock ---------------------------------------------------
    vendor = fx['vendor_stock.v1']
    profiles = vendor.get('profiles', [])
    profile_ids = {p.get('id') for p in profiles}
    if len(profiles) != 10:
        err('vendor.profiles', 'vendor stock must hold 10 profiles')
    pool_refs = 0
    for profile in profiles:
        cap = profile.get('tier_cap', 'E')
        for kind, ids in profile.get('pool', {}).items():
            pool_refs += len(ids)
            if len(set(ids)) != len(ids):
                err(profile.get('id'), 'vendor profile %s/%s repeats '
                    'pool IDs' % (profile.get('id'), kind))
            for item_id in ids:
                row = resolve('vendor %s/%s' % (profile.get('id'), kind),
                              item_id)
                if row is None:
                    continue
                if 'legendary' in row['tags'] or row['tier'] == 'S':
                    err(item_id, 'named/S-tier %s in vendor pool %s'
                        % (item_id, profile.get('id')))
                if _SOURCING_TIER[row['tier']] > _SOURCING_TIER[cap]:
                    err(item_id, '%s tier %s over %s cap %s'
                        % (item_id, row['tier'], profile.get('id'), cap))
                if profile.get('id') != 'black_market' and (
                        'illicit' in row['tags']
                        or 'illegal' in row['tags']):
                    err(item_id, 'illicit/illegal %s in open vendor '
                        'pool %s' % (item_id, profile.get('id')))
                if kind == 'mods' and not item_id.startswith('WVM-'):
                    err(item_id, 'non-WVM mod %s in vendor pool %s'
                        % (item_id, profile.get('id')))
    if pool_refs != 1459:
        err('vendor.refs', 'vendor pools hold %d refs != 1459'
            % pool_refs)
    rows = vendor.get('rows', [])
    if len(rows) != 34 or len({r.get('loc_id') for r in rows}) != 34:
        err('vendor.rows', 'vendor stock must bind all 34 locations '
            'exactly once')
    for row in rows:
        if loc_ids is not None and row.get('loc_id') not in loc_ids:
            err(row.get('loc_id'), 'vendor row LOC %s is not a seed '
                'location' % row.get('loc_id'))
        if row.get('profile') not in profile_ids or any(
                extra not in profile_ids
                for extra in row.get('extra_profiles', [])):
            err(row.get('loc_id'), 'vendor row %s names an unknown '
                'profile' % row.get('loc_id'))
        if str(row.get('vendor_class', '')).startswith('no_vendor') \
                and row.get('profile') != 'no_vendor':
            err(row.get('loc_id'), 'no_vendor location %s carries a '
                'stock profile' % row.get('loc_id'))

    # --- artifact placement ---------------------------------------------
    artifacts = fx['artifact_placement.v1'].get('rows', [])
    if len(artifacts) != 75 or len({r.get('id')
                                    for r in artifacts}) != 75:
        err('artifacts', 'artifact placement must cover 75 artifacts '
            'exactly once')
    for row in artifacts:
        if row.get('vendor_allowed') is not False \
                or row.get('craftable') is not False:
            err(row.get('id'), 'artifact %s must be neither vendor '
                'stock nor craftable' % row.get('id'))
        rule = row.get('corruption_rule', '')
        if rule != 'none' and not str(rule).startswith('drift_if_'):
            err(row.get('id'), 'artifact %s corruption rule %r is not '
                'provenance-based (none / drift_if_*)'
                % (row.get('id'), rule))
        if 'aff_CRP' in str(row.get('tags', '')):
            err(row.get('id'), 'artifact %s carries aff_CRP template '
                'tag' % row.get('id'))
        if not row.get('placement_class') \
                or not row.get('custody_class'):
            err(row.get('id'), 'artifact %s lacks placement/custody '
                'class' % row.get('id'))
        if loc_ids is not None and row.get('loc_id') not in loc_ids:
            err(row.get('id'), 'artifact %s placement LOC %s is not a '
                'seed location' % (row.get('id'), row.get('loc_id')))
        resolve('artifact placement', row.get('id'), row.get('name'),
                row.get('tier')) if canon is not None and any(
                    r['sheet'] == 'SGR_Sith_Artifacts'
                    for r in canon.values()) else None

    # --- mod acquisition --------------------------------------------------
    mods = fx['mod_acquisition.v1'].get('rows', [])
    if len(mods) != 107 or len({r.get('id') for r in mods}) != 107:
        err('mods', 'mod acquisition must cover 107 mods exactly once')
    mismatches = 0
    for row in mods:
        if not row.get('sources'):
            err(row.get('id'), 'mod %s has no acquisition source'
                % row.get('id'))
        protected = row.get('legendary')
        if canon is not None:
            protected = 'legendary' in canon.get(row.get('id'), {}).get('tags', [])
            if protected is not row.get('legendary'):
                err(row.get('id'), 'mod legendary flag disagrees with canonical tags')
        if protected and (row.get('recipe_id') is not None or
                row.get('sources') != ['loot_only_hand_placed']
                or row.get('vendor_allowed') or row.get('craftable')):
            err(row.get('id'), 'legendary mod %s is not loot-only in '
                'the fixture' % row.get('id'))
        if str(row.get('id', '')).startswith('ENC-') and (
                row.get('vendor_allowed') or row.get('craftable')):
            err(row.get('id'), 'enhancement currency %s must be '
                'neither vendor stock nor craftable' % row.get('id'))
        if row.get('socket_in_host_affixes') is False:
            mismatches += 1
        resolve('mod acquisition', row.get('id'), row.get('name'),
                row.get('tier'))
        if row.get('host_id'):
            resolve('mod host', row['host_id'])
        if recipes is not None and row.get('recipe_id') \
                and recipes.get(row['recipe_id']) != row.get('id'):
            err(row.get('id'), 'mod %s recipe %s has the wrong output'
                % (row.get('id'), row['recipe_id']))
    if mismatches != SOURCING_FINDINGS['socket_mismatches']:
        err('mods.sockets', '%d pinned mod sockets miss host affixes '
            '!= recorded finding %d; re-review A-024'
            % (mismatches, SOURCING_FINDINGS['socket_mismatches']))

    # --- consumable / material sourcing -----------------------------------
    sourcing = fx['sourcing.v1']
    consumables = sourcing.get('consumables', [])
    materials = sourcing.get('materials', [])
    if len(consumables) != 67 or len(materials) != 33:
        err('sourcing.counts', 'sourcing must cover 67 consumables '
            'and 33 materials')
    for row in consumables + materials:
        resolve('sourcing', row.get('id'), row.get('name'),
                row.get('tier'))
        if recipes is not None and row.get('recipe_id') \
                and recipes.get(row['recipe_id']) != row.get('id'):
            err(row.get('id'), 'sourcing row %s recipe %s is not '
                'canonical' % (row.get('id'), row['recipe_id']))
        if loc_ids is not None:
            for loc in row.get('loc_ids', []):
                if loc not in loc_ids:
                    err(row.get('id'), 'sourcing row %s LOC %s is not '
                        'a seed location' % (row.get('id'), loc))
    unused = tuple(sorted(r.get('id') for r in materials
                          if r.get('used_in_recipes') == 0))
    if unused != SOURCING_FINDINGS['unused_materials']:
        err('sourcing.unused', 'materials unused by any recipe %s != '
            'recorded finding %s; re-review A-024'
            % (unused, SOURCING_FINDINGS['unused_materials']))

    # --- completeness + findings against canonical data -------------------
    if canon is not None:
        by_sheet = {}
        for item_id, row in canon.items():
            by_sheet.setdefault(row['sheet'], set()).add(item_id)
        for sheet, fixture_ids in (
                ('SGR_Mods', {r.get('id') for r in mods}),
                ('SGR_Consumables', {r.get('id') for r in consumables}),
                ('SGR_Materials', {r.get('id') for r in materials})):
            if fixture_ids != by_sheet.get(sheet, set()):
                err(sheet, 'fixture IDs do not match canonical %s '
                    'exactly (missing %s, extra %s)'
                    % (sheet,
                       sorted(by_sheet.get(sheet, set()) - fixture_ids),
                       sorted(fixture_ids - by_sheet.get(sheet, set()))))
        if by_sheet.get('SGR_Sith_Artifacts') and {
                r.get('id') for r in artifacts} \
                != by_sheet['SGR_Sith_Artifacts']:
            err('SGR_Sith_Artifacts', 'artifact placement IDs do not '
                'match the canonical artifact sheet exactly')
    if canon is not None and recipes is not None:
        legendary_recipes = tuple(sorted(
            rid for rid, item_id in recipes.items()
            if 'legendary' in canon.get(item_id, {}).get('tags', [])))
        if legendary_recipes != SOURCING_FINDINGS[
                'legendary_mod_recipes']:
            err('crafting.legendary', 'legendary-result recipes %s != '
                'recorded finding %s; named loot-only re-review (A-024)'
                % (legendary_recipes,
                   SOURCING_FINDINGS['legendary_mod_recipes']))
        dropped_recipes = tuple(sorted(
            rid for rid, item_id in recipes.items()
            if item_id in SOURCING_FINDINGS['dropped_duplicates']))
        if dropped_recipes != SOURCING_FINDINGS[
                'dropped_duplicate_recipes']:
            err('crafting.dropped', 'recipes pointing at dropped '
                'duplicate IDs %s != recorded finding %s; re-review '
                'A-024' % (dropped_recipes,
                           SOURCING_FINDINGS[
                               'dropped_duplicate_recipes']))
    return errors



def check(root):
    root = Path(root)
    rep = Report()

    seed = json.loads(_read(root, 'assets/seed.json'))
    npcs, locations = seed['npcs'], seed['locations']
    loc_ids = [row['location_id'] for row in locations]
    loc_names = {row['name'] for row in locations}
    names = json.loads(_read(root, 'tools/faction_names.json'))
    catalog_src = _read(root, 'lib/core/npc_catalog.dart')
    catalog = set(_dart_map_keys(catalog_src, r'^  "([A-Z]{4})":'))
    doctrine_src = _read(root, 'lib/core/factions.dart')
    doctrine = set(_dart_map_keys(doctrine_src, r"^  '([A-Z]{4})':"))
    sites_src = _read(root, 'lib/core/sites.dart')
    civic_src = _read(root, 'lib/core/civic.dart')
    gear_src = _read(root, 'tools/faction_gear.py')
    progression_src = _read(root, 'tools/progression.py')
    bank_src = _read(root, 'lib/core/story_bank.dart')
    forge_src = _read(root, 'lib/core/story_forge.dart')

    # --- seed NPCs -----------------------------------------------------
    species_match = re.search(r'const species = \[(.*?)\];',
                              catalog_src, re.S)
    catalog_species = set(re.findall(r'"([^"]+)"', species_match.group(1))) \
        if species_match else set()
    species_review_used = set()
    voices = set()
    seen_ids, seen_names = set(), {}
    for npc in npcs:
        nid = npc['npc_id']
        voice = ' '.join(npc.get('dialogue_voice','').split()).casefold()
        if not voice or voice in voices:
            rep.error('seed.voice', nid, f'{nid} missing or repeated voice')
        voices.add(voice)
        if nid in seen_ids:
            rep.error('seed.duplicate_id', nid, f'duplicate npc_id {nid}')
        seen_ids.add(nid)
        if npc['name'] in seen_names:
            rep.error('seed.duplicate_name', npc['name'],
                      f"{npc['name']} is both {seen_names[npc['name']]} "
                      f"and {nid}")
        seen_names.setdefault(npc['name'], nid)
        if not npc['key_traits'].strip():
            rep.error('seed.key_traits', nid, f'{nid} has empty key_traits')
        if not npc['loc_id'].strip():
            rep.error('seed.loc_id', nid, f'{nid} has empty loc_id')
        elif npc['loc_id'] not in loc_ids:
            rep.error('seed.loc_id', nid,
                      f"{nid} loc_id {npc['loc_id']} is not a location")
        if npc['faction_id'] not in catalog:
            rep.error('seed.faction', nid,
                      f"{nid} faction_id {npc['faction_id']!r} does not "
                      f'join the faction catalog')
        if not npc['species'].strip():
            rep.error('seed.species', nid, f'{nid} has empty species')
        elif npc['species'] in catalog_species:
            pass
        elif npc['species'] in SPECIES_REVIEW:
            species_review_used.add(npc['species'])
        else:
            rep.error('seed.species_join', nid,
                      f"{nid} species {npc['species']!r} joins neither "
                      f'the catalog pool nor SPECIES_REVIEW')
        voice = npc['dialogue_voice'].strip()
        if not voice or voice == '-':
            rep.error('seed.voice', nid, f'{nid} has no dialogue_voice')

    for species_name in sorted(set(SPECIES_REVIEW) - species_review_used):
        rep.error('seed.species_review', species_name,
                  f'SPECIES_REVIEW record {species_name!r} is stale: no '
                  f'seed NPC carries it')
    for species_name in sorted(set(SPECIES_REVIEW) & catalog_species):
        rep.error('seed.species_review', species_name,
                  f'SPECIES_REVIEW record {species_name!r} duplicates '
                  f'the catalog pool; remove the record')

    # --- locations -----------------------------------------------------
    if len(loc_ids) != len(set(loc_ids)):
        rep.error('location.duplicate_id', 'locations',
                  'duplicate location_id in seed')
    site_keys = {f'LOC{int(n):03d}' for n in
                 re.findall(r'loc\((\d+)\): Site\(', sites_src)}
    civic_keys = {f'LOC{int(n):03d}' for n in
                  re.findall(r'^  (\d+): Polity\(', civic_src, re.M)}
    housed = {npc['loc_id'] for npc in npcs if npc['loc_id'].strip()}
    for lid in loc_ids:
        if lid not in site_keys and lid not in housed:
            rep.error('location.unused', lid,
                      f'{lid} has no gate site and no seed NPCs')
    for lid in sorted(site_keys | civic_keys):
        if lid not in loc_ids:
            rep.error('location.undefined', lid,
                      f'{lid} has a site/civic row but no seed location')
    # Location lore is narrator-fed for every seed location, so a thin
    # or duplicated note is a content hole, not a style choice.
    lore_seen = {}
    for row in locations:
        lore = row.get('key_lore_notes', '').strip()
        if len(lore) < 150:
            rep.error('location.lore', row['location_id'],
                      f"{row['location_id']} key_lore_notes is "
                      f'{len(lore)} chars, want at least 150')
        if lore in lore_seen:
            rep.error('location.lore', row['location_id'],
                      f"{row['location_id']} lore duplicates "
                      f'{lore_seen[lore]}')
        lore_seen.setdefault(lore, row['location_id'])
        if re.search(r'(?i)\bmagic\b|\bvader\b', lore):
            rep.error('location.lore', row['location_id'],
                      f"{row['location_id']} lore breaks canon locks "
                      f'(the Force, never magic; no Vader labels)')
    for lid in ('LOC032', 'LOC033'):
        row = next((r for r in locations if r['location_id'] == lid), None)
        if row is not None and 'Do not teleport' not in \
                row.get('key_lore_notes', ''):
            rep.error('location.secrecy', lid,
                      f'{lid} lore lost its do-not-teleport secrecy note')

    # --- sites / civic -------------------------------------------------
    if site_keys != civic_keys:
        rep.error('site.civic_keys', 'sites',
                  f'site keys {sorted(site_keys)} != civic keys '
                  f'{sorted(civic_keys)}')
    for m in re.finditer(r"loc\((\d+)\): Site\(\s*'[^']+',\s*'[^']*',"
                         r"\s*'([^']*)'", sites_src):
        for code in m.group(2).split():
            if code not in catalog:
                rep.error('site.locals', f'LOC{int(m.group(1)):03d}',
                          f'site local {code} is not a catalog faction')
    for m in re.finditer(r'Polity\((.*?)\)\s*[,}]', civic_src, re.S):
        args = re.findall(r"'([^']*)'", m.group(1))
        if len(args) >= 4:
            for code in args[2].split() + args[3].split():
                if code not in doctrine:
                    rep.error('civic.ties', code,
                              f'civic partner/rival {code} has no doctrine '
                              f'row (civic ties() would crash)')

    for name, key, detail in gate_site_errors(
            staged_gate_source(root, 'lib/core/sites.dart'),
            staged_gate_source(root, 'lib/core/civic.dart'),
            staged_gate_source(root, 'lib/core/network.dart'),
            _read(root, 'lib/core/inhabitants.dart'), loc_ids, catalog, doctrine):
        rep.error(name, key, detail)

    # --- faction coverage ----------------------------------------------
    present = {npc['faction_id'] for npc in npcs}
    for code in sorted(catalog - {'NONE'}):
        if code not in present:
            rep.error('faction.coverage', code,
                      f'{code} has no seed NPCs')
    for code in sorted(names):
        if code not in catalog:
            rep.error('faction.names', code,
                      f'{code} in faction_names.json but not the catalog')
    # Doctrine coverage: bids()/gate orders iterate Doctrine keys only,
    # so a catalog faction without a Doctrine row never bids.
    for code in sorted(catalog - {'NONE'}):
        if code not in doctrine:
            rep.error('faction.doctrine', code,
                      f'{code} is in the catalog but has no Doctrine row '
                      f'(it can never bid or receive gate orders)')
    for code in sorted(doctrine):
        if code not in catalog:
            rep.error('faction.doctrine', code,
                      f'{code} has a Doctrine row but no catalog entry')
        if code not in names:
            rep.error('faction.doctrine', code,
                      f'{code} has a Doctrine row but no faction name')

    # --- gear ----------------------------------------------------------
    signatures = _py_literal(gear_src, 'SIGNATURES') or {}
    catalog_gear = _py_literal(gear_src, 'CATALOG') or {}
    base_gear = _py_literal(progression_src, 'GEAR') or {}
    item_names = {}
    bonus_by_name = {}
    for source, rows in (('GEAR', [(None, (n,) + tuple(v))
                                   for n, v in base_gear.items()]),
                         ('SIGNATURES', [(f, tuple(v))
                                         for f, v in signatures.items()]),
                         ('CATALOG', [(f, tuple(v)) for f, items
                                      in catalog_gear.items()
                                      for v in items])):
        for faction, row in rows:
            name, slot, effect, bonus = row[:4]
            if name in item_names:
                rep.error('gear.duplicate_name', name,
                          f'{name} defined in {item_names[name]} and '
                          f'{source}')
            item_names.setdefault(name, source)
            bonus_by_name.setdefault(name, bonus)
            if slot not in SLOTS:
                rep.error('gear.slot', name, f'{name} slot {slot!r} invalid')
            if effect not in EFFECTS:
                rep.error('gear.effect', name,
                          f'{name} effect {effect!r} invalid')
            if not isinstance(bonus, int) or not 1 <= bonus <= 15:
                rep.error('gear.bonus', name,
                          f'{name} bonus {bonus!r} outside 1..15')
            if faction is not None and faction not in names:
                rep.error('gear.faction', name,
                          f'{name} desk faction {faction} unknown')
            if source == 'CATALOG':
                price, minimum = row[4], row[5]
                if not isinstance(price, int) or price <= 0:
                    rep.error('gear.price', name,
                              f'{name} price {price!r} not positive')
                if minimum not in STANDING_GATES:
                    rep.error('gear.standing', name,
                              f'{name} standing gate {minimum!r} is not a '
                              f'faction tier threshold')
    for code in sorted(names):
        if code not in signatures and code not in catalog_gear:
            rep.error('gear.desk', code, f'{code} desk sells nothing')

    # --- gear registry + gate loot pools (presence-aware) ----------------
    registry = {}
    reg_text = _read(root, 'assets/gear_registry.json')
    pool_text = _read(root, 'assets/gate_loot_pools.json')
    if not reg_text and not pool_text:
        rep.skipped.append('gear registry/loot pools (assets absent)')
    elif not reg_text or not pool_text:
        rep.error('registry.pair', 'assets',
                  'gear_registry.json and gate_loot_pools.json must '
                  'ship together; only one is present')
    else:
        reg_doc, reg_dupes = _json_no_dupes(reg_text)
        for key in reg_dupes:
            rep.error('registry.duplicate_key', key,
                      f'duplicate JSON key {key!r} in gear_registry.json '
                      f'(name-keyed table would silently overwrite)')
        registry = reg_doc.get('gear', {})
        meta = reg_doc.get('meta', {})
        if meta.get('entries') not in (None, len(registry)):
            rep.error('registry.count', 'meta',
                      f"meta.entries {meta.get('entries')} != "
                      f'{len(registry)} registry items')
        ladder = meta.get('bonus_ladder', {})
        bump = meta.get('named_bonus_bump', 0)
        seen_item_ids = {}
        for name, row in registry.items():
            if name in item_names:
                rep.error('gear.duplicate_name', name,
                          f'{name} defined in {item_names[name]} and '
                          f'REGISTRY (name-keyed gear would shadow)')
            item_names.setdefault(name, 'REGISTRY')
            bonus_by_name.setdefault(name, row.get('bonus'))
            iid = row.get('id', '')
            if iid in seen_item_ids:
                rep.error('registry.duplicate_id', iid,
                          f'registry id {iid} used by '
                          f'{seen_item_ids[iid]} and {name}')
            seen_item_ids.setdefault(iid, name)
            if row.get('slot') not in SLOTS | {'either'}:
                rep.error('registry.slot', name,
                          f"{name} slot {row.get('slot')!r} invalid")
            if row.get('effect') not in EFFECTS:
                rep.error('registry.effect', name,
                          f"{name} effect {row.get('effect')!r} invalid")
            if row.get('tier') not in TIERS:
                rep.error('registry.tier', name,
                          f"{name} tier {row.get('tier')!r} not in E-S")
            if row.get('rarity') not in RARITIES:
                rep.error('registry.rarity', name,
                          f"{name} rarity {row.get('rarity')!r} invalid")
            if row.get('grade') not in GRADES:
                rep.error('registry.grade', name,
                          f"{name} grade {row.get('grade')!r} invalid")
            bonus = row.get('bonus')
            if not isinstance(bonus, int) or not 1 <= bonus <= 15:
                rep.error('registry.bonus', name,
                          f'{name} bonus {bonus!r} outside 1..15')
            elif row.get('tier') in ladder:
                want = ladder[row['tier']] + (bump if row.get('named')
                                              else 0)
                if bonus != want:
                    rep.error('registry.bonus', name,
                              f'{name} bonus {bonus} != ladder '
                              f"{row['tier']}={ladder[row['tier']]}"
                              f"{' + named bump' if row.get('named') else ''}")
            if row.get('named') and (row.get('rarity') != 'legendary'
                                     or row.get('grade') != 'Singular'):
                rep.error('registry.named', name,
                          f'named item {name} must be legendary/Singular, '
                          f"got {row.get('rarity')}/{row.get('grade')}")
        if not re.search(r'\bgear_registry\b', progression_src):
            rep.error('registry.wiring', 'tools/progression.py',
                      'registry asset present but progression.py never '
                      'loads it (bonuses would not resolve)')
        pool_doc, pool_dupes = _json_no_dupes(pool_text)
        for key in pool_dupes:
            rep.error('pools.duplicate_key', key,
                      f'duplicate JSON key {key!r} in gate_loot_pools.json')
        pools = pool_doc.get('pools', {})
        pooled_names = set()
        pool_meta = pool_doc.get('meta', {})
        ranks = pool_meta.get('ranks', [])
        roles = pool_meta.get('roles', [])
        bands = pool_meta.get('tier_bands', {})
        if sorted(pools) != sorted(ranks):
            rep.error('pools.ranks', 'pools',
                      f'pool ranks {sorted(pools)} != meta ranks '
                      f'{sorted(ranks)}')
        for rank, by_role in pools.items():
            if sorted(by_role) != sorted(roles):
                rep.error('pools.roles', rank,
                          f'pool {rank} roles {sorted(by_role)} != '
                          f'meta roles {sorted(roles)}')
            for role, entries in by_role.items():
                seen_pool = set()
                if not entries:
                    rep.error('pools.empty', f'{rank}/{role}',
                              f'loot pool {rank}/{role} is empty')
                for entry in entries:
                    pname = entry.get('name')
                    if pname in seen_pool:
                        rep.error('pools.duplicate', f'{rank}/{role}',
                                  f'{pname} appears twice in pool '
                                  f'{rank}/{role}')
                    seen_pool.add(pname)
                    pooled_names.add(pname)
                    weight = entry.get('weight')
                    if not isinstance(weight, int) or weight <= 0:
                        rep.error('pools.weight', f'{rank}/{role}',
                                  f'{pname} weight {weight!r} not a '
                                  f'positive integer')
                    item = registry.get(pname)
                    if item is None:
                        rep.error('pools.reference', f'{rank}/{role}',
                                  f'pool {rank}/{role} name {pname!r} '
                                  f'does not resolve in the registry')
                        continue
                    if item.get('named'):
                        rep.error('pools.named', f'{rank}/{role}',
                                  f'named item {pname} in pool '
                                  f'{rank}/{role}; named canon is '
                                  f'hand-placed loot, never pooled')
                    if rank in bands and item.get('tier') not in bands[rank]:
                        rep.error('pools.tier_band', f'{rank}/{role}',
                                  f"{pname} tier {item.get('tier')} "
                                  f'outside {rank} band {bands[rank]}')
        # Reachability + named-tier review (see NAMED_TIER_REVIEW /
        # POOL_EXCLUSION_REVIEW above). Named items are hand-placed
        # and already barred from pools; every unnamed item must be
        # reachable in at least one pool or carry a reviewed
        # exclusion, so a role/band rule change cannot silently
        # orphan a generic again (CLO-6033 was the one case).
        by_id = {row.get('id'): (name, row)
                 for name, row in registry.items()}
        for name, row in sorted(registry.items()):
            iid = row.get('id')
            record = NAMED_TIER_REVIEW.get(iid)
            if row.get('named') and row.get('tier') != 'S':
                if not record or record[1] != 'legendary-generic':
                    rep.error(
                        'registry.named_tier', iid,
                        f'named item {name} ({iid}) is tier '
                        f"{row.get('tier')}, not S: named canon-owner "
                        f'gear is always S rank; re-tier in the sheets '
                        f'or record a reviewed legendary-generic '
                        f'(no canon owner) in NAMED_TIER_REVIEW')
            if not row.get('named') and row.get('tier') == 'S':
                if not record or record[1] != 'unnamed-s-rare':
                    rep.error(
                        'registry.unnamed_s', iid,
                        f'unnamed S item {name} ({iid}) has no '
                        f'reviewed unnamed-s-rare record in '
                        f'NAMED_TIER_REVIEW; review it as an endgame '
                        f'generic or, if canon-owner gear, tag it '
                        f'legendary in the sheets')
            if not row.get('named') and name not in pooled_names:
                exclusion = POOL_EXCLUSION_REVIEW.get(iid)
                if not exclusion or exclusion[0] != name:
                    rep.error(
                        'pools.unreachable', iid,
                        f'unnamed item {name} ({iid}, tier '
                        f"{row.get('tier')}) is in no loot pool and "
                        f'has no POOL_EXCLUSION_REVIEW record; fix '
                        f'the pool eligibility rule or record a '
                        f'reviewed exclusion')
        for iid, (rname, cls, reason) in sorted(
                NAMED_TIER_REVIEW.items()):
            if cls not in NAMED_TIER_CLASSES or not reason.strip():
                rep.error('registry.named_tier_review', iid,
                          f'NAMED_TIER_REVIEW {iid} classification '
                          f'{cls!r} unknown or reason empty')
                continue
            found = by_id.get(iid)
            if found is None or found[0] != rname:
                rep.error('registry.named_tier_review', iid,
                          f'NAMED_TIER_REVIEW record {iid} {rname!r} '
                          f'is stale: no such registry item')
                continue
            row = found[1]
            live = ('legendary-generic'
                    if row.get('named') and row.get('tier') != 'S'
                    else 'unnamed-s-rare'
                    if not row.get('named') and row.get('tier') == 'S'
                    and row.get('rarity') == 'rare'
                    else None)
            if live != cls:
                rep.error('registry.named_tier_review', iid,
                          f'NAMED_TIER_REVIEW record {iid} {rname} '
                          f'class {cls!r} is stale: item is now '
                          f"named={row.get('named')} tier "
                          f"{row.get('tier')} rarity "
                          f"{row.get('rarity')}")
        for iid, (rname, reason) in sorted(
                POOL_EXCLUSION_REVIEW.items()):
            found = by_id.get(iid)
            if (found is None or found[0] != rname
                    or found[1].get('named') or rname in pooled_names
                    or not reason.strip()):
                rep.error('pools.exclusion_review', iid,
                          f'POOL_EXCLUSION_REVIEW record {iid} '
                          f'{rname!r} is stale: item is missing, '
                          f'renamed, named, pooled, or reasonless')

    # --- generic STOCK ----------------------------------------------------
    factions_src = _read(root, 'tools/factions.py')
    stock = _py_literal(factions_src, 'STOCK') or {}
    # STOCK is built at import time: literal goods + signature names +
    # (when wired) catalog names. Model that union from text.
    stock_names = dict(stock)
    for row in signatures.values():
        stock_names.setdefault(row[0], (2000, 30))
    if catalog_gear:
        if not re.search(r'\bCATALOG\b', factions_src):
            rep.error('stock.wiring', 'tools/factions.py',
                      'faction CATALOG exists but factions.py never '
                      'merges it into STOCK (desks cannot sell it)')
        if not re.search(r'\bCATALOG\b', progression_src):
            rep.error('stock.wiring', 'tools/progression.py',
                      'faction CATALOG exists but progression.py never '
                      'merges it into GEAR (bonuses would not resolve)')
        for items in catalog_gear.values():
            for row in items:
                stock_names.setdefault(row[0], (row[4], row[5]))
    resolvable = set(item_names)  # GEAR + SIGNATURES + CATALOG + REGISTRY
    for name, terms in stock_names.items():
        if name not in resolvable:
            rep.error('stock.reference', name,
                      f'STOCK item {name!r} has no GEAR/registry entry '
                      f'(it would sell but grant nothing)')
        price, minimum = terms
        if not isinstance(price, int) or price <= 0:
            rep.error('stock.price', name,
                      f'STOCK {name} price {price!r} not positive')
        if minimum not in STANDING_GATES:
            rep.error('stock.standing', name,
                      f'STOCK {name} standing gate {minimum!r} is not a '
                      f'faction tier threshold')
    # Generic goods are the any-desk shelf: keep it stocked (12-20), keep
    # desk-exclusive names off it (the import-time merge would overwrite
    # the generic price and leak exclusivity), and keep prices anchored
    # to the bonus the good actually grants.
    if not 12 <= len(stock) <= 20:
        rep.error('stock.generic_count', 'STOCK',
                  f'generic STOCK has {len(stock)} goods, want 12-20')
    exclusive_names = {row[0] for row in signatures.values()} | {
        row[0] for items in catalog_gear.values() for row in items}
    for name, (price, _minimum) in stock.items():
        if name in exclusive_names:
            rep.error('stock.exclusive', name,
                      f'generic STOCK good {name!r} is a desk-exclusive '
                      f'item; generic listing would leak the desk')
        bonus = bonus_by_name.get(name)
        if isinstance(bonus, int) and isinstance(price, int) and \
                not 75 * bonus <= price <= 500 * bonus:
            rep.error('stock.price_anchor', name,
                      f'STOCK {name} price {price} is outside the '
                      f'75-500 credits-per-bonus band for bonus {bonus}')


    # --- faction kits ----------------------------------------------------
    # npc_catalog.dart factionKits: every catalog faction except NONE
    # carries an origin + five-item pool the compiler draws three from.
    # Kit names must resolve in GEAR/signatures/catalog/registry or they
    # grant nothing, and registry kit items stay generic tier E-C --
    # named canon and desk rewards are never issue gear.
    kit_match = re.search(
        r'const factionKits = <String, \(String, String\)>\{(.*?)\n\};',
        catalog_src, re.S)
    kits = {}
    if kit_match:
        kits = {code: pool.split('|') for code, _origin, pool in re.findall(
            r"'([A-Z]{4})': \('([^']+)', '([^']+)'\)", kit_match.group(1))}
    for code in sorted((catalog - {'NONE'}) - set(kits)):
        rep.error('kit.coverage', code,
                  f'{code} has no faction kit in npc_catalog.dart')
    for code in sorted(set(kits) - catalog):
        rep.error('kit.coverage', code,
                  f'faction kit for {code}, which is not in the catalog')
    for code, pool in sorted(kits.items()):
        if len(pool) != 5:
            rep.error('kit.pool', code,
                      f'{code} kit pool has {len(pool)} items, want 5')
        if len(set(pool)) != len(pool):
            rep.error('kit.pool', code, f'{code} kit pool repeats an item')
        for name in pool:
            if registry and name not in resolvable:
                rep.error('kit.reference', name,
                          f'{code} kit item {name!r} has no GEAR/'
                          f'signature/catalog/registry entry (it would '
                          f'be carried but grant nothing)')
            row = registry.get(name)
            if row is not None and (row.get('named')
                                    or row.get('tier') not in {'E', 'D', 'C'}):
                rep.error('kit.tier', name,
                          f"{code} kit item {name} is registry tier "
                          f"{row.get('tier')}"
                          f"{' named' if row.get('named') else ''}; kits "
                          f'stay generic tier E-C')

    # --- crate themes / skills / beats / perks vocabularies ---------------
    stats = _py_literal(progression_src, 'STATS') or ()
    skills = _py_literal(progression_src, 'SKILLS') or {}
    for name, (effect, value) in skills.items():
        if effect not in EFFECTS:
            rep.error('skills.effect', name,
                      f'skill {name} effect {effect!r} invalid')
        # effects() sums skills into the totals duel() reads as the
        # equipped-weapon gate, so a saber/blaster skill would arm a
        # character who carries no weapon.
        if effect in ('saber', 'blaster'):
            rep.error('skills.weapon_gate', name,
                      f'skill {name} grants {effect!r}, which duel() '
                      f'reads as carrying that weapon')
        if not isinstance(value, int) or not 1 <= value <= 6:
            rep.error('skills.value', name,
                      f'skill {name} value {value!r} outside 1-6 '
                      f'(the shipped skill anchor)')
    # Five unlock slots (levels 10-50) need real choice depth, and every
    # check domain plus aim/armor needs at least one skill.
    if len(skills) < 10:
        rep.error('skills.count', 'SKILLS',
                  f'SKILLS has {len(skills)} entries, want at least 10 '
                  f'for the five unlock slots')
    skill_effects = {effect for effect, _ in skills.values()}
    for domain in sorted({'social', 'engineering', 'force', 'duel',
                          'aim', 'armor'} - skill_effects):
        rep.error('skills.coverage', domain,
                  f'no skill grants {domain!r}')
    themes = _py_literal(progression_src, 'THEMES') or {}
    theme_fn = re.search(r'def theme\(pc\):(.*?)\n\n\n', progression_src,
                         re.S)
    theme_returns = set(re.findall(r"'([a-z_]+)'", theme_fn.group(1))) \
        if theme_fn else set()
    # theme() keyword labels ('jedi', 'pilot', ...) share the literal
    # pool with family names; only family-shaped returns matter here:
    # every THEMES family must be returnable, and no returned family
    # may lack a pool (crate() would KeyError).
    for family in themes:
        if theme_returns and family not in theme_returns:
            rep.error('themes.unreachable', family,
                      f'crate theme {family} is never returned by '
                      f'theme()')
    for family, items in themes.items():
        seen_theme = set()
        for name, slot, effect in items:
            if name in seen_theme:
                rep.error('themes.duplicate', family,
                          f'{name} appears twice in theme {family}')
            seen_theme.add(name)
            if slot not in SLOTS:
                rep.error('themes.slot', name,
                          f'theme item {name} slot {slot!r} invalid')
            if effect not in EFFECTS:
                rep.error('themes.effect', name,
                          f'theme item {name} effect {effect!r} invalid')
    beats = _py_literal(progression_src, 'BEATS') or {}
    for stat in beats:
        if stat not in stats:
            rep.error('beats.stat', stat,
                      f'BEATS key {stat!r} is not a progression stat')
    # Every stat has an authored beat; the generic fallback in manage()
    # is a safety net, not a substitute for a missing row.
    if beats and set(beats) != set(stats):
        rep.error('beats.coverage', 'BEATS',
                  f'BEATS covers {sorted(beats)}, want every stat '
                  f'{sorted(stats)}')
    if len(set(beats.values())) != len(beats):
        rep.error('beats.coverage', 'BEATS', 'BEATS repeats a beat text')
    checks_vocab = _py_literal(progression_src, 'CHECKS') or {}
    perks = _py_literal(progression_src, 'PERKS') or {}
    for domain in perks:
        if domain not in checks_vocab:
            rep.error('perks.domain', domain,
                      f'PERKS domain {domain!r} has no CHECKS pair')
    mechanics_src = _read(root, 'lib/core/character_mechanics.dart')
    perk_match = re.search(r'perkEffects = <String,String>\{(.*?)\}',
                           mechanics_src, re.S)
    if perk_match:
        for perk, domain in re.findall(r"'([^']+)':'([^']+)'",
                                       perk_match.group(1)):
            if domain not in PERK_DOMAINS:
                rep.error('perks.effect', perk,
                          f'perk {perk!r} domain {domain!r} invalid')

    # --- story bank ------------------------------------------------------
    case_keys = re.findall(r"^  '([a-z_]+)': \{", bank_src, re.M)
    lock_match = re.search(r"'case': \[([^\]]*)\]", forge_src)
    lock_keys = re.findall(r"'([a-z_]+)'", lock_match.group(1)) \
        if lock_match else []
    if sorted(case_keys) != sorted(lock_keys):
        rep.error('story.locks', 'cases',
                  f'story_bank cases {sorted(case_keys)} != storyLocks '
                  f'{sorted(lock_keys)}')
    place_labels_used = set()
    blocks = re.split(r"^  '(?=[a-z_]+': \{)", bank_src, flags=re.M)[1:]
    for key, block in zip(case_keys, blocks):
        for field in CASE_FIELDS:
            if f"'{field}':" not in block:
                rep.error('story.schema', key,
                          f'case {key} missing field {field}')
        for field, want in (('details', 3), ('tests', 2), ('truths', 2),
                            ('stages', 3), ('actions', 6)):
            m = re.search(rf"'{field}': \[(.*?)\n    \]", block, re.S)
            got = len(re.findall(r"'[^']*'", m.group(1))) if m else 0
            if got != want:
                rep.error('story.schema', key,
                          f'case {key} {field} has {got} entries, '
                          f'want {want}')
        actions = re.search(r"'actions': \[(.*?)\n    \]", block, re.S)
        if actions:
            for action in re.findall(r"'([^']*)'", actions.group(1)):
                if '|' not in action:
                    rep.error('story.schema', key,
                              f'case {key} action lacks cost divider: '
                              f'{action[:40]}')
        locs = re.search(r"'locations': \[([^\]]*)\]", block, re.S)
        if locs:
            for place in re.findall(r"'([^']+)'", locs.group(1)):
                head = place.split(' · ')[0].strip()
                if head in loc_names:
                    pass
                elif head in PLACE_LABELS:
                    place_labels_used.add(head)
                else:
                    rep.error('story.place', head,
                              f'case {key} place {head!r} is not a seed '
                              f'location or a reviewed PLACE_LABELS '
                              f'record')

    # environment() inference must cover exactly the case set: a case
    # with no environment pattern is unreachable by location, and a
    # pattern naming a non-case would force an invalid lock. (This is
    # the defect class where the bank grew but environment() did not.)
    env_match = re.search(
        r'String\? environment\(String location\) \{.*?'
        r'for \(final e in \{(.*?)\}\.entries\)', forge_src, re.S)
    env_patterns = re.findall(r"'([a-z_]+)':\s*'([^']+)'",
                              env_match.group(1)) if env_match else []
    env_keys = [key for key, _ in env_patterns]
    if sorted(env_keys) != sorted(case_keys):
        rep.error('story.environment', 'environment',
                  f'environment() keys {sorted(env_keys)} != story '
                  f'cases {sorted(case_keys)}')

    def environment(location):
        lowered = location.lower()
        for key, pattern in env_patterns:
            if re.search(pattern, lowered):
                return key
        return None

    authored = {}
    for key, block in zip(case_keys, blocks):
        locs = re.search(r"'locations': \[([^\]]*)\]", block, re.S)
        authored[key] = re.findall(r"'([^']+)'", locs.group(1)) \
            if locs else []
    for key, places in authored.items():
        for place in places:
            inferred = environment(place)
            # A place authored for two cases (shared site) may infer
            # either; inferring a third case would force the wrong
            # scene or throw 'Case incompatible with location'.
            if inferred is not None and inferred != key \
                    and place not in authored.get(inferred, []):
                rep.error('story.environment', key,
                          f'case {key} place {place!r} infers '
                          f'{inferred}, which does not author it')
    # Actor bridges: forge() locks {class, faction} for the NPC
    # compiler. Class-actors must be NONE catalog classes; named
    # actors must carry an actorClass/actorFaction split naming a
    # real class of that faction, or no eligible NPC can be compiled.
    classes = _catalog_classes(catalog_src)
    for key, block in zip(case_keys, blocks):
        actor = re.search(r"'actor': '([^']+)'", block)
        actor_class = re.search(r"'actorClass': '([^']+)'", block)
        actor_faction = re.search(r"'actorFaction': '([^']+)'", block)
        if not actor:
            continue
        if bool(actor_class) != bool(actor_faction):
            rep.error('story.actor', key,
                      f'case {key} actor {actor.group(1)!r} has only '
                      f'one of actorClass/actorFaction')
        elif actor_class:
            faction = actor_faction.group(1)
            if faction not in classes:
                rep.error('story.actor', key,
                          f'case {key} actorFaction {faction} is not a '
                          f'catalog faction')
            elif actor_class.group(1) not in classes[faction]:
                rep.error('story.actor', key,
                          f"case {key} actorClass "
                          f"{actor_class.group(1)!r} is not a {faction} "
                          f'catalog class')
        elif actor.group(1) not in classes.get('NONE', []):
            rep.error('story.actor', key,
                      f'case {key} actor {actor.group(1)!r} is not a '
                      f'NONE catalog class and has no actorClass/'
                      f'actorFaction split')


    # --- story forge pools ---------------------------------------------
    # storyLocks values are drawn by index and then looked up in the
    # motives/voices/costs maps (and the pace stage-clock map) with no
    # fallback: a lock value without its map row ships a null motive,
    # voice or stake, and a pace without minutes crashes forge().
    # Approach is a schema width (six case actions, six checks), not a
    # flavour pool, so it stays exactly six.
    def _lock_pool(name):
        m = re.search(rf"'{name}': \[([^\]]*)\]", forge_src)
        return re.findall(r"'([a-z_]+)'", m.group(1)) if m else []

    def _forge_map(name):
        m = re.search(rf"const {name} = \{{(.*?)\n\}};", forge_src, re.S)
        return re.findall(r"^  '([a-z_]+)':", m.group(1), re.M) \
            if m else []

    for pool, map_name in (('motive', 'motives'), ('voice', 'voices'),
                           ('complication', 'costs')):
        values, rows = _lock_pool(pool), _forge_map(map_name)
        if len(values) < 8:
            rep.error('story.pool', pool,
                      f'storyLocks {pool} has {len(values)} values, '
                      f'want at least 8')
        if len(set(values)) != len(values):
            rep.error('story.pool', pool,
                      f'storyLocks {pool} repeats a value')
        if sorted(values) != sorted(rows):
            rep.error('story.pool', pool,
                      f'storyLocks {pool} {sorted(values)} != {map_name} '
                      f'rows {sorted(rows)} (lockstep required)')
    pace_values = _lock_pool('pace')
    clock_match = re.search(r"const \{(.*?)\}\[phase\]!;", forge_src, re.S)
    clock_rows = re.findall(r"'([a-z_]+)': (\d+)", clock_match.group(1)) \
        if clock_match else []
    if len(pace_values) < 8 or sorted(pace_values) != \
            sorted(k for k, _ in clock_rows):
        rep.error('story.pool', 'pace',
                  f'storyLocks pace {sorted(pace_values)} != stage-clock '
                  f'rows {sorted(k for k, _ in clock_rows)}')
    if any(int(minutes) <= 0 for _, minutes in clock_rows):
        rep.error('story.pool', 'pace',
                  'a pace stage clock is not positive')
    if len(_lock_pool('approach')) != 6:
        rep.error('story.pool', 'approach',
                  'storyLocks approach must stay six: it indexes each '
                  "case's six actions and the six resolution checks")

    # --- flight incidents ------------------------------------------------
    # incident() zips cumulative edges against INCIDENTS keys: an
    # incident past the last edge is validated but never drawn, and an
    # edge list that does not end at 100 strands some rolls.
    flight_src = _read(root, 'tools/flight.py')
    if not flight_src:
        rep.skipped.append('flight incidents (tools/flight.py absent)')
    else:
        incidents = _py_literal(flight_src, 'INCIDENTS') or {}
        responses = _py_literal(flight_src, 'RESPONSES') or {}
        if len(incidents) < 12:
            rep.error('flight.incidents', 'INCIDENTS',
                      f'INCIDENTS has {len(incidents)} rows, want at '
                      f'least 12')
        if len(set(incidents.values())) != len(incidents) or \
                any(len(text) < 30 for text in incidents.values()):
            rep.error('flight.incidents', 'INCIDENTS',
                      'incident prose must be distinct and substantive')
        edge_match = re.search(r'zip\(\(([0-9,]+)\),INCIDENTS\)',
                               flight_src)
        edges = [int(e) for e in edge_match.group(1).split(',')] \
            if edge_match else []
        if len(edges) != len(incidents) or not edges or \
                edges[-1] != 100 or \
                any(b <= a for a, b in zip(edges, edges[1:])):
            rep.error('flight.incidents', 'edges',
                      f'incident draw edges {edges} do not cover '
                      f'{len(incidents)} incidents up to 100')
        for code, row in responses.items():
            if len(row) != 5 or not all(
                    isinstance(v, int) and v >= 0 for v in row[1:]):
                rep.error('flight.responses', code,
                          f'response {code} row {row!r} is malformed')

    # --- pressure fixtures ---------------------------------------------
    # test/fixtures/pressure_cases.json is the 1.11 fixture pack the
    # parallel-development guide invites. Presence-aware: a tree
    # without the pack skips; a present pack must cover the required
    # kinds, keep masked identities out of public labels, and point
    # its shared site at a place two story cases actually author.
    fixture_src = _read(root, 'test/fixtures/pressure_cases.json')
    if not fixture_src:
        rep.skipped.append('pressure fixtures (absent)')
    else:
        try:
            pack, dupes = _json_no_dupes(fixture_src)
        except ValueError:
            pack, dupes = {}, ['unparseable']
        if dupes:
            rep.error('fixture.schema', 'pressure_cases',
                      f'fixture pack has duplicate keys {dupes}')
        fixture_cases = pack.get('cases') or []
        kinds = [c.get('kind') for c in fixture_cases
                 if isinstance(c, dict)]
        for kind in ('masked-contact', 'shared-site', 'expired-offer',
                     'unavailable-actor', 'tie', 'no-verified-berth'):
            if kind not in kinds:
                rep.error('fixture.coverage', kind,
                          f'pressure fixture pack has no {kind} case')
        ids = [c.get('id') for c in fixture_cases if isinstance(c, dict)]
        if len(set(ids)) != len(ids):
            rep.error('fixture.schema', 'ids',
                      'pressure fixture ids repeat')
        for case in fixture_cases:
            if not isinstance(case, dict):
                continue
            cid, expect = case.get('id'), case.get('expect') or {}
            include = set(expect.get('choices_include') or [])
            exclude = set(expect.get('choices_exclude') or [])
            if include & exclude:
                rep.error('fixture.schema', cid,
                          f'{cid} both includes and excludes '
                          f'{sorted(include & exclude)}')
            snapshot = case.get('snapshot')
            if snapshot is not None:
                records = snapshot.get('records') or {}
                scene = records.get('context_pack') or {}
                labels = scene.get('choices') or []
                for secret in expect.get('private_absent') or []:
                    if any(secret in label for label in labels):
                        rep.error('fixture.masked', cid,
                                  f'{cid} public choice label leaks '
                                  f'private identity {secret!r}')
                if case.get('kind') == 'masked-contact':
                    people = (records.get('npcs') or {}).get(
                        'records') or []
                    if not any(n.get('identity_known') is False
                               for n in people):
                        rep.error('fixture.masked', cid,
                                  'masked-contact case has no actor '
                                  'with identity_known false')
                if case.get('kind') == 'expired-offer':
                    rules = scene.get('action_rules') or {}
                    if not any(isinstance(r, dict) and 'expires' in r
                               for r in rules.values()):
                        rep.error('fixture.schema', cid,
                                  'expired-offer case has no expires '
                                  'rule')
            for request in case.get('forge_requests') or []:
                place = request.get('location')
                authors = [k for k, places in authored.items()
                           if place in places]
                if len(authors) < 2:
                    rep.error('fixture.shared_site', cid,
                              f'shared-site place {place!r} is authored '
                              f'by {authors}, want at least two cases')
                locked = (request.get('locks') or {}).get('case')
                if locked not in authors:
                    rep.error('fixture.shared_site', cid,
                              f'shared-site lock {locked!r} does not '
                              f'author {place!r}')

    for label, (kind, _reason) in sorted(PLACE_LABELS.items()):
        if kind not in PLACE_KINDS:
            rep.error('story.place_label', label,
                      f'PLACE_LABELS {label!r} kind {kind!r} is not '
                      f'one of {sorted(PLACE_KINDS)}')
        if label in loc_names:
            rep.error('story.place_label', label,
                      f'PLACE_LABELS {label!r} shadows a seed location '
                      f'name; remove the label record')
        if label not in place_labels_used:
            rep.error('story.place_label', label,
                      f'PLACE_LABELS record {label!r} is stale: no '
                      f'story case uses it')

    # --- gate variety pools ----------------------------------------------
    # Laws/traits/forms are pure data pools consumed by Gate.generate and
    # the narrator options list. Presence-aware: a tree without the pool
    # files (or without the named trait/form pools) skips, so unmerged
    # branches do not false-red; a present pool must stay at or above
    # the shipped variety floor with distinct, well-shaped entries.
    inhabitants_src = _read(root, 'lib/core/inhabitants.dart')
    gate_src = _read(root, 'lib/core/gate.dart')
    generation_src = _read(root, 'lib/core/generation.dart')
    law_match = re.search(r'const gateLaws = \{(.*?)\n\};',
                          inhabitants_src, re.S)
    if not law_match:
        rep.skipped.append('gate pools (gateLaws absent)')
    else:
        laws = re.findall(r"'([^']+)': '([^']+)'", law_match.group(1))
        if len(laws) < 18:
            rep.error('gate.laws', 'gateLaws',
                      f'gateLaws has {len(laws)} laws, want at least 18')
        if len({k for k, _ in laws}) != len(laws) or \
                len({v for _, v in laws}) != len(laws):
            rep.error('gate.laws', 'gateLaws',
                      'gateLaws keys and law texts must be distinct')
        for key, text in laws:
            if not re.fullmatch(r'[A-Z][a-z]+', key) or len(text) < 12:
                rep.error('gate.laws', key,
                          f'gate law {key!r}: {text!r} is malformed')
        # Laws with engine mechanics must stay in the pool, and every
        # law must stay reachable from the narrator options list.
        for key in re.findall(r"classification == '([^']+)'", gate_src):
            if key not in {k for k, _ in laws}:
                rep.error('gate.laws', key,
                          f'gate.dart special-cases classification '
                          f'{key}, which is not a gateLaws key')
        if generation_src and 'gateLaws.keys' not in generation_src:
            rep.error('gate.laws', 'generation',
                      'generation.dart no longer offers gateLaws.keys '
                      'as classifications; new laws would be unreachable')
    for pool_name, floor in (('guardianTraits', 12), ('relicForms', 10)):
        pool_match = re.search(
            rf'const {pool_name} = \[(.*?)\n\];', gate_src, re.S)
        if not pool_match:
            rep.skipped.append(f'gate pools ({pool_name} absent)')
            continue
        entries = re.findall(r"'([^']+)'", pool_match.group(1))
        if len(entries) < floor:
            rep.error('gate.pool', pool_name,
                      f'{pool_name} has {len(entries)} entries, '
                      f'want at least {floor}')
        if len(set(entries)) != len(entries):
            rep.error('gate.pool', pool_name,
                      f'{pool_name} repeats an entry')
        for entry in entries:
            shape = (r'[A-Z][A-Za-z-]+( [a-z-]+)*'
                     if pool_name == 'guardianTraits'
                     else r'[a-z]+( [a-z]+)*')
            if not re.fullmatch(shape, entry):
                rep.error('gate.pool', pool_name,
                          f'{pool_name} entry {entry!r} is malformed')
        if gate_src.count(pool_name) < 2:
            rep.error('gate.pool', pool_name,
                      f'{pool_name} is defined but never drawn from '
                      f'in gate.dart')

    # --- narrator flavour cards -------------------------------------------
    # factionCards/locationCards in narrative_context.dart, selected by
    # narratorCards() and wired into generateScene. Presence-aware: a
    # tree without the cards skips; present cards must cover exactly
    # the catalog factions (except NONE) and the seed locations, stay
    # substantive, and keep hidden places narrator-only.
    narrative_src = _read(root, 'lib/core/narrative_context.dart')
    faction_match = re.search(
        r'const factionCards = <String, String>\{(.*?)\n\};',
        narrative_src, re.S)
    location_match = re.search(
        r'const locationCards = <String, String>\{(.*?)\n\};',
        narrative_src, re.S)
    if not faction_match and not location_match:
        rep.skipped.append('narrator cards (absent)')
    else:
        if bool(faction_match) != bool(location_match):
            rep.error('cards.pair', 'narrative_context',
                      'factionCards and locationCards must ship together')
        faction_cards = dict(re.findall(
            r"'([A-Z]{4})': '([^']+)'",
            faction_match.group(1) if faction_match else ''))
        location_cards = dict(re.findall(
            r"'(LOC\d{3})': '([^']+)'",
            location_match.group(1) if location_match else ''))
        for code in sorted((catalog - {'NONE'}) - set(faction_cards)):
            rep.error('cards.faction', code,
                      f'{code} has no narrator faction card')
        for code in sorted(set(faction_cards) - catalog):
            rep.error('cards.faction', code,
                      f'narrator card for {code}, not in the catalog')
        if 'NONE' in faction_cards:
            rep.error('cards.faction', 'NONE',
                      'NONE is deliberately uncarded; the unaffiliated '
                      'speak as individuals')
        for lid in sorted(set(loc_ids) - set(location_cards)):
            rep.error('cards.location', lid,
                      f'{lid} has no narrator location card')
        for lid in sorted(set(location_cards) - set(loc_ids)):
            rep.error('cards.location', lid,
                      f'narrator card for {lid}, not a seed location')
        for kind, cards in (('faction', faction_cards),
                            ('location', location_cards)):
            for key, text in sorted(cards.items()):
                if len(text) < 100:
                    rep.error('cards.thin', key,
                              f'{kind} card {key} is {len(text)} chars, '
                              f'want at least 100')
                if re.search(r'(?i)\bmagic\b|\bvader\b', text):
                    rep.error('cards.canon', key,
                              f'{kind} card {key} breaks canon locks '
                              f'(the Force, never magic; no Vader labels)')
        for lid in ('LOC027', 'LOC028', 'LOC032', 'LOC033'):
            text = location_cards.get(lid, '')
            if text and 'never' not in text.lower():
                rep.error('cards.secrecy', lid,
                          f'{lid} card must carry narrator-only secrecy '
                          f'guidance')
            if re.search(r'(?i)password|door-sentence|well-door', text):
                rep.error('cards.secrecy', lid,
                          f'{lid} card leaks a door secret; cards guide '
                          f'voice, never routing')
        if generation_src and 'narratorCards(' not in generation_src:
            rep.error('cards.wiring', 'generation',
                      'narrator cards exist but generateScene never '
                      'selects them')


    # --- gear-import provenance + conversion fixtures ------------------
    # Provisional sheet conversions live in test/fixtures until a
    # receiving system exists; they must never become live truth by
    # accident, so they are shape/reference-checked here and kept out
    # of the pubspec asset bundle. Presence-aware like the registry:
    # absent on a branch is skipped, half-present is an error.
    fixture_files = ('consumables', 'crafting', 'materials_loc_join',
                     'relic_traits')
    fixture_texts = {name: _read(root, f'test/fixtures/{name}.json')
                     for name in fixture_files}
    export_path = root / 'test/fixtures/sheet_export.json'
    stamp_text = _read(root, 'test/fixtures/sheet_export.stamp.json')
    if not any(fixture_texts.values()) and not stamp_text:
        rep.skipped.append('sheet conversion fixtures (absent)')
    elif not all(fixture_texts.values()) or not stamp_text \
            or not export_path.exists():
        rep.error('fixtures.pair', 'test/fixtures',
                  'conversion fixtures, sheet export and stamp must '
                  'ship together; only some are present')
    else:
        stamp = json.loads(stamp_text)
        digest = hashlib.sha256(export_path.read_bytes()).hexdigest()
        if digest != stamp.get('sha256'):
            rep.error('fixtures.stamp', 'sheet_export.json',
                      'sheet export does not hash to its stamp; create '
                      'a new input revision and update the pin')
        export = json.loads(export_path.read_text(encoding='utf-8'))
        sheet_rows = {name: [dict(zip(hdr, row)) for row in rows]
                      for name, _tab, hdr, rows in export['sheets']}
        if stamp.get('sheets') != {n: len(r) for n, r in
                                   sheet_rows.items()}:
            rep.error('fixtures.stamp', 'sheets',
                      'stamp sheet counts disagree with the export')
        reg_meta = {}
        if reg_text:
            reg_meta = json.loads(reg_text).get('meta', {})
        for where, meta in (('gear_registry.json', reg_meta),):
            if meta.get('generator') != 'tools/gear_import.py' \
                    or meta.get('input', {}).get('sha256') \
                    != stamp.get('sha256'):
                rep.error('registry.provenance', where,
                          f'{where} meta lacks compiler/input '
                          'provenance matching the pinned sheet export')
            dropped = {d.get('id') for d in
                       meta.get('dropped_duplicates', [])}
            if meta.get('source_items', 0) - meta.get('entries', 0) \
                    != len(dropped):
                rep.error('registry.provenance', where,
                          'dropped_duplicates do not account for '
                          'source_items - entries')
            registry_ids = {row.get('id') for row in registry.values()}
            if dropped & registry_ids:
                rep.error('registry.provenance', where,
                          f'dropped duplicate IDs {sorted(dropped & registry_ids)} '
                          'also appear in the registry')
        if 'test/fixtures' in _read(root, 'pubspec.yaml'):
            rep.error('fixtures.bundled', 'pubspec.yaml',
                      'conversion fixtures must not be bundled as '
                      'live assets until a receiving system exists')
        docs = {}
        for name, text in fixture_texts.items():
            doc, dupes = _json_no_dupes(text)
            docs[name] = doc
            for key in dupes:
                rep.error('fixtures.duplicate_key', name,
                          f'duplicate JSON key {key!r} in {name}.json')
            meta = doc.get('meta', {})
            if meta.get('status') != 'fixture' \
                    or meta.get('input', {}).get('sha256') \
                    != stamp.get('sha256'):
                rep.error('fixtures.provenance', name,
                          f'{name}.json meta is not a stamped fixture')
            if re.search(r'(?i)\bmagic\b|\bvader\b', text):
                rep.error('fixtures.canon', name,
                          f'{name}.json breaks canon locks (the Force, '
                          'never magic; no Vader labels)')
        token_re = re.compile(
            r'^[a-z_]+(:[a-z0-9_]+)*([+-](\d+d\d+|\d+))?$')
        consumables = docs['consumables'].get('consumables', [])
        sheet_csm = {r['ID']: r for r in sheet_rows['SGR_Consumables']}
        if len(consumables) != len(sheet_csm):
            rep.error('fixtures.count', 'consumables',
                      f'{len(consumables)} consumables != '
                      f'{len(sheet_csm)} sheet rows')
        for row in consumables:
            src = sheet_csm.get(row.get('id'))
            if src is None or row.get('sheet_effect') != src['Effect'] \
                    or row.get('sheet_duration') != src['Duration']:
                rep.error('fixtures.traceability', row.get('id'),
                          'consumable does not trace to its sheet row')
            for tok in row.get('effect_tokens', []):
                if not token_re.match(tok):
                    rep.error('fixtures.effect_token', row.get('id'),
                              f'effect token {tok!r} is not a uniform '
                              'engine token')
            if not re.fullmatch(r'instant|thrown|\d+[mh]',
                                row.get('duration', '')):
                rep.error('fixtures.duration', row.get('id'),
                          f"duration {row.get('duration')!r} is not "
                          'normalized')
        materials = docs['materials_loc_join'].get('materials', [])
        material_ids = {r.get('id') for r in materials}
        sheet_mat = {r['ID']: r for r in sheet_rows['SGR_Materials']}
        if len(materials) != len(sheet_mat) \
                or material_ids != set(sheet_mat):
            rep.error('fixtures.count', 'materials',
                      'materials join does not cover the sheet rows')
        for row in materials:
            if row.get('sheet_found_at') \
                    != sheet_mat.get(row.get('id'), {}).get('FoundAt'):
                rep.error('fixtures.traceability', row.get('id'),
                          'material FoundAt does not trace to sheet')
            for lid in row.get('loc_ids', []):
                if lid not in loc_ids:
                    rep.error('fixtures.reference', row.get('id'),
                              f'material maps to unknown {lid}')
        site_mats = docs['materials_loc_join'].get('site_materials', [])
        if {r.get('loc_id') for r in site_mats} != site_keys:
            rep.error('fixtures.count', 'site_materials',
                      'site materials do not cover all gate sites')
        for row in site_mats:
            if row.get('site_material') not in sites_src:
                rep.error('fixtures.reference', row.get('loc_id'),
                          'site material string not in sites.dart')
            cand = row.get('candidate_sheet_material_id')
            if cand is not None and cand not in material_ids:
                rep.error('fixtures.reference', row.get('loc_id'),
                          f'candidate material {cand} does not resolve')
        recipes = docs['crafting'].get('recipes', [])
        sheet_rcp = {r['RecipeID']: r for r in sheet_rows['SGR_Crafting']}
        if len(recipes) != len(sheet_rcp):
            rep.error('fixtures.count', 'crafting',
                      f'{len(recipes)} recipes != {len(sheet_rcp)} '
                      'sheet rows')
        gear_subset = sum(bool(r.get('gear_subset')) for r in recipes)
        if docs['crafting'].get('counts', {}).get('gear_subset') \
                != gear_subset:
            rep.error('fixtures.count', 'crafting',
                      'crafting gear_subset count disagrees with rows')
        sheet_item_ids = {r['ID'] for rows in sheet_rows.values()
                          for r in rows if 'ID' in r}
        for row in recipes:
            src = sheet_rcp.get(row.get('recipe_id'))
            if src is None or row.get('item_id') != src['ItemID'] \
                    or row.get('sheet_materials') != src['Materials']:
                rep.error('fixtures.traceability', row.get('recipe_id'),
                          'recipe does not trace to its sheet row')
            if row.get('item_id') not in sheet_item_ids:
                rep.error('fixtures.reference', row.get('recipe_id'),
                          f"item {row.get('item_id')} does not resolve "
                          'to a sheet ID')
            if row.get('base_tier') != 'E' or not row.get('tier_rule') \
                    or not row.get('station'):
                rep.error('fixtures.shape', row.get('recipe_id'),
                          'recipe lacks BaseTier E, TierRule or station')
            for mat in row.get('materials', []):
                if mat.get('id') not in material_ids \
                        or not isinstance(mat.get('qty'), int) \
                        or mat['qty'] <= 0:
                    rep.error('fixtures.reference', row.get('recipe_id'),
                              f"material {mat} does not resolve to a "
                              'sheet material with positive qty')
        relics = docs['relic_traits'].get('relics', [])
        if {r.get('loc_id') for r in relics} != site_keys:
            rep.error('fixtures.count', 'relic_traits',
                      'relic traits do not cover all gate sites')
        for row in relics:
            if row.get('relic_name') not in sites_src \
                    or row.get('site_material') not in sites_src:
                rep.error('fixtures.reference', row.get('loc_id'),
                          'relic/site-material string not in sites.dart')
            for key in row:
                if re.search(r'crp|corrupt|label|alignment', key, re.I):
                    rep.error('fixtures.relic_field', row.get('loc_id'),
                              f'relic field {key!r} is excluded pending '
                              'the provenance call')
            if not row.get('trait') or not row.get('protection_flavour'):
                rep.error('fixtures.shape', row.get('loc_id'),
                          'relic row lacks trait/protection flavour')

    # --- Aegis Accord fixture -------------------------------------------
    # test/fixtures/aegis_accord.json is provisional crime/warrant/
    # prison data for the 1.12 SOCIAL / 1.13 INTEL interfaces. It is
    # not wired into the engine; this checks that its people, gangs
    # and classes join the seed so the receiving system lands on
    # resolved references. The rename guard keeps the faction's old
    # name (Aegis Concord, renamed Accord 2026-12-30) out of shipped
    # sources; Concordia, the Mandalorian moon, is unrelated.
    for rel, src in (('assets/seed.json', _read(root, 'assets/seed.json')),
                     ('lib/core/factions.dart', doctrine_src),
                     ('lib/core/npc_catalog.dart', catalog_src),
                     ('lib/core/civic.dart', civic_src),
                     ('lib/core/story_bank.dart', bank_src),
                     ('lib/core/narrative_context.dart',
                      _read(root, 'lib/core/narrative_context.dart')),
                     ('tools/faction_gear.py', gear_src),
                     ('tools/faction_names.json',
                      _read(root, 'tools/faction_names.json'))):
        if re.search(r'\bConcord\b', src):
            rep.error('aegis.rename', rel,
                      f'{rel} still carries the old faction name '
                      f'(Concord, renamed Accord)')
    aegis_src = _read(root, 'test/fixtures/aegis_accord.json')
    if not aegis_src:
        rep.skipped.append('aegis accord fixture (absent)')
    else:
        aegis, aegis_dupes = _json_no_dupes(aegis_src)
        if aegis_dupes:
            rep.error('aegis.schema', 'aegis_accord',
                      f'fixture has duplicate keys {aegis_dupes}')
        if re.search(r'(?i)\bmagic\b|\bvader\b', aegis_src):
            rep.error('aegis.canon', 'aegis_accord',
                      'fixture breaks canon locks (the Force, never '
                      'magic; no Vader labels)')
        seed_by_id = {npc['npc_id']: npc for npc in npcs}
        classes = {row.get('class')
                   for row in aegis.get('classification', [])}
        if classes != {'Cresh', 'Besh', 'Aurek', 'Aurek-Sealed'}:
            rep.error('aegis.classification', 'classification',
                      f'custody classes {sorted(c for c in classes if c)} '
                      f'!= Cresh/Besh/Aurek/Aurek-Sealed')
        score_keys = set(aegis.get('mandate', {})
                         .get('evaluation_scores', {}))
        gangs = {g.get('id'): g for g in aegis.get('gangs', [])}
        if len(gangs) != len(aegis.get('gangs', [])):
            rep.error('aegis.gang', 'gangs', 'gang ids repeat')
        for gid, gang in gangs.items():
            for field in ('name', 'territory', 'racket',
                          'outside_channel'):
                if not str(gang.get(field, '')).strip():
                    rep.error('aegis.gang', gid,
                              f'gang {gid} has empty {field}')
            if gang.get('strength') not in range(1, 6):
                rep.error('aegis.gang', gid,
                          f'gang {gid} strength '
                          f'{gang.get("strength")!r} outside 1..5')
            for member in gang.get('members', []):
                if member not in seed_by_id:
                    rep.error('aegis.gang', gid,
                              f'gang {gid} member {member} is not '
                              f'a seed NPC')
                elif seed_by_id[member]['loc_id'] != 'LOC026':
                    rep.error('aegis.gang', gid,
                              f'gang {gid} member {member} is not '
                              f'housed at LOC026')
            caller = gang.get('shot_caller')
            if caller is not None and caller not in \
                    gang.get('members', []):
                rep.error('aegis.gang', gid,
                          f'gang {gid} shot-caller {caller} is not '
                          f'a member')
            for rel in ('rivals', 'allies'):
                for other in gang.get(rel, []):
                    if other not in gangs:
                        rep.error('aegis.gang', gid,
                                  f'gang {gid} {rel} names unknown '
                                  f'gang {other}')
            collusion = gang.get('staff_collusion')
            if collusion is not None and collusion not in seed_by_id:
                rep.error('aegis.gang', gid,
                          f'gang {gid} staff collusion {collusion} '
                          f'is not a seed NPC')
        roster = aegis.get('inmate_roster', [])
        roster_ids = [row.get('npc_id') for row in roster]
        if len(roster_ids) != len(set(roster_ids)):
            rep.error('aegis.roster', 'inmate_roster',
                      'inmate roster ids repeat')
        for row in roster:
            nid = row.get('npc_id')
            if nid not in seed_by_id:
                rep.error('aegis.roster', str(nid),
                          f'inmate {nid} is not a seed NPC')
                continue
            if seed_by_id[nid]['loc_id'] != 'LOC026':
                rep.error('aegis.roster', nid,
                          f'inmate {nid} is not housed at LOC026')
            if row.get('class') not in classes:
                rep.error('aegis.roster', nid,
                          f'inmate {nid} class {row.get("class")!r} '
                          f'is not a custody class')
            gang = gangs.get(row.get('gang'))
            if gang is None:
                rep.error('aegis.roster', nid,
                          f'inmate {nid} gang {row.get("gang")!r} '
                          f'is unknown')
            elif nid not in gang.get('members', []):
                rep.error('aegis.roster', nid,
                          f'inmate {nid} is rostered to '
                          f'{row.get("gang")} but not a member')
            if not str(row.get('crime_of_record', '')).strip():
                rep.error('aegis.roster', nid,
                          f'inmate {nid} has no crime of record')
            scores = row.get('scores', {})
            if set(scores) != score_keys:
                rep.error('aegis.roster', nid,
                          f'inmate {nid} scores {sorted(scores)} != '
                          f'evaluation scores {sorted(score_keys)}')
            for key, value in scores.items():
                if value not in range(0, 6):
                    rep.error('aegis.roster', nid,
                              f'inmate {nid} score {key}={value!r} '
                              f'outside 0..5')
        stages = [row.get('stage')
                  for row in aegis.get('warrant_lifecycle', [])]
        if stages != ['referred', 'evaluated', 'warranted',
                      'tracked', 'cornered', 'taken', 'remanded',
                      'closed']:
            rep.error('aegis.warrant', 'warrant_lifecycle',
                      f'warrant stages {stages} drifted from the '
                      f'referred-to-closed lifecycle')
        for row in aegis.get('warrant_lifecycle', []):
            owner = row.get('owner', '')
            if owner != 'assigned hunter' and owner not in seed_by_id:
                rep.error('aegis.warrant', row.get('stage', '?'),
                          f'warrant stage owner {owner!r} is not a '
                          f'seed NPC')
        for hook in aegis.get('corruption_hooks', []):
            if hook.get('who') not in seed_by_id:
                rep.error('aegis.corruption', hook.get('id', '?'),
                          f'corruption hook {hook.get("id")} who '
                          f'{hook.get("who")!r} is not a seed NPC')
            if not str(hook.get('audit_trigger', '')).strip():
                rep.error('aegis.corruption', hook.get('id', '?'),
                          f'corruption hook {hook.get("id")} has no '
                          f'audit trigger')
        prison = aegis.get('prison', {})
        if prison.get('loc_id') not in loc_ids:
            rep.error('aegis.prison', 'prison',
                      'prison loc_id is not a seed location')
        for wing in prison.get('structure', []):
            for member in wing.get('staff', []):
                if member not in seed_by_id:
                    rep.error('aegis.prison', wing.get('wing', '?'),
                              f'wing staff {member} is not a seed '
                              f'NPC')

    # --- Batch A context diet fixture -----------------------------------
    # Provisional contract for docs/context-diet.md: selection goldens are
    # recomputed from the seed so a roster change cannot silently stale
    # the measured token anatomy.
    diet_src = _read(root, 'test/fixtures/context_diet.json')
    if not diet_src:
        rep.skipped.append('context diet fixture (absent)')
    else:
        diet, diet_dupes = _json_no_dupes(diet_src)
        if diet_dupes:
            rep.error('diet.schema', 'context_diet',
                      f'fixture has duplicate keys {diet_dupes}')
        if re.search(r'(?i)\bmagic\b|\bvader\b|\bConcord\b', diet_src):
            rep.error('diet.canon', 'context_diet',
                      'fixture breaks canon locks (the Force, never '
                      'magic; no Vader labels; Aegis Accord)')
        if not _read(root, 'docs/context-diet.md'):
            rep.error('diet.pair', 'docs/context-diet.md',
                      'context diet fixture needs its spec doc')
        def _compact(obj):
            return len(json.dumps(obj, ensure_ascii=False,
                                  separators=(',', ':')))
        anatomy = diet.get('measured_anatomy_chars', {})
        before = anatomy.get('before', {})
        if before.get('npc_directory_seed_rows_only') != _compact(npcs):
            rep.error('diet.anatomy', 'npc_directory',
                      'measured directory chars stale vs seed; '
                      'regenerate the fixture')
        if before.get('locations_all') != _compact(locations):
            rep.error('diet.anatomy', 'locations',
                      'measured location chars stale vs seed')
        if anatomy.get('seed_npcs') != len(npcs) or \
                anatomy.get('seed_locations') != len(locations):
            rep.error('diet.anatomy', 'seed_counts',
                      'fixture seed counts stale vs seed')
        after_total = sum(anatomy.get('after_typical_LOC023', {}).values())
        if not 0 < after_total <= 30000:
            rep.error('diet.budget', 'after_typical_LOC023',
                      f'after-diet sandbox call {after_total} chars '
                      f'breaks the ~7.5k-token budget')
        selection = diet.get('selection', {})
        hidden = selection.get('hidden_location_ids_excluded_from_index',
                               [])
        if selection.get('public_location_index_count') != \
                len(locations) - len(hidden):
            rep.error('diet.selection', 'public_index',
                      'public index count does not match seed minus '
                      'hidden locations')
        for hid in hidden:
            if hid not in loc_ids:
                rep.error('diet.selection', hid,
                          f'hidden location {hid} is not a seed location')
        if set(selection.get('routine_private_keys_dropped', [])) & \
                set(selection.get('routine_public_keys', [])):
            rep.error('diet.selection', 'routine_keys',
                      'a private routine key is also public')
        full_keys = [k for k in selection.get('full_row_keys', [])
                     if k != 'routine']
        for example in selection.get('examples', []):
            loc = example.get('location_id')
            residents = [n for n in npcs if n['loc_id'] == loc]
            if example.get('full_npc_ids') != \
                    [n['npc_id'] for n in residents]:
                rep.error('diet.selection', loc,
                          f'golden full-row ids for {loc} stale vs seed')
            rows = [{k: n[k] for k in full_keys} for n in residents]
            if example.get('full_chars') != _compact(rows):
                rep.error('diet.selection', loc,
                          f'golden full-row chars for {loc} stale')
            if example.get('remote_omitted') != len(npcs) - len(residents):
                rep.error('diet.selection', loc,
                          f'remote-omitted count for {loc} stale')
            if loc in hidden:
                rep.error('diet.selection', loc,
                          'a narrator-only location is a public example')
        nira = [n for n in npcs if n['npc_id'] == 'CIV003']
        loc023 = next((e for e in selection.get('examples', [])
                       if e.get('location_id') == 'LOC023'), {})
        if not nira or nira[0]['loc_id'] != 'LOC023' or \
                'CIV003' not in loc023.get('full_npc_ids', []):
            rep.error('diet.canon', 'CIV003',
                      'Nira Sol CIV003 must be a full row at LOC023')
        envelope = diet.get('delta_envelope', {})
        overlap = set(envelope.get('keys', [])) & \
            set(envelope.get('forbidden_keys', []))
        if overlap:
            rep.error('diet.envelope', 'delta_envelope',
                      f'delta envelope both sends and forbids {overlap}')
        for catalogue in ('npcDirectory', 'locations',
                          'publicInstitutions', 'committedHistory'):
            if catalogue not in envelope.get('forbidden_keys', []):
                rep.error('diet.envelope', catalogue,
                          f'{catalogue} must stay out of the delta')
        ledger = diet.get('history_ledger', {})
        if ledger.get('verbatim_scenes') not in (2, 3):
            rep.error('diet.ledger', 'verbatim_scenes',
                      'verbatim scene count outside the reviewed 2-3')
        for line in ledger.get('examples', []):
            if len(line) > ledger.get('ledger_line_max_chars', 0):
                rep.error('diet.ledger', line[:40],
                          'ledger example breaks its own length cap')
        salvage = diet.get('salvage', {})
        cases = salvage.get('cases', [])
        case_ids = [c.get('id') for c in cases]
        if len(case_ids) != len(set(case_ids)) or len(cases) < 12:
            rep.error('diet.salvage', 'cases',
                      'salvage corpus needs 12+ uniquely id-ed cases')
        for case in cases:
            if case.get('expected') not in salvage.get('outcomes', []):
                rep.error('diet.salvage', case.get('id', '?'),
                          'salvage case outcome outside the vocabulary')
            if not str(case.get('input', '')).strip():
                rep.error('diet.salvage', case.get('id', '?'),
                          'salvage case has empty input')
        if len(salvage.get('choice_pad_pool', [])) < 6:
            rep.error('diet.salvage', 'choice_pad_pool',
                      'pad pool must cover a full six-choice scene')
        policy = diet.get('policy', {})
        for name in ('core', 'sandbox_delta', 'folder_delta',
                     'generation_delta'):
            text = policy.get(name, '')
            if policy.get('chars', {}).get(name) != len(text):
                rep.error('diet.policy', name,
                          f'policy char count for {name} stale')
        core = policy.get('core', '')
        for lock in ('player alone owns', 'locationId',
                     'witnessed or legitimately learned'):
            if lock not in core:
                rep.error('diet.policy', 'core',
                          f'core policy lost its {lock!r} lock')
        if 'requiresResolution' not in policy.get('folder_delta', ''):
            rep.error('diet.policy', 'folder_delta',
                      'folder delta lost the requiresResolution verdict')
        # Engine-computes rule (Nathan, 2026-12-30): the core policy
        # must state it, brief/results must carry derived totals, and
        # no template may ask the AI for a computed value.
        for lock in ('handled by the engine', 'Never calculate, derive '
                     'or estimate', 'narrate around it or request '
                     'resolution', 'never invent it'):
            if lock not in core:
                rep.error('diet.derived', 'core',
                          f'core policy lost the engine-computes '
                          f'lock {lock!r}')
        derived = diet.get('derived_results', {})
        carry = set(derived.get('brief_must_carry', []))
        withheld = set(derived.get('withheld_inputs', []))
        if len(carry) < 12 or len(withheld) < 6 or carry & withheld:
            rep.error('diet.derived', 'derived_results',
                      'brief must carry derived totals and withhold '
                      'formula inputs, disjointly')
        if 'derivedResults' not in envelope.get('keys', []):
            rep.error('diet.derived', 'delta_envelope',
                      'generation delta must carry derivedResults')
        asks = derived.get('forbidden_template_asks', [])
        templates = ' '.join([policy.get('sandbox_delta', ''),
                              policy.get('folder_delta', ''),
                              policy.get('generation_delta', '')]
                             + salvage.get('choice_pad_pool', []))
        for ask in asks:
            if ask.lower() in templates.lower():
                rep.error('diet.derived', 'templates',
                          f'template asks the AI to compute: {ask!r}')

    # --- Batch B engine-inputs fixture -----------------------------------
    # Provisional contract for docs/engine-inputs.md: anchoring tables,
    # choice pools, reason-op bands, brief v2 golden and delta format.
    # Rows are recomputed from their formulas/anchors so calibration
    # cannot silently drift from the engine constants they cite.
    inputs_src = _read(root, 'test/fixtures/engine_inputs.json')
    if not inputs_src:
        rep.skipped.append('engine inputs fixture (absent)')
    else:
        inputs, inputs_dupes = _json_no_dupes(inputs_src)
        if inputs_dupes:
            rep.error('inputs.schema', 'engine_inputs',
                      f'fixture has duplicate keys {inputs_dupes}')
        if re.search(r'(?i)\bmagic\b|\bvader\b|\bConcord\b', inputs_src):
            rep.error('inputs.canon', 'engine_inputs',
                      'fixture breaks a canon lock (Force vocabulary, '
                      'no unproven Sith label, Aegis Accord name)')
        if not _read(root, 'docs/engine-inputs.md'):
            rep.error('inputs.pair', 'docs/engine-inputs.md',
                      'engine inputs fixture needs its spec doc')
        anchoring = inputs.get('anchoring', {})
        # Foe bands: 7 ranks x 5 roles, recomputed from the formula,
        # inside duel() bounds, monotonic across ranks per role.
        foe = anchoring.get('foe_bands', {})
        formula = foe.get('formula', {})
        base_by_rank = formula.get('base_by_rank', {})
        role_mods = formula.get('role_modifiers', {})
        foe_rows = {(r.get('rank'), r.get('role')): r
                    for r in foe.get('rows', [])}
        ranks = ['E', 'D', 'C', 'B', 'A', 'S', 'EX']
        roles = ['Anchor', 'Hunter', 'Control', 'Elite', 'Guardian']
        if set(foe_rows) != {(r, role) for r in ranks for role in roles}:
            rep.error('inputs.foe_coverage', 'foe_bands',
                      'foe bands must cover every rank x role pair')
        for (rank, role), row in foe_rows.items():
            base = base_by_rank.get(rank, {})
            mod = role_mods.get(role, {})
            expect = {
                'rating': base.get('rating', 0) + mod.get('rating_delta', 0),
                'vitality': round(base.get('vitality', 0)
                                  * mod.get('vitality_multiplier', 0)),
                'attack': base.get('attack', 0) + mod.get('attack_delta', 0),
                'range': mod.get('range')}
            if any(row.get(k) != v for k, v in expect.items()):
                rep.error('inputs.foe_formula', f'{rank}/{role}',
                          f'foe row {row} != formula result {expect}')
            if not (1 <= row.get('rating', 0) <= 200
                    and 1 <= row.get('vitality', 0) <= 500
                    and 1 <= row.get('attack', 0) <= 100):
                rep.error('inputs.foe_bounds', f'{rank}/{role}',
                          'foe row outside duel() opposition bounds')
        for role in roles:
            ratings = [foe_rows.get((r, role), {}).get('rating', 0)
                       for r in ranks]
            if ratings != sorted(ratings) or len(set(ratings)) != len(ranks):
                rep.error('inputs.foe_monotonic', role,
                          f'foe ratings not strictly increasing: {ratings}')
        # Contract fees: every kind x risk, bands ordered and rising
        # with risk, inside the factions.contract fee bound.
        contract_rows = anchoring.get('contract_fees', {}).get('rows', [])
        by_kind = {}
        for row in contract_rows:
            by_kind.setdefault(row.get('kind'), {})[row.get('risk')] = row
            if not (0 <= row.get('fee_min', -1) <= row.get('fee_max', -1)
                    <= 1000000):
                rep.error('inputs.contract_band', str(row.get('kind')),
                          f'contract fee band invalid: {row}')
        for kind, risks in by_kind.items():
            if set(risks) != {'routine', 'sensitive', 'critical'}:
                rep.error('inputs.contract_coverage', str(kind),
                          'contract kind must cover all three risk terms')
                continue
            fees = [risks[r]['fee_max'] for r in
                    ('routine', 'sensitive', 'critical')]
            if fees != sorted(fees):
                rep.error('inputs.contract_monotonic', str(kind),
                          f'contract fees do not rise with risk: {fees}')
        # Crew pay: flight roles, skill bands tile 0-20, pay rises.
        crew_rows = anchoring.get('crew_pay', {}).get('rows', [])
        for role in ('pilot', 'navigator', 'engineer'):
            rows = sorted((r for r in crew_rows if r.get('role') == role),
                          key=lambda r: r.get('skill_min', 0))
            covered = [s for r in rows
                       for s in range(r.get('skill_min', 0),
                                      r.get('skill_max', -1) + 1)]
            pays = [r.get('pay_per_leg', 0) for r in rows]
            if covered != list(range(21)) or pays != sorted(pays) \
                    or not all(0 <= p <= 10000 for p in pays):
                rep.error('inputs.crew_pay', role,
                          'crew skill bands must tile 0-20 with rising '
                          f'pay inside the flight bound: {rows}')
        # Difficulty rubric: known domains/difficulties, all covered.
        rubric_rows = anchoring.get('difficulty_rubric', {}).get('rows', [])
        if {r.get('domain') for r in rubric_rows} != {
                'social', 'engineering', 'force', 'duel'} or \
                {r.get('difficulty') for r in rubric_rows} != {
                'routine', 'challenging', 'extreme'} or \
                len({r.get('tag') for r in rubric_rows}) != len(rubric_rows):
            rep.error('inputs.rubric', 'difficulty_rubric',
                      'rubric must cover all check domains and '
                      'difficulties with unique tags')
        targets = anchoring.get('difficulty_rubric', {}).get(
            'targets_existing', {})
        if targets != {'routine': 40, 'challenging': 75, 'extreme': 110}:
            rep.error('inputs.rubric_targets', 'difficulty_rubric',
                      'rubric targets drifted from progression TIER')
        # Action minutes: unique, positive, sleep is a full night.
        action_rows = anchoring.get('action_minutes', {}).get('rows', [])
        minutes_by_action = {r.get('action'): r.get('minutes')
                             for r in action_rows}
        if len(minutes_by_action) != len(action_rows) or \
                not all(type(m) is int and m > 0
                        for m in minutes_by_action.values()) or \
                minutes_by_action.get('sleep') != 480:
            rep.error('inputs.action_minutes', 'action_minutes',
                      'action minutes must be unique positive integers '
                      'with sleep at 480')
        # Choice pools: 4 domains, unique ids, minutes from the action
        # table, difficulty only on checks, templates carry {target}.
        choice = inputs.get('choice_metadata', {})
        pools = choice.get('pools', {})
        if set(pools) != {'social', 'intel', 'travel', 'gate'}:
            rep.error('inputs.choice_domains', 'choice_metadata',
                      'choice pools must cover social/intel/travel/gate')
        seen_ids = set()
        for domain, rows in pools.items():
            if len(rows) < 6:
                rep.error('inputs.choice_coverage', domain,
                          'choice pool needs at least six scaffolds')
            for row in rows:
                if row.get('id') in seen_ids \
                        or row.get('domain') != domain \
                        or row.get('minutes') != minutes_by_action.get(
                            row.get('minutes_action')) \
                        or '{target}' not in row.get('label_template', '') \
                        or (row.get('op') == 'check') != (
                            row.get('difficulty') in
                            ('routine', 'challenging', 'extreme')):
                    rep.error('inputs.choice_row', str(row.get('id')),
                              f'choice scaffold invalid: {row}')
                seen_ids.add(row.get('id'))
        # Reason ops: the nine ops, bands ordered; tier prices rise and
        # contain desk STOCK prices for registry items of that tier;
        # heal dice recomputed from the consumables fixture.
        reason = inputs.get('reason_ops', {})
        if [r.get('op') for r in reason.get('ops', [])] != [
                'buy', 'sell', 'loot', 'heal', 'rest', 'bribe', 'fine',
                'reward', 'travel-local']:
            rep.error('inputs.reason_ops', 'reason_ops',
                      'reason ops must be the nine documented ops')
        for row in reason.get('ops', []):
            if minutes_by_action.get(row.get('minutes_action')) is None:
                rep.error('inputs.reason_minutes', str(row.get('op')),
                          'reason op minutes_action not in action table')
        tier_price = reason.get('tier_price', {})
        band_max = [tier_price.get(t, [0, 0])[1] for t in 'EDCBAS']
        if band_max != sorted(band_max) or any(
                not (0 < lo <= hi) for lo, hi in tier_price.values()):
            rep.error('inputs.tier_price', 'tier_price',
                      'tier price bands must be positive and rising')
        for item_name, (price, _minimum) in stock.items():
            tier = registry.get(item_name, {}).get('tier')
            if tier and not (tier_price[tier][0] <= price
                             <= tier_price[tier][1]):
                rep.error('inputs.stock_band', item_name,
                          f'desk price {price} outside tier {tier} band '
                          f'{tier_price[tier]}')
        consumables_src = _read(root, 'test/fixtures/consumables.json')
        if consumables_src:
            consumables = json.loads(consumables_src).get('consumables', [])
            for row in reason.get('heal_dice', []):
                match = [c for c in consumables
                         if c.get('name') == row.get('item')]
                tokens = match[0].get('effect_tokens', []) if match else []
                if f"heal:{row.get('dice')}" not in tokens:
                    rep.error('inputs.heal_dice', str(row.get('item')),
                              'heal row does not match consumables '
                              'fixture effect token')
        # Brief v2 golden: equipped totals/descriptions recomputed
        # from the registry; present NPC is a seed NPC.
        brief = inputs.get('brief_v2', {})
        golden = brief.get('golden_brief', {})
        snapshot = brief.get('golden_snapshot', {})
        totals = {}
        for item in golden.get('equipped_items', []):
            reg = registry.get(item.get('name'), {})
            if reg.get('effect') != item.get('effect') \
                    or reg.get('bonus') != item.get('bonus') \
                    or reg.get('description') != item.get('description'):
                rep.error('inputs.brief_item', str(item.get('name')),
                          'golden equipped item drifted from registry')
            totals[item.get('effect')] = totals.get(item.get('effect'), 0) \
                + item.get('bonus', 0)
        # Quiet authority skill adds +6 social (progression SKILLS).
        if 'Quiet authority' in snapshot.get('skills', []):
            totals['social'] = totals.get('social', 0) + 6
        if totals != golden.get('equipped_totals'):
            rep.error('inputs.brief_totals', 'brief_v2',
                      f'golden totals {golden.get("equipped_totals")} '
                      f'!= recomputed {totals}')
        for npc in golden.get('present_npcs', []):
            if npc.get('id') not in {n['npc_id'] for n in npcs}:
                rep.error('inputs.brief_npc', str(npc.get('id')),
                          'golden present NPC is not a seed NPC')
        # Delta proposal: example ops in vocabulary, patch paths
        # allowlisted, receipt totals match the example deltas.
        delta = inputs.get('delta_proposal', {})
        vocab = set(delta.get('ops', []))
        allow = set(delta.get('patch_allowlist', []))
        forbid = set(delta.get('patch_forbidden', []))
        if allow & forbid:
            rep.error('inputs.delta_paths', 'delta_proposal',
                      'patch allowlist and forbidden list overlap')
        example = delta.get('example', {})
        credits = minutes = 0
        for op in example.get('deltas', []):
            if op.get('op') not in vocab:
                rep.error('inputs.delta_op', str(op.get('op')),
                          'delta example uses unknown op')
            if op.get('op') == 'patch-record' and \
                    f"{op.get('record')}.{op.get('path')}" not in allow:
                rep.error('inputs.delta_patch', str(op.get('path')),
                          'delta example patches a non-allowlisted path')
            if op.get('op') == 'reason-op':
                credits += op.get('credits', 0)
            if op.get('op') == 'set-clock':
                minutes += op.get('minutes', 0)
        receipt = delta.get('receipt_example', {})
        if receipt.get('credits_delta') != credits \
                or receipt.get('minutes_delta') != minutes \
                or len(receipt.get('applied', [])) != len(
                    example.get('deltas', [])):
            rep.error('inputs.delta_receipt', 'delta_proposal',
                      'receipt example does not match delta example')
        measured = delta.get('measured_size_simulation', {})
        if not (measured.get('delta_proposal_chars', 10 ** 9)
                < measured.get('whole_record_echo_chars', 0) // 10):
            rep.error('inputs.delta_size', 'delta_proposal',
                      'measured delta must be under a tenth of the echo')
        # Engine-computes rule (Nathan, 2026-12-30): inventory covers
        # every formula domain; derived-table examples recompute.
        inv_rows = inputs.get('formula_inventory', {}).get('rows', [])
        inv_domains = [r.get('domain') for r in inv_rows]
        if inv_domains != ['damage_health', 'skill_checks_difficulty',
                           'prices_fees_pay', 'travel_time_fuel',
                           'xp_progression_leveling', 'disposition_deltas',
                           'faction_standing', 'economy_market_movement',
                           'time_passage_deadlines', 'loot_rarity_rolls',
                           'crafting_yields', 'ship_crew_stats',
                           'gate_scaling', 'warrant_bounty_amounts',
                           'prison_classification_scores'] or any(
                not all(r.get(k) for k in (
                    'was_ai_computing', 'engine_owns_now_via', 'evidence',
                    'formula_table_status',
                    'ai_receives_result_band_only', 'inputs_withheld'))
                for r in inv_rows):
            rep.error('inputs.inventory', 'formula_inventory',
                      'inventory must cover all 15 domains with owner, '
                      'evidence, status, result and withheld inputs')
        derived = anchoring.get('derived_tables', {})
        travel = derived.get('travel_fuel', {})
        for ex in travel.get('examples', []):
            band = travel.get('bands_existing', {}).get(ex.get('band'), {})
            lane = travel.get('lanes_existing', {}).get(ex.get('lane'), {})
            expect = {
                'minutes': max(1, -(-band.get('base_minutes', 0)
                    * ex.get('drive', 0) * lane.get('time_pct', 0)
                    * (100 - ex.get('navigator_effective', 0)) // 30000)),
                'fuel': -(-band.get('fuel', 0) * lane.get('burn_pct', 0)
                    * (100 - ex.get('engineer_effective', 0)) // 10000),
                'paid': band.get('tariff', 0) * lane.get('fare_pct', 0)
                    // 100 + ex.get('result', {}).get('wages', 0),
                'wages': ex.get('result', {}).get('wages', 0)}
            if ex.get('result') != expect:
                rep.error('inputs.derived_travel', str(ex.get('band')),
                          f"travel example {ex.get('result')} != {expect}")
        xp = derived.get('xp_progression', {})
        n, targets_ok = 1000, True
        level_targets = {}
        for level in range(1, 51):
            level_targets[level] = n
            n = (n * 6 + 2) // 5
        for level, value in xp.get('level_targets', {}).items():
            if level_targets.get(int(level)) != value:
                targets_ok = False
        if not targets_ok or xp.get('check_xp_existing') != {
                'routine': 250, 'challenging': 750, 'extreme': 2000}:
            rep.error('inputs.derived_xp', 'xp_progression',
                      'level targets or check XP drifted from '
                      'progression.py')
        for ex in derived.get('market_movement', {}).get('examples', []):
            price = max(3, ex['base'] * (ex['index'] + 34
                        - min(60, max(0, ex['stock']))
                        + ex['damage'] * 5) // 100)
            band = ('cheap' if price * 100 <= 85 * ex['base'] else
                    'fair' if price * 100 <= 115 * ex['base'] else 'dear')
            if (price, band) != (ex.get('price'), ex.get('band')):
                rep.error('inputs.derived_market', str(ex),
                          'market quote/band example does not recompute')
        dist_w = {0: 10, 1: 5, 2: 2}
        rarity_w = {'E-C': {'common': 3, 'uncommon': 2, 'rare': 1},
                    'B-EX': {'common': 1, 'uncommon': 2, 'rare': 3}}
        for ex in derived.get('loot_rolls', {}).get('weight_examples', []):
            if ex.get('weight') != dist_w[ex['tier_distance']] * \
                    rarity_w[ex['gate_band']][ex['rarity']]:
                rep.error('inputs.derived_loot', str(ex),
                          'loot weight example breaks the pool rule')
        craft = derived.get('crafting_yields', {})
        tier_order = 'EDCBAS'
        craft_minutes = [craft.get('minutes_by_result_tier', {}).get(t, 0)
                         for t in tier_order]
        if craft_minutes != sorted(craft_minutes) or not all(craft_minutes):
            rep.error('inputs.derived_craft', 'crafting_yields',
                      'craft minutes must rise with result tier')
        for ex in craft.get('examples', []):
            weakest = min(ex['material_tiers'], key=tier_order.index)
            if (ex.get('result_tier'), ex.get('yield_qty'),
                    ex.get('minutes')) != (
                    weakest, 1,
                    craft['minutes_by_result_tier'][weakest]):
                rep.error('inputs.derived_craft', str(ex),
                          'craft example breaks weakest-link/yield/minutes')
        for ex in derived.get('ship_crew_derived', {}).get('examples', []):
            if 'fuel_capacity' in ex and (
                    ex['fuel_capacity'] != 100 + 25 * ex['tank_upgrades']
                    or ex['refuel_paid']
                    != 8 * (ex['fuel_capacity'] - ex['fuel'])):
                rep.error('inputs.derived_ship', str(ex),
                          'ship capacity/refuel example does not recompute')
            if 'repair_paid' in ex and ex['repair_paid'] != \
                    (100 - ex['hull']) * (35 - ex['engineer_effective']):
                rep.error('inputs.derived_ship', str(ex),
                          'repair price example does not recompute')
        for ex in derived.get('gate_scaling', {}).get('examples', []):
            if ex.get('target') != 32 + 6 * ex['tier'] \
                    + 3 * ex['pressure'] + (6 if ex['boss'] else 0) or \
                    ex.get('yield_day') != ex['tier'] + 1 or \
                    ex.get('yield_night') != 2 * (ex['tier'] + 1):
                rep.error('inputs.derived_gate', str(ex),
                          'gate target/yield example does not recompute')
        bounty = derived.get('bounty_prison', {})
        amounts = [bounty.get('bounty_by_class', {}).get(c, 0) for c in
                   ('Cresh', 'Besh', 'Aurek', 'Aurek-Sealed')]
        if amounts != sorted(amounts) or not all(amounts):
            rep.error('inputs.derived_bounty', 'bounty_prison',
                      'bounty must rise with custody class')
        for ex in bounty.get('examples', []):
            total = sum(ex['scores'])
            cls = ('Cresh' if total <= 9 else 'Besh' if total <= 16
                   else 'Aurek' if total <= 21 else 'Aurek-Sealed')
            if (ex.get('total'), ex.get('class'), ex.get('bounty')) != (
                    total, cls, bounty['bounty_by_class'][cls]):
                rep.error('inputs.derived_bounty', str(ex),
                          'classification/bounty example does not '
                          'recompute from Aegis bands')
        char = golden.get('character_derived', {})
        snap_char = snapshot.get('character', {})
        snap_prog = snapshot.get('progression', {})
        def _band(cur, mx, words):
            pct = cur * 100 // mx
            return pct, (words[0] if pct >= 75 else words[1]
                         if pct >= 50 else words[2] if pct >= 25
                         else words[3])
        vp, vb = _band(snap_char.get('vitality', 0),
                       snap_char.get('max_vitality', 1),
                       ('steady', 'hurt', 'badly hurt', 'critical'))
        fp, fb = _band(snap_char.get('force', 0),
                       snap_char.get('max_force', 1),
                       ('full', 'strained', 'low', 'spent'))
        if char.get('vitality', {}).get('percent') != vp or \
                char.get('vitality', {}).get('band') != vb or \
                char.get('force', {}).get('percent') != fp or \
                char.get('force', {}).get('band') != fb or \
                char.get('xp_to_next') != snap_prog.get('level_target', 0) \
                - snap_prog.get('xp', 0) or \
                'character_derived' not in brief.get('fields', []):
            rep.error('inputs.brief_derived', 'brief_v2',
                      'character-derived totals do not recompute from '
                      'the golden snapshot')

    # --- Batch C1 state engine fixture (presence-aware) ------------------
    # Spec/fixture contract for disposition, missions/warrants/debts,
    # conditions, folder cards, dressing, prose lint, social vocab and
    # the host manifest (docs/state-engine.md). Hard rule: engine owns
    # every formula; goldens are recomputed here so a drifted table
    # fails instead of teaching the AI to calculate.
    state_src = _read(root, 'test/fixtures/state_engine.json')
    if not state_src:
        rep.skipped.append('state engine fixture')
    else:
        state, dupes = _json_no_dupes(state_src)
        for key in dupes:
            rep.error('state.json', key, f'duplicate key {key} in state fixture')
        if 'never calculates' not in state.get('meta', {}).get('hard_rule', ''):
            rep.error('state.hard_rule', 'meta',
                      'state fixture lost the engine-calculates hard rule')
        disp = state.get('disposition', {})
        rows = {r['code']: r for r in disp.get('event_deltas', [])}
        if len(rows) != len(disp.get('event_deltas', [])):
            rep.error('state.disposition', 'codes', 'duplicate disposition event code')
        # Existing social_life EFFECTS must not drift.
        life_src = _read(root, 'tools/social_life.py')
        effects = _py_literal(life_src, 'EFFECTS') if life_src else None
        if effects:
            for code, deltas in effects.items():
                row = rows.get(code)
                if not row or not row.get('existing') or row['deltas'] != deltas:
                    rep.error('state.disposition', code,
                              f'existing EFFECTS row {code} drifted from social_life.py')
        metrics = set(disp.get('metrics', []))
        for code, row in rows.items():
            if not set(row['deltas']) <= metrics:
                rep.error('state.disposition', code,
                          f'{code} deltas name unknown metrics')
            if any(abs(v) > 15 for v in row['deltas'].values()):
                rep.error('state.disposition', code, f'{code} delta out of band')
            if not -3 <= row.get('reliability', 0) <= 3:
                rep.error('state.disposition', code, f'{code} reliability out of band')
            if 'attraction' in row['deltas'] and not row.get('existing'):
                rep.error('state.disposition', code,
                          f'{code} adds an attraction delta outside the guarded set')
        bands = disp.get('bands', [])
        if bands:
            covered = [v for b in bands for v in range(b['min'], b['max'] + 1)]
            if covered != list(range(101)):
                rep.error('state.disposition', 'bands',
                          'disposition bands do not tile 0..100 exactly')
        gold = disp.get('golden', {})
        after = dict(gold.get('base', {}))
        for code in gold.get('codes', []):
            for k, v in rows.get(code, {}).get('deltas', {}).items():
                after[k] = max(0, min(100, after.get(k, 50) + v))
        if after != gold.get('after'):
            rep.error('state.disposition', 'golden',
                      f'disposition golden recomputes to {after}')
        # Missions / warrants / debts / classification formulas.
        missions = state.get('missions', {})
        stages = set(missions.get('stages', []))
        for tr in missions.get('transitions', []):
            if tr['from'] not in stages or tr['to'] not in stages:
                rep.error('state.missions', tr.get('from', '?'),
                          'mission transition names an unknown stage')
        mg = missions.get('golden', {})
        kind_days = missions.get('deadline_days', {}).get(mg.get('kind'))
        if kind_days is None or mg.get('deadline_minute') != \
                mg.get('accepted_minute', 0) + kind_days * 1440 or \
                mg.get('minutes_until_deadline') != \
                mg.get('deadline_minute', 0) - mg.get('now_minute', 0):
            rep.error('state.missions', 'golden', 'mission deadline golden drifted')
        bounty = state.get('warrants', {}).get('bounty', {})
        wg = state.get('warrants', {}).get('golden', {})
        raw = bounty.get('base', {}).get(wg.get('class'), 0) + \
            bounty.get('per_score_point', 0) * wg.get('score_total', 0)
        if wg.get('taken_alive'):
            raw *= 1 + bounty.get('alive_bonus_fraction', 0)
        raw *= 1 - min(bounty.get('injury_deduction_cap_fraction', 0),
                       wg.get('injury_points', 0) *
                       bounty.get('injury_deduction_per_point', 0))
        if round(raw) != wg.get('bounty_credits'):
            rep.error('state.warrants', 'golden',
                      f'warrant bounty golden recomputes to {round(raw)}')
        terms = state.get('debts', {}).get('terms', {}).get('creditor_kinds', {})
        dg = state.get('debts', {}).get('golden', {})
        term = terms.get(dg.get('creditor_kind'), {})
        interest = min(term.get('cap_fraction', 0) * dg.get('principal', 0),
                       dg.get('principal', 0) * term.get('rate_per_period', 0) *
                       (dg.get('elapsed_days', 0) // max(1, term.get('period_days', 1))))
        if round(dg.get('principal', 0) + interest) != dg.get('balance_credits'):
            rep.error('state.debts', 'golden', 'debt balance golden drifted')
        aegis_src = _read(root, 'test/fixtures/aegis_accord.json')
        review_days = {}
        if aegis_src:
            for row in json.loads(aegis_src).get('classification', []):
                review_days[row['class']] = row['review_days']
        for case in state.get('classification', {}).get('goldens', []):
            scores, total = case['scores'], sum(case['scores'].values())
            cap, harm = scores['capability'], scores['harm']
            if total >= 22 or case['escape_with_help'] or \
                    (case['bleed_linked'] and cap >= 4):
                cls = 'Aurek-Sealed'
            elif total >= 17 or (cap == 5 and harm >= 4) or case['bleed_linked']:
                cls = 'Aurek'
            elif total >= 10 or cap == 4:
                cls = 'Besh'
            else:
                cls = 'Cresh'
            if total != case['total'] or cls != case['class'] or \
                    (review_days and review_days.get(cls) != case['review_days']):
                rep.error('state.classification', str(total),
                          f'classification golden total={total} class={cls} drifted')
        # Conditions join consumables fixture treatment names.
        cons_src = _read(root, 'test/fixtures/consumables.json')
        cons_names = ({c['name'] for c in json.loads(cons_src)['consumables']}
                      if cons_src else set())
        cond_rows = {r['code']: r for r in state.get('conditions', {}).get('rows', [])}
        for code, row in cond_rows.items():
            if row.get('treatment') and cons_names and \
                    row['treatment'] not in cons_names:
                rep.error('state.conditions', code,
                          f"{code} treatment {row['treatment']} not in consumables")
            if not (60 <= row.get('recovery_minutes', 0) <= 10080):
                rep.error('state.conditions', code,
                          f'{code} recovery_minutes out of band')
        cg = state.get('conditions', {}).get('golden', {})
        crow = cond_rows.get(cg.get('code'), {})
        eff = crow.get('recovery_minutes', 0)
        if cg.get('treated') and crow.get('treatment_factor'):
            eff *= crow['treatment_factor']
        if cg.get('rested'):
            eff *= crow.get('rest_factor', 1)
        if round(eff) != cg.get('effective_recovery_minutes'):
            rep.error('state.conditions', 'golden', 'condition recovery golden drifted')
        # Dressing coverage: every doctrine faction barked, every seed
        # location dressed, hidden locations narrator-only.
        dressing = state.get('dressing', {})
        for code in sorted(doctrine):
            if len(dressing.get('barks', {}).get(code, [])) < 3:
                rep.error('state.dressing', code, f'{code} has fewer than 3 barks')
        dressed = {r['loc_id']: r for r in dressing.get('location_dressing', [])}
        for lid in loc_ids:
            if lid not in dressed or len(dressed[lid]['lines']) < 2:
                rep.error('state.dressing', lid, f'{lid} dressing missing/thin')
        for lid in ('LOC027', 'LOC028', 'LOC032', 'LOC033'):
            if lid in dressed and not dressed[lid].get('narrator_only'):
                rep.error('state.dressing', lid, f'{lid} dressing must be narrator-only')
        price_bands = dressing.get('price_bands', {})
        pg = dressing.get('price_golden', {})
        price = round(price_bands.get('goods', {}).get(pg.get('good'), 0) *
                      price_bands.get('loc_multiplier', {}).get(pg.get('loc_kind'), 0) *
                      price_bands.get('standing_factor', {}).get(pg.get('standing'), 0))
        if price != pg.get('price_credits'):
            rep.error('state.dressing', 'price_golden',
                      f'price golden recomputes to {price}')
        if len(dressing.get('minor_actors', [])) < 20:
            rep.error('state.dressing', 'minor_actors', 'minor-actor pool too thin')
        # Cards rule + goldens respect caps/secrecy.
        cards = state.get('cards_folder', {})
        cap = cards.get('caps', {}).get('faction_cards', 3)
        for sel in cards.get('golden_selections', []):
            picked = sel.get('selected', [])
            if len([p for p in picked if not p.startswith('LOC')]) > cap:
                rep.error('state.cards', sel.get('scene', '?'),
                          'golden selection exceeds faction card cap')
            if not picked or not picked[0].startswith('LOC'):
                rep.error('state.cards', sel.get('scene', '?'),
                          'golden selection lacks a location card')
        # Prose lint lexicon lockstep with tools/prose_lint.py + corpus.
        lint = state.get('prose_lint', {})
        lint_src = _read(root, 'tools/prose_lint.py')
        for rule in lint.get('rules', []):
            if lint_src and f"'{rule['id']}'" not in lint_src:
                rep.error('state.lint', rule['id'],
                          f"lint rule {rule['id']} missing from prose_lint.py")
        if len(lint.get('corpus', [])) < 20:
            rep.error('state.lint', 'corpus', 'lint corpus too thin')
        for case in lint.get('corpus', []):
            if re.search(r'(?i)\bmagic\b|\bvader\b', case['prose']) and \
                    not case['expect']:
                rep.error('state.lint', 'corpus',
                          'corpus pass case breaks canon locks')
        # Social vocab joins existing goals; host manifest covers calls.
        vocab = state.get('social_vocab', {})
        if not {'PROTECT_PC', 'RETURN_FAVOR', 'DEMAND_ASSURANCE'} <= \
                set(vocab.get('goals', [])):
            rep.error('state.social_vocab', 'goals',
                      'social goals lost existing GOALS values')
        if len(state.get('host_manifest', [])) < 8:
            rep.error('state.host_manifest', 'rows', 'host manifest too thin')
        # Prompt guard: policy strings must not ask the AI to calculate;
        # golden brief carries derived results, not raw inputs.
        forbidden = state.get('prompt_guard', {}).get('forbidden_asks', [])
        for rel in ('lib/core/narrative_context.dart',
                    'lib/core/campaign_play.dart', 'lib/core/generation.dart'):
            src = _read(root, rel).lower()
            for ask in forbidden:
                if ask.lower() in src:
                    rep.error('state.prompt_guard', rel,
                              f'{rel} asks the AI to {ask!r}')
        brief = state.get('brief_derived', {}).get('golden_brief', {})
        brief_text = json.dumps(brief)
        for raw_input in ('score_total', 'rate_per_period', 'loc_multiplier',
                          'recovery_minutes', 'deltas'):
            if raw_input in brief_text:
                rep.error('state.brief', raw_input,
                          f'golden brief carries raw input {raw_input}')
        if 'minutes_until_deadline' not in brief_text or \
                'price_credits' not in brief_text:
            rep.error('state.brief', 'golden',
                      'golden brief missing derived totals')
        # Canon locks over the whole fixture.
        canon_src = state_src
        for case in lint.get('corpus', []):
            canon_src = canon_src.replace(case['prose'], '')
        for rule in lint.get('rules', []):
            if rule.get('pattern'):
                canon_src = canon_src.replace(rule['pattern'], '')
        if re.search(r'Aegis Concord', canon_src):
            rep.error('state.canon', 'aegis', 'fixture uses the old Aegis name')

    # --- Batch C2 polish pack fixture (presence-aware) -------------------
    # Tier-3 fills in owning-table shape plus validator pack 2 joins
    # (docs/polish-pack.md). Pool widenings shift seeded draws and land
    # with a version bump; here they are checked, not wired.
    polish_src = _read(root, 'test/fixtures/polish_pack.json')
    if not polish_src:
        rep.skipped.append('polish pack fixture')
    else:
        polish, dupes = _json_no_dupes(polish_src)
        for key in dupes:
            rep.error('polish.json', key, f'duplicate key {key} in polish fixture')
        # Commerce STOCK join: every stocked name must resolve to gear,
        # catalog or signature rows (supplier lookup crash guard).
        factions_src = _read(root, 'tools/factions.py')
        stock = _py_literal(factions_src, 'STOCK') if factions_src else None
        if stock:
            known = set(item_names) | set(base_gear)
            for name in stock:
                if name not in known and 'Repair kit' not in name and \
                        'Secure communicator' not in name:
                    rep.error('polish.commerce_stock', name,
                              f'STOCK item {name} joins no gear table')
        # Life pools keep existing strings, widen materially.
        life = polish.get('life', {})
        goal_texts = [g['text'] for g in life.get('daily_goals', [])]
        for existing_goal in ('Check on an overdue contact',
                              'Secure supplies for the next shift',
                              'Pay back an old favor'):
            if existing_goal not in goal_texts:
                rep.error('polish.life_pools', existing_goal,
                          'life goals dropped an existing string')
        if len(goal_texts) < 18 or len(set(goal_texts)) != len(goal_texts):
            rep.error('polish.life_pools', 'goals', 'life goal pool thin/duplicated')
        if len(life.get('aspirations', [])) < 12:
            rep.error('polish.life_pools', 'aspirations', 'aspiration pool thin')
        # Gate palettes join sites; hazard shape name|tell|counter.
        for row in polish.get('gate_palettes', []):
            if row['loc_id'] not in site_keys:
                rep.error('polish.gate_palettes', row['loc_id'],
                          f"{row['loc_id']} palette addition has no gate site")
            if len(row['add_hazard'].split('|')) != 3:
                rep.error('polish.gate_palettes', row['loc_id'],
                          'added hazard lacks name|tell|counter shape')
            if row['foes_before'] >= 3 and row['hazards_before'] >= 3:
                rep.error('polish.gate_palettes', row['loc_id'],
                          'palette addition targets a non-thin site')
        # Contact circles: pools/origins widened, nothing dropped.
        for circle, row in polish.get('contact_circles', {}).items():
            if len(row['pool']) < 8 or len(row['origins']) < 3:
                rep.error('polish.contact_circles', circle,
                          f'{circle} circle still thin')
            if len(set(row['pool'])) != len(row['pool']):
                rep.error('polish.contact_circles', circle,
                          f'{circle} pool has duplicates')
        # Crate themes: slot/effect vocabulary, unique names.
        crate_names = []
        for theme in polish.get('crate_themes', []):
            if len(theme['items']) != 5:
                rep.error('polish.crate_themes', theme['theme'],
                          'crate theme must carry 5 items')
            for item in theme['items']:
                crate_names.append(item['name'])
                if item['slot'] not in SLOTS or item['effect'] not in EFFECTS:
                    rep.error('polish.crate_themes', item['name'],
                              f"{item['name']} slot/effect outside vocabulary")
                if item['name'] not in resolvable:
                    rep.error('polish.crate_themes', item['name'],
                              f"{item['name']} resolves in no gear "
                              f"table (Batch 3: crate names resolve)")
        if len(crate_names) != len(set(crate_names)):
            rep.error('polish.crate_themes', 'names', 'duplicate crate item name')
        # Compiler pools/schedules/filler rules.
        compiler = polish.get('compiler', {})
        for pool, values in compiler.get('pools', {}).items():
            if len(values) < 6 or len(set(values)) != len(values):
                rep.error('polish.compiler', pool, f'compiler pool {pool} thin/dup')
        if len(compiler.get('schedules', [])) < 5:
            rep.error('polish.compiler', 'schedules', 'schedule templates thin')
        # Armor ceiling measurement recomputed from the registry.
        registry_src = _read(root, 'assets/gear_registry.json')
        if registry_src:
            gear = json.loads(registry_src).get('gear', {})
            best = {}
            for item in gear.values():
                if item.get('effect') == 'armor':
                    best[item['slot']] = max(best.get(item['slot'], 0),
                                             item.get('bonus', 0))
            ceiling = polish.get('armor_ceiling', {})
            if best != ceiling.get('measured_best_per_slot') or \
                    sum(best.values()) != ceiling.get('measured_stack_sum'):
                rep.error('polish.armor_ceiling', 'measured',
                          f'armor stack recomputes to {best} sum {sum(best.values())}')
            # Registry fills: Batch 3 applied them, so each fill either
            # covers a still-empty field or matches the filled value
            # exactly; no empty buff/description may remain uncovered.
            fills = {(f['name'], f['field']): f['value']
                     for f in polish.get('registry_fills', [])}
            for name, item in gear.items():
                for field in ('buff', 'description'):
                    if not item.get(field) and (name, field) not in fills:
                        rep.error('polish.registry_fills', name,
                                  f'{name} empty {field} has no fill')
            for (name, field), value in fills.items():
                if name not in gear or gear[name].get(field) not in ('', value):
                    rep.error('polish.registry_fills', name,
                              f'fill for {name} {field} disagrees with '
                              f'the registry value')
        # Flight responses join INCIDENTS.
        flight_src = _read(root, 'tools/flight.py')
        incidents = _py_literal(flight_src, 'INCIDENTS') if flight_src else None
        if incidents:
            covered = {r['incident'] for r in polish.get('flight_incident_responses', [])}
            if covered != set(incidents):
                rep.error('polish.flight_responses', 'coverage',
                          'flight responses do not cover INCIDENTS exactly')
        # Forge approach additions unique vs existing pool.
        approach = polish.get('forge_approach_additions', [])
        if len(approach) < 2 or len(set(approach)) != len(approach):
            rep.error('polish.forge_approach', 'pool', 'approach additions thin/dup')
        for word in approach:
            if f"'{word}'" in forge_src:
                rep.error('polish.forge_approach', word,
                          f'approach {word} already in story_forge pool')
        # Catalog additions join factions; story vocab reviewed.
        for row in polish.get('catalog_additions', []):
            if row['faction'] not in catalog:
                rep.error('polish.catalog_additions', row['faction'],
                          'catalog addition for unknown faction')
        for row in polish.get('story_faction_vocab', []):
            if row.get('faction_code') and row['faction_code'] not in catalog:
                rep.error('polish.story_vocab', row['label'],
                          'story vocab maps to unknown faction')
        # Vocab drift record matches shipped rank sets.
        drift = polish.get('vocab_drift', {}).get('ranks', {})
        gate_src = _read(root, 'lib/core/gate.dart')
        if gate_src and 'EX' in drift.get('gate.dart', []):
            rep.error('polish.vocab_drift', 'ranks',
                      'gate.dart ranks recorded with EX')
        # Routes duties join seed NPCs and locations.
        seed_by_id = {n['npc_id']: n for n in npcs}
        for row in polish.get('routes_duties', []):
            if row['npc_id'] not in seed_by_id:
                rep.error('polish.routes_duties', row['npc_id'],
                          'duty row for unknown NPC')
            if row['place'] not in loc_names:
                rep.error('polish.routes_duties', row['npc_id'],
                          f"duty place {row['place']} is not a seed location")
            if len(row['duties']) != 3:
                rep.error('polish.routes_duties', row['npc_id'],
                          'duty row must carry 3 duties')
        # Examples carry shape keys; QoL rows present.
        for ex in polish.get('examples', []):
            if not ex.get('shape') or not ex.get('example'):
                rep.error('polish.examples', str(ex)[:40], 'example missing shape/body')
        if len(polish.get('examples', [])) < 6:
            rep.error('polish.examples', 'rows', 'examples pack thin')
        if len(polish.get('qol_display', [])) < 4:
            rep.error('polish.qol_display', 'rows', 'QoL display spec thin')
        if re.search(r'Aegis Concord', polish_src):
            rep.error('polish.canon', 'aegis', 'fixture uses the old Aegis name')

    # --- 1.13/1.14 shipped tables (Batch 1 guardrails) ------------------
    # One section per shipped table that previously joined by
    # convention only. Presence-aware like the rest: an absent table
    # skips, a half-present pair errors. No pool sizes change here;
    # these checks only make existing joins fail loudly.
    seed_by_id = {n['npc_id']: n for n in npcs}

    # Intel cases (assets/intel_cases.json + tools/intel.py).
    intel_src = _read(root, 'tools/intel.py')
    intel_bank_src = _read(root, 'assets/intel_cases.json')
    intel_bank = {}
    if not intel_bank_src and not intel_src:
        rep.skipped.append('intel cases (absent)')
    elif not intel_bank_src or not intel_src:
        rep.error('intel.pair', 'intel',
                  'intel_cases.json and tools/intel.py must ship '
                  'together; only one is present')
    else:
        intel_bank, intel_dupes = _json_no_dupes(intel_bank_src)
        for key in intel_dupes:
            rep.error('intel.duplicate_key', key,
                      f'duplicate JSON key {key!r} in intel_cases.json')
        places = _py_literal(intel_src, 'PLACES') or {}
        routes_map = _py_literal(intel_src, 'ROUTES') or {}
        result_map = _py_literal(intel_src, 'RESULT') or {}
        follow = _py_literal(intel_src, 'FOLLOW') or []
        cases_map = intel_bank.get('cases', {})
        officers = intel_bank.get('officers', {})
        if intel_bank.get('recipe') != 'investigation-bank-1200':
            rep.error('intel.recipe', 'recipe',
                      f"intel recipe {intel_bank.get('recipe')!r} is "
                      f'not investigation-bank-1200')
        if _py_literal(intel_src, 'TAG') != 'case-1130':
            rep.error('intel.recipe', 'TAG',
                      'tools/intel.py TAG is not case-1130; bank and '
                      'engine recipe stamps disagree')
        case_fields = {'entry', 'hook', 'record', 'subject', 'title',
                       'trace', 'witness', 'zone'}
        titles = set()
        for theme, row in sorted(cases_map.items()):
            if set(row) != case_fields:
                rep.error('intel.case_fields', theme,
                          f'intel case {theme} fields {sorted(row)} '
                          f'!= {sorted(case_fields)}')
            for field, value in row.items():
                if not isinstance(value, str) or not value.strip():
                    rep.error('intel.case_fields', theme,
                              f'intel case {theme} {field} is empty')
            if row.get('zone') not in {'any'} | set(places):
                rep.error('intel.zone', theme,
                          f"intel case {theme} zone {row.get('zone')!r} "
                          f'joins neither any nor PLACES {sorted(places)}')
            if row.get('title') in titles:
                rep.error('intel.title', theme,
                          f"intel title {row.get('title')!r} repeats")
            titles.add(row.get('title'))
        for check_name, key, message in intel_coverage_errors(
                cases_map, places):
            rep.error(check_name, key, message)
        for zone, aliases in sorted(places.items()):
            for alias in aliases:
                if re.fullmatch(r'LOC\d{3}', alias) and \
                        alias not in loc_ids:
                    rep.error('intel.places', zone,
                              f'PLACES {zone} alias {alias} is not a '
                              f'seed location')
            if zone not in loc_names:
                rep.error('intel.places', zone,
                          f'PLACES zone {zone!r} is not a seed '
                          f'location name')
        # Warrant chain: referred -> ... -> closed, officers keyed by
        # the same stages RESULT narrates.
        stages_seen, stage = [], 'referred'
        while stage in routes_map:
            stages_seen.append(stage)
            nxt, label, minutes = routes_map[stage]
            if not label.strip() or not isinstance(minutes, int) \
                    or minutes <= 0:
                rep.error('intel.routes', stage,
                          f'intel route {stage} label/minutes invalid')
            stage = nxt
        stages_seen.append(stage)
        if stage != 'closed' or len(stages_seen) != len(routes_map) + 1:
            rep.error('intel.routes', 'chain',
                      f'intel warrant chain {stages_seen} does not '
                      f'run referred..closed exactly once')
        if set(officers) != set(result_map) or \
                set(officers) != set(stages_seen):
            rep.error('intel.officers', 'stages',
                      f'officer stages {sorted(officers)} != warrant '
                      f'stages {sorted(stages_seen)} / RESULT '
                      f'{sorted(result_map)}')
        placeholder_used = set()
        for stage_name, officer in sorted(officers.items()):
            if officer == INTEL_OFFICER_PLACEHOLDER:
                placeholder_used.add(stage_name)
                if stage_name not in INTEL_PLACEHOLDER_STAGES:
                    rep.error('intel.officers', stage_name,
                              f'{stage_name} officer is the assigned-'
                              f'hunter placeholder outside the '
                              f'recorded stages '
                              f'{sorted(INTEL_PLACEHOLDER_STAGES)}')
            elif officer not in seed_by_id:
                rep.error('intel.officers', stage_name,
                          f'{stage_name} officer {officer!r} is not a '
                          f'seed NPC')
            elif seed_by_id[officer]['faction_id'] != 'AEGI':
                rep.error('intel.officers', stage_name,
                          f'{stage_name} officer {officer} is not '
                          f'Aegis Accord')
        for stage_name in sorted(INTEL_PLACEHOLDER_STAGES
                                 - placeholder_used):
            rep.error('intel.officers', stage_name,
                      f'INTEL_PLACEHOLDER_STAGES record {stage_name} '
                      f'is stale: the stage has a named officer now')
        for hunter in sorted(set(re.findall(r"AEGI\d+", intel_src))):
            if hunter not in seed_by_id:
                rep.error('intel.hunter', hunter,
                          f'intel.py hunter {hunter} is not a seed NPC')
        if len(follow) != len(set(follow)) or \
                any(not str(f).strip() for f in follow):
            rep.error('intel.follow', 'FOLLOW',
                      'intel FOLLOW lines repeat or are empty')

    # Regional supply (tools/regions.py). Lane goods must resolve to
    # real gear or the price stamp marks items nobody can own.
    regions_src = _read(root, 'tools/regions.py')
    lanes = {}
    if not regions_src:
        rep.skipped.append('regions (absent)')
    else:
        lanes = _py_literal(regions_src, 'LANES') or {}
        region_stages = _py_literal(regions_src, 'STAGES') or []
        methods = _py_literal(regions_src, 'METHODS') or {}
        quiet = _py_literal(regions_src, 'QUIET') or []
        for lane, row in sorted(lanes.items()):
            tool, goods, warning, resolved = row
            if tool not in goods:
                rep.error('regions.lane', lane,
                          f'lane {lane} tool {tool!r} is not in its '
                          f'goods {list(goods)}')
            for good in goods:
                if good not in resolvable:
                    rep.error('regions.goods', good,
                              f'lane {lane} good {good!r} resolves '
                              f'in no gear table')
            if not warning.strip() or not resolved.strip():
                rep.error('regions.lane', lane,
                          f'lane {lane} warning/resolved text empty')
        elapsed = [s[0] for s in region_stages]
        if elapsed != sorted(elapsed) or not elapsed or elapsed[0] != 0:
            rep.error('regions.stages', 'STAGES',
                      f'region stage elapsed {elapsed} must start at '
                      f'0 and increase')
        stage_names = [s[1] for s in region_stages]
        if len(stage_names) != len(set(stage_names)):
            rep.error('regions.stages', 'STAGES',
                      'region stage names repeat')
        for at, name, markup, fee, message in region_stages:
            if markup < 0 or fee < 0 or not message.strip():
                rep.error('regions.stages', name,
                          f'region stage {name} markup/fee/message '
                          f'invalid')
        if region_stages and (region_stages[-1][1] != 'restored'
                              or region_stages[-1][2] != 0
                              or region_stages[-1][3] != 0):
            rep.error('regions.stages', 'restored',
                      'last region stage must be restored at 0 '
                      'markup and 0 fee')
        for method, (minutes, percent) in sorted(methods.items()):
            if minutes <= 0 or percent <= 0:
                rep.error('regions.methods', method,
                          f'relief method {method} minutes/percent '
                          f'invalid')
        if len(quiet) != len(set(quiet)) or \
                any(not str(q).strip() for q in quiet):
            rep.error('regions.quiet', 'QUIET',
                      'region QUIET lines repeat or are empty')

    # NPC journeys (tools/journeys.py): keyword tracks join role
    # text by substring, so keywords must stay lowercase, unique
    # across tracks, and the empty-keyword fallback must stay last.
    journeys_src = _read(root, 'tools/journeys.py')
    projects = ()
    if not journeys_src:
        rep.skipped.append('journeys (absent)')
    else:
        projects = _py_literal(journeys_src, 'PROJECTS') or ()
        seen_keywords, seen_titles = set(), set()
        for index, (keywords, project, title) in enumerate(projects):
            if not keywords and index != len(projects) - 1:
                rep.error('journeys.projects', title,
                          'empty-keyword journey fallback is not last; '
                          'later tracks would be unreachable')
            for keyword in keywords:
                if keyword != keyword.lower() or not keyword.strip():
                    rep.error('journeys.keywords', keyword,
                              f'journey keyword {keyword!r} is not '
                              f'lowercase role text')
                if keyword in seen_keywords:
                    rep.error('journeys.keywords', keyword,
                              f'journey keyword {keyword!r} appears '
                              f'in two tracks; first match wins '
                              f'silently')
                seen_keywords.add(keyword)
            if title in seen_titles or not project.strip():
                rep.error('journeys.projects', title,
                          f'journey title {title!r} repeats or '
                          f'project text empty')
            seen_titles.add(title)
        focus = re.findall(r"'([A-Z][^']+)':'([^']+)'", journeys_src)
        if len(focus) != len({a for a, _ in focus}) or not focus:
            rep.error('journeys.focus', 'aims',
                      'journey focus aims repeat or are absent')

    # Spotlight (tools/spotlight.py + lib/core/spotlight.dart): the
    # host-only projection and the public selector cap the cast the
    # same way; private notes never become player knowledge.
    spotlight_py = _read(root, 'tools/spotlight.py')
    spotlight_dart = _read(root, 'lib/core/spotlight.dart')
    if not spotlight_py and not spotlight_dart:
        rep.skipped.append('spotlight (absent)')
    elif not spotlight_py or not spotlight_dart:
        rep.error('spotlight.pair', 'spotlight',
                  'spotlight.py and spotlight.dart must ship together')
    else:
        for token in ('hostOnly', "status='unavailable'",
                      "status='unidentified'", '[:6]'):
            if token not in spotlight_py:
                rep.error('spotlight.vocab', token,
                          f'spotlight.py lost {token!r}')
        for token in ('scene_cast', 'take(6)', 'arrivals'):
            if token not in spotlight_dart:
                rep.error('spotlight.vocab', token,
                          f'spotlight.dart lost {token!r}')

    # Commerce network (lib/core/network.dart): every civic polity
    # trades one good sourced from another polity. Keys must agree
    # with sites/civic exactly or Market(n) crashes on commerce[n]!.
    network_src = _read(root, 'lib/core/network.dart')
    if not network_src:
        rep.skipped.append('commerce network (absent)')
    else:
        commerce = {int(k): (goods, int(supplier)) for k, goods,
                    supplier in re.findall(
                        r"^  (\d+): \('([^']+)', (\d+)\),",
                        network_src, re.M)}
        commerce_keys = {f'LOC{n:03d}' for n in commerce}
        if commerce_keys != civic_keys or commerce_keys != site_keys:
            rep.error('commerce.keys', 'commerce',
                      f'commerce keys {sorted(commerce_keys)} != '
                      f'civic/site keys {sorted(civic_keys)}')
        goods_seen = set()
        for n, (goods, supplier) in sorted(commerce.items()):
            if supplier not in commerce:
                rep.error('commerce.supplier', f'LOC{n:03d}',
                          f'LOC{n:03d} supplier {supplier} has no '
                          f'commerce row')
            if supplier == n:
                rep.error('commerce.supplier', f'LOC{n:03d}',
                          f'LOC{n:03d} supplies itself')
            if goods in goods_seen or not goods.strip():
                rep.error('commerce.goods', goods,
                          f'commerce good {goods!r} repeats or empty')
            goods_seen.add(goods)

    # Routes (lib/core/routes.dart): duties/retired/baseline/
    # castNames join seed NPCs and seed place names; unverified is
    # a whereabouts label, never a spawn location.
    routes_src = _read(root, 'lib/core/routes.dart')
    if not routes_src:
        rep.skipped.append('routes (absent)')
    else:
        def _dart_table(name):
            m = re.search(rf'const {name} = <[^>]+>\{{(.*?)\n\}};',
                          routes_src, re.S)
            return m.group(1) if m else ''
        duties_keys = re.findall(r"^  '([A-Z]+[0-9]+)':",
                                 _dart_table('duties'), re.M)
        retired_keys = re.findall(r"^  '([A-Z]+[0-9]+)':",
                                  _dart_table('retired'), re.M)
        baseline_keys = re.findall(r"^  '([A-Z]+[0-9]+)':",
                                   _dart_table('baseline'), re.M)
        cast = dict(re.findall(r'^  "([A-Z0-9]+)": "([^"]+)",?',
                               _dart_table('castNames'), re.M))
        for table, keys in (('duties', duties_keys),
                            ('retired', retired_keys),
                            ('baseline', baseline_keys),
                            ('castNames', list(cast))):
            for key in keys:
                if key not in seed_by_id:
                    rep.error('routes.join', key,
                              f'routes {table} key {key} is not a '
                              f'seed NPC')
            if len(keys) != len(set(keys)):
                rep.error('routes.join', table,
                          f'routes {table} keys repeat')
        if set(cast) != set(duties_keys) | set(retired_keys):
            rep.error('routes.cast', 'castNames',
                      'castNames must name exactly the duties + '
                      'retired cast')
        if set(duties_keys) & set(retired_keys):
            rep.error('routes.cast', 'retired',
                      'an NPC is both on duties and retired')
        if not set(baseline_keys) <= set(duties_keys):
            rep.error('routes.baseline', 'baseline',
                      'baseline keys must be a subset of duties')
        for key, display in sorted(cast.items()):
            if key in seed_by_id and seed_by_id[key]['name'] != display:
                rep.error('routes.cast', key,
                          f'castNames {key} {display!r} != seed name '
                          f"{seed_by_id[key]['name']!r}")
        place_consts = dict(re.findall(
            r"const (unknown|ship|capital) = '([^']+)'", routes_src))
        place_consts.update(dict(re.findall(
            r",\n    (ship|capital) = '([^']+)'", routes_src)))
        allowed_places = loc_names | set(place_consts.values())
        for key, quoted, const_name in re.findall(
                r"'([A-Z]+[0-9]+)': \(\s*(?:'([^']+)'|(\w+))",
                _dart_table('duties')):
            place = quoted or place_consts.get(const_name, const_name)
            if place not in allowed_places:
                rep.error('routes.place', key,
                          f'duties place {place!r} for {key} is not '
                          f'a seed location or recorded constant')

    # Contact web (lib/core/contact_web.dart): circle pools draw
    # catalog classes; motifs select circles, origins explain them.
    contact_web_src = _read(root, 'lib/core/contact_web.dart')
    if not contact_web_src:
        rep.skipped.append('contact web (absent)')
    else:
        catalog_classes = set()
        for m in re.finditer(r'"classes": \[(.*?)\]', catalog_src,
                             re.S):
            catalog_classes.update(re.findall(r'"([^"]+)"', m.group(1)))

        def _circle_table(name):
            m = re.search(rf'static const {name} = '
                          rf'(?:<String, List<String>>)?\{{(.*?)\n  \}};',
                          contact_web_src, re.S)
            return m.group(1) if m else ''
        pools_body = _circle_table('pools')
        circles = re.findall(r"^    '(\w+)':", pools_body, re.M)
        motifs_body = _circle_table('motifs')
        origins_body = _circle_table('origins')
        motif_circles = re.findall(r"^    '(\w+)':", motifs_body, re.M)
        origin_circles = re.findall(r"^    '(\w+)':", origins_body,
                                    re.M)
        if set(origin_circles) != set(circles):
            rep.error('contact_web.circles', 'origins',
                      f'origins {sorted(origin_circles)} != pools '
                      f'{sorted(circles)}')
        if set(motif_circles) != set(circles) - {'Home'}:
            rep.error('contact_web.circles', 'motifs',
                      'motifs must cover every pool circle except '
                      'the always-added Home circle')
        for role in sorted(set(re.findall(r"'([A-Z][A-Za-z ]+)'",
                                          pools_body))
                           - set(circles)):
            if role not in catalog_classes:
                rep.error('contact_web.role', role,
                          f'contact pool role {role!r} is not a '
                          f'catalog class')
        for pattern in re.findall(r"'([a-z|]+)'", motifs_body):
            try:
                re.compile(pattern)
            except re.error:
                rep.error('contact_web.motif', pattern,
                          f'contact motif {pattern!r} is not a '
                          f'valid pattern')
        if "'Known contacts'" not in contact_web_src:
            rep.error('contact_web.key', 'key',
                      "contact web key is not 'Known contacts'")

    # Corellia (tools/corellia.py + lib/core/corellia.dart): the
    # Dart board is generated from JOBS; witnesses are the LOC034
    # residents, option factions are catalog factions.
    corellia_py = _read(root, 'tools/corellia.py')
    corellia_dart = _read(root, 'lib/core/corellia.dart')
    if not corellia_py and not corellia_dart:
        rep.skipped.append('corellia (absent)')
    elif not corellia_py or not corellia_dart:
        rep.error('corellia.pair', 'corellia',
                  'corellia.py and corellia.dart must ship together')
    else:
        offices = _py_literal(corellia_py, 'OFFICES') or ()
        kit = _py_literal(corellia_py, 'KIT') or {}
        jobs = _py_literal(corellia_py, 'JOBS') or {}
        for office in offices:
            if office not in catalog:
                rep.error('corellia.offices', office,
                          f'Corellia office {office} is not a '
                          f'catalog faction')
        for name, (faction, slot, effect, bonus, price,
                   minimum) in sorted(kit.items()):
            if faction not in catalog or slot not in SLOTS \
                    or effect not in EFFECTS \
                    or not 1 <= bonus <= 15 or price <= 0 \
                    or minimum not in STANDING_GATES:
                rep.error('corellia.kit', name,
                          f'Corellia kit {name} row outside '
                          f'vocabulary')
            if name in registry:
                rep.error('corellia.kit', name,
                          f'Corellia kit {name} collides with a '
                          f'registry item')
        residents = {n['name'] for n in npcs if n['loc_id'] == 'LOC034'}
        dart_jobs = re.findall(r"^  '([a-z]+)': \(", corellia_dart,
                               re.M)
        if sorted(dart_jobs) != sorted(jobs):
            rep.error('corellia.board', 'portJobs',
                      f'Dart board jobs {sorted(dart_jobs)} != '
                      f'JOBS {sorted(jobs)}; regenerate the board')
        if 'generated by tools/corellia.py' not in corellia_dart:
            rep.error('corellia.board', 'header',
                      'corellia.dart lost its generated-by header')
        for job_key, row in sorted(jobs.items()):
            title, witness, hook, *options = row
            if witness not in residents:
                rep.error('corellia.witness', job_key,
                          f'job {job_key} witness {witness!r} is '
                          f'not a LOC034 resident')
            if len(options) != 2:
                rep.error('corellia.jobs', job_key,
                          f'job {job_key} must carry 2 options')
            for label, outcome, faction, credits, hours in options:
                if faction not in catalog or credits <= 0 \
                        or hours <= 0 or not label.strip() \
                        or not outcome.strip():
                    rep.error('corellia.jobs', job_key,
                              f'job {job_key} option outside '
                              f'vocabulary')

    # Faction ledger (lib/core/faction_ledger.dart): balances join
    # the catalog (never NONE), and the supply line it prints uses
    # the region bulletin keys.
    ledger_src = _read(root, 'lib/core/faction_ledger.dart')
    if not ledger_src:
        rep.skipped.append('faction ledger (absent)')
    else:
        for token in ("key != 'NONE'", 'catalog.containsKey',
                      "ledger['schema'] == 1", 'local_supply'):
            if token not in ledger_src:
                rep.error('faction_ledger.vocab', token,
                          f'faction_ledger.dart lost {token!r}')
        for key in ('lane', 'stage', 'message', 'markup'):
            if f"n['{key}']" not in ledger_src:
                rep.error('faction_ledger.supply', key,
                          f'faction ledger no longer prints supply '
                          f'{key}')
            if regions_src and f'{key}=' not in regions_src \
                    and f"'{key}'" not in regions_src:
                rep.error('faction_ledger.supply', key,
                          f'regions bulletin no longer emits {key}')

    # Story focus (lib/core/story_focus.dart): memories are
    # player-visible only; hidden events never surface.
    focus_src = _read(root, 'lib/core/story_focus.dart')
    if not focus_src:
        rep.skipped.append('story focus (absent)')
    else:
        for token in ("e['private'] != true", "e['hidden'] != true",
                      "e['known'] != false", "'public', 'player'"):
            if token not in focus_src:
                rep.error('story_focus.visibility', token,
                          f'story_focus.dart lost visibility guard '
                          f'{token!r}')
        skip_match = re.search(r'const _skip = \{(.*?)\};', focus_src,
                               re.S)
        skip_words = re.findall(r"'([a-z]+)'",
                                skip_match.group(1)) \
            if skip_match else []
        if len(skip_words) != len(set(skip_words)) or not skip_words:
            rep.error('story_focus.skip', '_skip',
                      'story focus skip words repeat or are absent')

    # Engine capabilities (tools/capabilities.py): vocabulary and
    # review joins only. The source-hash seal is capabilities.py /
    # test_capabilities.py territory and is resealed per release;
    # this section must not duplicate it.
    capabilities_src = _read(root, 'tools/capabilities.py')
    if not capabilities_src:
        rep.skipped.append('capabilities (absent)')
    else:
        decisions = _py_literal(capabilities_src, 'DECISIONS') or set()
        hosts = _py_literal(capabilities_src, 'HOSTS') or set()
        if decisions != {'reuse', 'extend', 'add', 'defer',
                         'narrative'}:
            rep.error('capabilities.decisions', 'DECISIONS',
                      f'engine decisions {sorted(decisions)} drifted '
                      f'from the recorded vocabulary')
        if hosts != {'portable', 'linked', 'sandbox', 'offline',
                     'development'}:
            rep.error('capabilities.hosts', 'HOSTS',
                      f'engine hosts {sorted(hosts)} drifted from '
                      f'the recorded vocabulary')
        update_src = _read(root, 'tools/update_game.py')
        version_match = re.search(r'^VERSION = "(\d+\.\d+\.\d+)"',
                                  update_src, re.M)
        if version_match:
            review_rel = f'docs/engine/{version_match.group(1)}.json'
            review_src = _read(root, review_rel)
            if not review_src:
                rep.error('capabilities.review', review_rel,
                          f'no engine review at {review_rel}')
            else:
                review = json.loads(review_src)
                if review.get('version') != version_match.group(1):
                    rep.error('capabilities.review', review_rel,
                              'engine review version disagrees with '
                              'update_game VERSION')
                for system, area in sorted(
                        review.get('systems', {}).items()):
                    if area.get('decision') not in decisions:
                        rep.error('capabilities.review', system,
                                  f'{system} decision outside '
                                  f'DECISIONS')
                    if not set(area.get('hosts', [])) <= hosts:
                        rep.error('capabilities.review', system,
                                  f'{system} hosts outside HOSTS')
                    for rel in area.get('owners', []) \
                            + area.get('tests', []):
                        if not (root / rel).exists():
                            rep.error('capabilities.review', system,
                                      f'{system} evidence {rel} '
                                      f'does not exist')

    # Consequences (tools/consequences.py): disposition metrics
    # join the state-engine fixture vocabulary; the direct-subject
    # row stays pinned to that fixture.
    consequences_src = _read(root, 'tools/consequences.py')
    if not consequences_src:
        rep.skipped.append('consequences (absent)')
    else:
        # RULES values call dict(...), so ast.literal_eval cannot
        # read them; walk the assignment node instead.
        rules = {}
        for node in ast.parse(consequences_src).body:
            if isinstance(node, ast.Assign) and any(
                    isinstance(t, ast.Name) and t.id == 'RULES'
                    for t in node.targets):
                for key_node, value_node in zip(node.value.keys,
                                                node.value.values):
                    effects_node, reliability_node = value_node.elts
                    effects = {}
                    if isinstance(effects_node, ast.Call):
                        effects = {kw.arg: ast.literal_eval(kw.value)
                                   for kw in effects_node.keywords}
                    elif isinstance(effects_node, ast.Dict):
                        effects = ast.literal_eval(effects_node)
                    rules[ast.literal_eval(key_node)] = (
                        effects, ast.literal_eval(reliability_node))
        metrics = {'trust', 'respect', 'loyalty', 'rivalry',
                   'attraction'}
        state_src = _read(root, 'test/fixtures/state_engine.json')
        fixture_deltas = {}
        if state_src:
            disposition = json.loads(state_src).get('disposition', {})
            metrics = set(disposition.get('metrics', metrics))
            fixture_deltas = {row.get('code'): row for row in
                              disposition.get('event_deltas', [])}
        for code, (effects, reliability) in sorted(rules.items()):
            if not set(effects) <= metrics:
                rep.error('consequences.metrics', code,
                          f'{code} effects {sorted(effects)} outside '
                          f'disposition metrics {sorted(metrics)}')
            if not -5 <= reliability <= 5:
                rep.error('consequences.reliability', code,
                          f'{code} reliability {reliability} outside '
                          f'-5..5')
        pinned = fixture_deltas.get('PC_BETRAYED_ME')
        if pinned and 'PC_BETRAYED_ME' in rules:
            effects, reliability = rules['PC_BETRAYED_ME']
            if effects != pinned.get('deltas') \
                    or reliability != pinned.get('reliability'):
                rep.error('consequences.pinned', 'PC_BETRAYED_ME',
                          'PC_BETRAYED_ME drifted from the '
                          'state-engine fixture row it is pinned to')
        for name in ('DELAY', 'HOPS'):
            value = _py_literal(consequences_src, name)
            if not isinstance(value, int) or value <= 0:
                rep.error('consequences.vocab', name,
                          f'consequences {name} is not positive')

    # Casebook (tools/casebook.py): the offline exercise opens a
    # real intel theme at a place its zone allows, into the real
    # template.
    casebook_src = _read(root, 'tools/casebook.py')
    if not casebook_src:
        rep.skipped.append('casebook (absent)')
    else:
        theme_match = re.search(r"theme='([a-z]+)'", casebook_src)
        if theme_match and intel_bank:
            theme = theme_match.group(1)
            if theme not in intel_bank.get('cases', {}):
                rep.error('casebook.theme', theme,
                          f'casebook exercise theme {theme!r} is not '
                          f'an intel case')
        template = _read(root, 'tools/preview/casebook.html')
        if '/*PUBLIC_DATA*/' not in template:
            rep.error('casebook.template', 'casebook.html',
                      'casebook template lost its PUBLIC_DATA slot')

    # World sim (tools/world_sim.py): thread kinds and gate ranks.
    world_src = _read(root, 'tools/world_sim.py')
    if not world_src:
        rep.skipped.append('world sim (absent)')
    else:
        phases = _py_literal(world_src, 'PHASES') or ()
        kinds = _py_literal(world_src, 'KINDS') or {}
        if len(phases) != len(set(phases)) or not phases:
            rep.error('world_sim.phases', 'PHASES',
                      'world sim phases repeat or are absent')
        expected_kinds = {
            'gate': {'rank'},
            'operation': {'faction', 'stages'},
            'rumor': {'source', 'claim', 'route', 'ttl'},
            'job': {'payer', 'pay', 'activity', 'trait', 'outcome'},
        }
        if {k: set(v) for k, v in kinds.items()} != expected_kinds:
            rep.error('world_sim.kinds', 'KINDS',
                      f'world sim thread kinds {kinds} drifted from '
                      f'the recorded shapes')
        rank_match = re.search(
            r"entry\['rank'\] in \(([^)]*)\)", world_src)
        world_ranks = re.findall(r"'([A-Z]+)'",
                                 rank_match.group(1)) \
            if rank_match else []
        if world_ranks != TIER_LADDER_E_EX:
            rep.error('world_sim.ranks', 'rank',
                      f'world sim gate ranks {world_ranks} != '
                      f'E-EX ladder')

    # Decision (tools/decision.py): outcome vocabulary is recorded
    # exactly, so widening it (e.g. narrator flags[]) is a
    # deliberate contract change, never a silent edit.
    decision_src = _read(root, 'tools/decision.py')
    if not decision_src:
        rep.skipped.append('decision (absent)')
    else:
        allowed_match = re.search(r'allowed = \{([^}]*)\}',
                                  decision_src)
        allowed = set(re.findall(r"'([a-z_]+)'",
                                 allowed_match.group(1))) \
            if allowed_match else set()
        if allowed != {'investigation', 'scene',
                       'progression_updates', 'world_updates',
                       'social_updates', 'faction_exchange',
                       'appearance_updates'}:
            rep.error('decision.outcome', 'allowed',
                      f'decision outcome fields {sorted(allowed)} '
                      f'drifted from the recorded contract')
        for resolver in ('region', 'investigate'):
            if f"resolver']=='{resolver}'" not in decision_src \
                    and f'resolver"]==\'{resolver}\'' not in decision_src:
                rep.error('decision.resolver', resolver,
                          f'decision.py no longer maps the '
                          f'{resolver} resolver')
        if "{'prose','objective','choices'}" not in decision_src:
            rep.error('decision.narration', 'scene',
                      'decision narration no longer requires '
                      'prose/objective/choices')

    # ARC roster duplicate (tools/arc_roster.json): import_seed.py
    # appends these rows only when absent, so a stale blank here
    # reintroduces blanks on re-import. Rows must equal seed.
    arc_src = _read(root, 'tools/arc_roster.json')
    if not arc_src:
        rep.skipped.append('arc roster (absent)')
    else:
        arc_rows = json.loads(arc_src)
        arc_ids = [row.get('npc_id') for row in arc_rows]
        seed_arc = sorted(nid for nid in seed_by_id
                          if nid.startswith('ARC-'))
        if sorted(arc_ids) != seed_arc:
            rep.error('arc_roster.rows', 'arc_roster',
                      f'arc_roster ids {sorted(arc_ids)} != seed '
                      f'ARC ids {seed_arc}')
        for row in arc_rows:
            seed_row = seed_by_id.get(row.get('npc_id'), {})
            for field, value in row.items():
                if not str(value).strip():
                    rep.error('arc_roster.blank', row.get('npc_id'),
                              f"arc_roster {row.get('npc_id')} "
                              f'{field} is blank; re-import would '
                              f'reintroduce the blank')
                elif seed_row.get(field) != value:
                    rep.error('arc_roster.drift', row.get('npc_id'),
                              f"arc_roster {row.get('npc_id')} "
                              f'{field} {value!r} != seed '
                              f'{seed_row.get(field)!r}')

    # Crate THEMES resolution: every theme name either resolves in
    # a gear table or is in the recorded known-unresolved set.
    themes_map = _py_literal(progression_src, 'THEMES') or {}
    unresolved = {name for items in themes_map.values()
                  for name, _slot, _effect in items
                  if name not in resolvable}
    for name in sorted(unresolved - CRATE_THEME_KNOWN_UNRESOLVED):
        rep.error('themes.unresolved', name,
                  f'crate theme item {name!r} resolves in no gear '
                  f'table and is not in the recorded '
                  f'known-unresolved set')
    for name in sorted(CRATE_THEME_KNOWN_UNRESOLVED - unresolved):
        rep.error('themes.unresolved', name,
                  f'CRATE_THEME_KNOWN_UNRESOLVED record {name!r} is '
                  f'stale: it resolves now or left THEMES; remove '
                  f'the record')

    # Vocabulary agreement (docs/vocabulary.md).
    gate_src = _read(root, 'lib/core/gate.dart')
    inhabitants_src = _read(root, 'lib/core/inhabitants.dart')
    gate_ranks_match = re.search(r'const ranks = \[([^\]]*)\]',
                                 gate_src)
    gate_ranks = re.findall(r"'([A-Z]+)'", gate_ranks_match.group(1)) \
        if gate_ranks_match else []
    if gate_ranks != TIER_LADDER_E_S:
        rep.error('vocab.tiers', 'gate.dart',
                  f'gate ranks {gate_ranks} != E-S ladder')
    power_match = re.search(r'const ranksOfPower = \[([^\]]*)\]',
                            inhabitants_src)
    power_ranks = re.findall(r"'([A-Z]+)'", power_match.group(1)) \
        if power_match else []
    if power_ranks != TIER_LADDER_E_EX:
        rep.error('vocab.tiers', 'inhabitants.dart',
                  f'inhabitant ranks {power_ranks} != E-EX ladder')
    gate_xp = _py_literal(progression_src, 'GATE_XP') or {}
    if list(gate_xp) != TIER_LADDER_E_EX:
        rep.error('vocab.tiers', 'GATE_XP',
                  f'GATE_XP ranks {list(gate_xp)} != E-EX ladder')
    pool_meta_src = _read(root, 'assets/gate_loot_pools.json')
    if pool_meta_src:
        pool_ranks = json.loads(pool_meta_src).get('meta', {}) \
            .get('ranks', [])
        if pool_ranks != TIER_LADDER_E_EX:
            rep.error('vocab.tiers', 'gate_loot_pools',
                      f'loot pool ranks {pool_ranks} != E-EX ladder')
    registry_tiers = {row.get('tier') for row in registry.values()}
    if not registry_tiers <= set(TIER_LADDER_E_S):
        rep.error('vocab.tiers', 'registry',
                  f'registry tiers {sorted(registry_tiers)} escape '
                  f'the E-S gear ladder (EX is never a gear tier)')
    prefixes = {}
    for npc in npcs:
        prefix = re.match(r'^[A-Z]+', npc['npc_id']).group(0)
        prefixes.setdefault(prefix, set()).add(npc['faction_id'])
    if set(prefixes) != set(ID_PREFIX_FACTION):
        rep.error('vocab.prefixes', 'prefixes',
                  f'seed ID prefixes {sorted(prefixes)} != recorded '
                  f'{sorted(ID_PREFIX_FACTION)}')
    for prefix, factions_seen in sorted(prefixes.items()):
        want = ID_PREFIX_FACTION.get(prefix)
        if want is not None and factions_seen != {want}:
            rep.error('vocab.prefixes', prefix,
                      f'prefix {prefix} factions '
                      f'{sorted(factions_seen)} != recorded {want}')
    location_types = {row.get('type') for row in locations}
    if location_types != LOCATION_TYPES:
        rep.error('vocab.location_types', 'type',
                  f'location types {sorted(location_types)} != '
                  f'recorded {sorted(LOCATION_TYPES)}')
    if doctrine != catalog - {'NONE'} or set(names) != doctrine:
        rep.error('vocab.factions', 'doctrine',
                  'doctrine, catalog-minus-NONE and faction names '
                  'must be the same set')
    vocab_doc = _read(root, 'docs/vocabulary.md')
    if not vocab_doc:
        rep.skipped.append('vocabulary doc (absent)')
    else:
        for token in sorted(ID_PREFIX_FACTION) \
                + sorted(LOCATION_TYPES) \
                + ['E–S', 'E–EX', '19', '24'] \
                + SECRECY_SURFACES:
            if token not in vocab_doc:
                rep.error('vocab.doc', token,
                          f'docs/vocabulary.md does not record '
                          f'{token!r}')

    # Secrecy surfaces: hidden set, prose lint, password containment.
    sandbox_src = _read(root, 'lib/core/sandbox_context.dart')
    hidden_match = re.search(r'hiddenSites = \{([^}]*)\}', sandbox_src)
    hidden_sites = set(re.findall(r"'(LOC\d{3})'",
                                  hidden_match.group(1))) \
        if hidden_match else set()
    if sandbox_src and hidden_sites != HIDDEN_SITES:
        rep.error('secrecy.hidden_sites', 'sandbox_context',
                  f'hiddenSites {sorted(hidden_sites)} != recorded '
                  f'{sorted(HIDDEN_SITES)}')
    prose_src = _read(root, 'tools/prose_lint.py')
    if prose_src and 'Low Choir' not in prose_src:
        rep.error('secrecy.prose_lint', 'prose_lint',
                  'prose lint lost its Low Choir secrecy pattern')
    # The door password lives in seed lore (host-only) and nowhere
    # on a player/narrator surface checked here.
    choir_row = next((r for r in locations
                      if r['location_id'] == 'LOC032'), {})
    password_match = re.search(r'Password: [“"]([^”"]+)[”"]',
                               choir_row.get('key_lore_notes', ''))
    if password_match:
        password = password_match.group(1)
        for rel, src in (('lib/core/story_bank.dart', bank_src),
                         ('lib/core/narrative_context.dart',
                          _read(root,
                                'lib/core/narrative_context.dart')),
                         ('lib/core/sandbox_context.dart',
                          sandbox_src),
                         ('lib/core/story_focus.dart', focus_src),
                         ('assets/intel_cases.json', intel_bank_src)):
            if password in src:
                rep.error('secrecy.password', rel,
                          f'{rel} prints the LOC032 door password; '
                          f'it stays in host-only seed lore')
    # The one recorded story-bank surface: the choir case place.
    if bank_src and bank_src.count('Low Choir') != 1:
        rep.error('secrecy.story_bank', 'story_bank',
                  'story_bank Low Choir mentions changed from the '
                  'one recorded case place; review the secrecy '
                  'surface table before adding another')

    # Shipped-table fixture (test/fixtures/shipped_tables.json):
    # golden snapshot recomputed from the owning tables.
    shipped_src = _read(root, 'test/fixtures/shipped_tables.json')
    if not shipped_src:
        rep.skipped.append('shipped-table fixture (absent)')
    else:
        shipped, shipped_dupes = _json_no_dupes(shipped_src)
        if shipped_dupes:
            rep.error('shipped_fixture.schema', 'shipped_tables',
                      f'shipped fixture duplicate keys '
                      f'{shipped_dupes}')
        want_intel = {
            'recipe': intel_bank.get('recipe'),
            'cases': {k: {'zone': v.get('zone'),
                          'title': v.get('title')}
                      for k, v in sorted(
                          intel_bank.get('cases', {}).items())},
            'officers': dict(sorted(
                intel_bank.get('officers', {}).items())),
        }
        if shipped.get('intel') != want_intel:
            rep.error('shipped_fixture.intel', 'intel',
                      'shipped fixture intel snapshot drifted from '
                      'assets/intel_cases.json; update table and '
                      'fixture together')
        region_stages = _py_literal(regions_src, 'STAGES') or [] \
            if regions_src else []
        methods = _py_literal(regions_src, 'METHODS') or {} \
            if regions_src else {}
        want_regions = {
            'lanes': {k: {'tool': v[0], 'goods': list(v[1])}
                      for k, v in sorted(lanes.items())},
            'stages': [{'elapsed': s[0], 'stage': s[1],
                        'markup': s[2], 'fee': s[3]}
                       for s in region_stages],
            'methods': {k: {'minutes': v[0], 'percent': v[1]}
                        for k, v in sorted(methods.items())},
        }
        if shipped.get('regions') != want_regions:
            rep.error('shipped_fixture.regions', 'regions',
                      'shipped fixture regions snapshot drifted '
                      'from tools/regions.py')
        want_journeys = {'projects': [
            {'keywords': list(p[0]), 'project': p[1], 'title': p[2]}
            for p in projects]}
        counts = dict(intel_cases=len(want_intel['cases']),intel_officers=len(want_intel['officers']),
                      region_lanes=len(lanes),region_stages=len(region_stages),journey_projects=len(projects))
        if shipped.get('meta',{}).get('counts') != counts:
            rep.error('shipped_fixture.counts','counts','Recount shipped tables')
        if shipped.get('journeys') != want_journeys:
            rep.error('shipped_fixture.journeys', 'journeys',
                      'shipped fixture journeys snapshot drifted '
                      'from tools/journeys.py')

    # Doc stamps on contributor docs: present, and the stamped
    # version+build must match pubspec.yaml, so a release bump
    # forces a re-review/re-stamp instead of leaving a fossil.
    pubspec_match = re.search(r'^version:\s*(\d+\.\d+\.\d+\+\d+)',
                              _read(root, 'pubspec.yaml'), re.M)
    current_version = pubspec_match.group(1) if pubspec_match else None
    for rel in STAMPED_DOCS:
        doc_src = _read(root, rel)
        if not doc_src:
            continue
        stamp_match = re.search(DOC_STAMP_RE, doc_src)
        if not stamp_match:
            rep.error('doc.stamp', rel,
                      f'{rel} carries no doc stamp (Stamp: last '
                      f'reviewed against main <version> (<sha>), '
                      f'<date>)')
        elif current_version and \
                stamp_match.group(1) != current_version:
            rep.error('doc.stamp', rel,
                      f'{rel} stamp {stamp_match.group(1)} is stale; '
                      f're-review against main {current_version} '
                      f'and re-stamp')

    # --- Batch 3 contract convergence -----------------------------------
    # One narrator contract, parity matrix, error catalogue, live pool
    # sizes. Presence-aware: absent fixture skips, drift errors.
    contract_src = _read(root, 'test/fixtures/narrator_contract.json')
    if not contract_src:
        rep.skipped.append('narrator contract fixture (absent)')
    else:
        contract, contract_dupes = _json_no_dupes(contract_src)
        if contract_dupes:
            rep.error('contract.json', 'narrator_contract',
                      f'duplicate keys {contract_dupes}')
        keys = contract.get('response_keys', {})
        if keys.get('required') != ['prose', 'choices'] or \
                'flags' not in keys.get('optional', []) or \
                keys.get('echoes_dropped') != ['locationId']:
            rep.error('contract.keys', 'response_keys',
                      'contract must require prose/choices, accept '
                      'optional flags, and drop the locationId echo')
        flags_fx = {}
        flags_src = _read(root, 'test/fixtures/narrator_flags.json')
        if flags_src:
            flags_fx = json.loads(flags_src)
        cflags = contract.get('flags', {})
        if cflags.get('accepted') is not True or \
                cflags.get('max_per_turn') != 2 or \
                set(cflags.get('categories', [])) != set(
                    flags_fx.get('emission', {}).get('categories', {})) or \
                cflags.get('severities') != flags_fx.get(
                    'emission', {}).get('severities'):
            rep.error('contract.flags', 'flags',
                      'contract flags vocab disagrees with the '
                      'narrator_flags fixture or cap is not 2')
        salvage_ids = {c['id'] for c in
                       contract.get('salvage', {}).get('cases', [])}
        for needed in ('fenced_scene', 'echoed_location_wrong',
                       'flags_accepted', 'flags_malformed_scene_survives',
                       'requires_resolution', 'empty_prose'):
            if needed not in salvage_ids:
                rep.error('contract.salvage', needed,
                          f'contract salvage corpus lacks {needed}')
        # Prompt templates must not ask the AI for computed values:
        # scan policy-bearing sources for forbidden asks.
        forbidden = contract.get('policy', {}).get(
            'forbidden_template_asks', [])
        for rel in ('lib/core/narrative_context.dart',
                    'lib/core/campaign_play.dart',
                    'lib/core/generation.dart'):
            src = _read(root, rel).lower()
            for ask in forbidden:
                if ask in src:
                    rep.error('contract.template_ask', rel,
                              f'{rel} asks the AI to {ask!r}; engine '
                              f'computes, narrator uses results')
        if not contract.get('wiring_seams'):
            rep.error('contract.seams', 'wiring_seams',
                      'contract must flag exact wiring seams')

    parity_src = _read(root, 'test/fixtures/parity_matrix.json')
    if not parity_src:
        rep.skipped.append('parity matrix fixture (absent)')
    else:
        parity = json.loads(parity_src)
        surfaces = parity.get('surfaces', [])
        for row in parity.get('features', []):
            for surface in surfaces:
                if not row.get(surface):
                    rep.error('parity.matrix', row.get('feature'),
                              f'parity row lacks {surface} cell')
        pubspec_src = _read(root, 'pubspec.yaml')
        intel_bundled = 'intel_cases' in pubspec_src
        if parity.get('measured', {}).get('intel_cases_bundled') \
                is not intel_bundled:
            rep.error('parity.intel_pubspec', 'intel_cases',
                      'parity matrix intel bundling record disagrees '
                      'with pubspec.yaml')
        fingerprint_src = _read(root, 'tools/dispatch_fingerprint.json')
        if fingerprint_src:
            closure = json.loads(fingerprint_src).get('sources', [])
            if parity.get('measured', {}).get(
                    'dispatch_closure_sources') != closure:
                rep.error('parity.closure', 'dispatch',
                          'parity matrix closure record drifted from '
                          'dispatch_fingerprint.json')

    errors_src = _read(root, 'test/fixtures/error_catalogue.json')
    if not errors_src:
        rep.skipped.append('error catalogue fixture (absent)')
    else:
        catalogue = json.loads(errors_src)
        rows = {r['error']: r for r in catalogue.get('rows', [])}
        if len(rows) != len(catalogue.get('rows', [])):
            rep.error('errors.catalogue', 'rows',
                      'error catalogue has duplicate messages')
        for message, row in rows.items():
            if len(row.get('actionable', '')) < 40 or \
                    row.get('actionable', '').strip() == message:
                rep.error('errors.actionable', message[:40],
                          f'catalogue rewrite for {message!r} is not '
                          f'actionable')
        live_messages = set()
        for py_path in sorted((root / 'tools').glob('*.py')):
            if py_path.name.startswith('test'):
                continue
            tree = ast.parse(py_path.read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and getattr(
                        node.func, 'id', None) == 'require' and \
                        len(node.args) >= 2 and isinstance(
                        node.args[1], ast.Constant) and isinstance(
                        node.args[1].value, str):
                    live_messages.add(node.args[1].value)
                if isinstance(node, ast.Raise) and isinstance(
                        node.exc, ast.Call) and node.exc.args and \
                        isinstance(node.exc.args[0], ast.Constant) and \
                        isinstance(node.exc.args[0].value, str):
                    live_messages.add(node.exc.args[0].value)
        for dart_path in sorted((root / 'lib').rglob('*.dart')):
            for line in dart_path.read_text(
                    encoding='utf-8').splitlines():
                m = re.search(r"throw (?:const )?\w+\('([^']+)'\)", line)
                if m:
                    live_messages.add(m.group(1))
        for message in sorted(live_messages - set(rows)):
            rep.error('errors.catalogue', message[:40],
                      f'error {message!r} has no catalogue row; add '
                      f'its actionable rewrite')
        for message in sorted(set(rows) - live_messages):
            rep.error('errors.catalogue', message[:40],
                      f'catalogue row {message!r} is stale; no live '
                      f'site raises it')

    # Live pool sizes after the Batch 3 lift.
    life_src = _read(root, 'lib/core/life.dart')
    goal_match = re.search(r'String goal\(int day\) => \[(.*?)\]\[',
                           life_src, re.S)
    goals = re.findall(r"'([^']+)'", goal_match.group(1)) \
        if goal_match else []
    if len(goals) < 18 or len(set(goals)) != len(goals):
        rep.error('pool.life_goals', 'goals',
                  f'live life goal pool is {len(goals)}, want >=18 '
                  f'unique (Batch 3 lift)')
    contact_src = _read(root, 'lib/core/contact_web.dart')
    pools_match = re.search(
        r'static const pools = <String, List<String>>\{(.*?)\n  \};',
        contact_src, re.S)
    if pools_match:
        for circle, body in re.findall(
                r"'(\w+)': \[([^\]]*)\]", pools_match.group(1)):
            classes = re.findall(r"'([^']+)'", body)
            if len(classes) < 8 or len(set(classes)) != len(classes):
                rep.error('pool.contact_circles', circle,
                          f'{circle} contact pool is {len(classes)}, '
                          f'want >=8 unique')
    catalog_src = _read(root, 'lib/core/npc_catalog.dart')
    path_pools = re.findall(r'"paths": \[([^\]]*)\]', catalog_src)
    if len(path_pools) != 25 or any(
            len(re.findall(r'"[^"]+"', pool)) < 3
            for pool in path_pools):
        rep.error('pool.catalog_paths', 'paths',
                  'catalog paths must be >=3 for all 25 factions '
                  '(Batch 3 lift)')
    routes_src = _read(root, 'lib/core/routes.dart')
    duties_match = re.search(r'const duties = .*?\{(.*?)\n\};',
                             routes_src, re.S)
    duty_ids = re.findall(r"'([A-Z]+\d+)': \(",
                          duties_match.group(1)) if duties_match else []
    if len(duty_ids) < 58 or len(set(duty_ids)) != len(duty_ids):
        rep.error('pool.duties', 'duties',
                  f'live duties cover {len(duty_ids)} NPCs, want '
                  f'>=58 unique (Batch 3 lift)')
    for duty_id in duty_ids:
        if duty_id not in seed_by_id:
            rep.error('pool.duties', duty_id,
                      f'duty row for unknown seed NPC {duty_id}')
    flight_src = _read(root, 'tools/flight.py')
    incident_responses = _py_literal(flight_src, 'INCIDENT_RESPONSES')
    incidents = _py_literal(flight_src, 'INCIDENTS') or {}
    if incident_responses is not None and \
            set(incident_responses) != set(incidents):
        rep.error('pool.flight_responses', 'INCIDENT_RESPONSES',
                  'incident response table does not cover INCIDENTS '
                  'exactly')
    approach_match = re.search(r"'approach': \[([^\]]*)\]", forge_src)
    approach_pool = re.findall(r"'([a-z_]+)'",
                               approach_match.group(1)) \
        if approach_match else []
    if len(approach_pool) not in (6, 10):
        rep.error('pool.forge_approach', 'approach',
                  f'forge approach pool is {len(approach_pool)}; '
                  f'the recorded options are 6 (schema) or 10 '
                  f'(widened), see forge_approach_decision')
    # QoL spec agrees with live readCommands.
    play_src = _read(root, 'lib/core/campaign_play.dart')
    commands_match = re.search(r'readCommands = \{([^}]*)\}', play_src)
    live_commands = re.findall(r"'(/\w+)'",
                               commands_match.group(1)) \
        if commands_match else []
    if polish_src:
        qol = {r['id']: r for r in polish.get('qol_display', [])}
        menu_example = qol.get('menu_complete', {}).get('example', [])
        if set(menu_example) != set(live_commands):
            rep.error('qol.menu', 'menu_complete',
                      'QoL /menu example disagrees with live '
                      'readCommands')


    # D-006 career exercises + D-008 transfer parity pre-fills
    # The runtime exercise library must match the reviewed fixture.
    career_src = _read(root, 'test/fixtures/career_exercises.json')
    if not career_src or _read(root,'assets/career_exercises.json') != career_src:
        rep.error('career.runtime','assets/career_exercises.json','Rebuild from approved exercises')
    if not career_src:
        rep.skipped.append('career exercises fixture (absent)')
    else:
        ambitions_src = _read(root, 'tools/ambitions.py')
        for check_name, key, message in career_exercise_errors(
                json.loads(career_src),
                _py_literal(ambitions_src, 'PATHS'),
                _py_literal(ambitions_src, 'GENERAL'),
                _py_literal(ambitions_src, 'INCOME')):
            rep.error(check_name, key, message)

    transfer_src = _read(root, 'test/fixtures/transfer_parity.json')
    if not transfer_src:
        rep.skipped.append('transfer parity fixture (absent)')
    else:
        for check_name, key, message in transfer_parity_errors(
                json.loads(transfer_src)):
            rep.error(check_name, key, message)
        folder_src = _read(root, 'lib/core/campaign_folder.dart')
        if 'campaignRecords' not in folder_src:
            rep.error('transfer.parity', 'campaign_folder.dart',
                      'co-owner lib/core/campaign_folder.dart no longer '
                      'declares campaignRecords; re-review D-008 owners')
    # --- reunion knowledge fixture (D-010) -----------------------------
    # test/fixtures/reunion_knowledge.json is the synthetic
    # reunion.knowledge.v1 matrix (docs/width-targets.md): 3 evidence
    # states x 2 deadlines x 2 witness paths, 12 cases. Knowledge is
    # witnessed exactly when the witness was present; the deadline
    # and the record's existence grant nothing, and this first matrix
    # has no report deliveries. Custody/travel/time routing against
    # these goldens is ChatGPT's. Presence-aware.
    reunion_src = _read(root, 'test/fixtures/reunion_knowledge.json')
    if not reunion_src:
        rep.skipped.append('reunion knowledge fixture (absent)')
    else:
        reunion, reunion_dupes = _json_no_dupes(reunion_src)
        if reunion_dupes:
            rep.error('reunion.knowledge', 'reunion_knowledge',
                      f'fixture has duplicate keys {reunion_dupes}')
        for check_name, key, message in reunion_knowledge_errors(
                reunion):
            rep.error(check_name, key, message)
        # Exact regeneration: canonical bytes, regenerated twice,
        # must match the shipped fixture byte for byte.
        revision = reunion.get('revision') \
            if isinstance(reunion, dict) else None
        canonical = json.dumps(reunion_knowledge_fixture(revision),
                               indent=2) + '\n'
        regenerated = json.dumps(reunion_knowledge_fixture(revision),
                                 indent=2) + '\n'
        if canonical != regenerated or canonical != reunion_src:
            rep.error('reunion.knowledge', 'reunion_knowledge.json',
                      'fixture bytes differ from exact regeneration '
                      'of reunion.knowledge.v1 for its revision')
        intel_src = _read(root, 'tools/intel.py')
        if 'def proof' not in intel_src or 'custody' not in intel_src:
            rep.error('reunion.knowledge', 'intel.py',
                      'source tools/intel.py no longer declares '
                      'proof()/custody; re-review D-010 owners')

    # --- reunion evidence fixture (D-017) -----------------------------
    # test/fixtures/reunion_evidence.v1.json is the synthetic
    # reunion.evidence.v1 matrix (docs/width-targets.md): 3 journeys
    # x 2 presence x 2 knowledge x 2 prior_use, 24 cases. One
    # private hint exactly for a new, confirmed return from a
    # completed trip; cancelled gives no arrival cue, possible
    # presence reveals nothing, repeated use never hints again.
    # Receipt matching, cue selection and host parity are
    # ChatGPT's. Presence-aware.
    reunion_ev_src = _read(root, 'test/fixtures/reunion_evidence.v1.json')
    if not reunion_ev_src:
        rep.skipped.append('reunion evidence fixture (absent)')
    else:
        reunion_ev, reunion_ev_dupes = _json_no_dupes(reunion_ev_src)
        if reunion_ev_dupes:
            rep.error('reunion.evidence', 'reunion_evidence',
                      f'fixture has duplicate keys {reunion_ev_dupes}')
        for check_name, key, message in reunion_evidence_errors(
                reunion_ev):
            rep.error(check_name, key, message)
        revision = reunion_ev.get('revision') \
            if isinstance(reunion_ev, dict) else None
        canonical = json.dumps(reunion_evidence_fixture(revision),
                               indent=2) + '\n'
        regenerated = json.dumps(reunion_evidence_fixture(revision),
                                 indent=2) + '\n'
        if canonical != regenerated or canonical != reunion_ev_src:
            rep.error('reunion.evidence', 'reunion_evidence.v1.json',
                      'fixture bytes differ from exact regeneration '
                      'of reunion.evidence.v1 for its revision')
        spotlight_src = _read(root, 'tools/spotlight.py')
        if 'reunionLead' not in spotlight_src:
            rep.error('reunion.evidence', 'spotlight.py',
                      'source tools/spotlight.py no longer declares '
                      'reunionLead; re-review D-017 owners')

    # --- impression sources fixture (D-011) --------------------------
    # test/fixtures/impression_sources.json is the synthetic
    # impression.sources.v1 matrix (docs/width-targets.md): 4
    # channels x 3 identities x 2 corrections, 24 cases. A failed
    # report supplies no knowledge, an echo keeps the witness
    # origin so a repeated claim is never corroboration, masked
    # identities stay protected, and corrections are accepted
    # only with evidence of delivery. Observer-model integration
    # against these goldens is ChatGPT's. Presence-aware.
    impression_src = _read(
        root, 'test/fixtures/impression_sources.json')
    if not impression_src:
        rep.skipped.append('impression sources fixture (absent)')
    else:
        impression, impression_dupes = _json_no_dupes(
            impression_src)
        if impression_dupes:
            rep.error('impression.sources', 'impression_sources',
                      f'fixture has duplicate keys '
                      f'{impression_dupes}')
        for check_name, key, message in impression_sources_errors(
                impression):
            rep.error(check_name, key, message)
        # Exact regeneration: canonical bytes, regenerated twice,
        # must match the shipped fixture byte for byte.
        revision = impression.get('revision') \
            if isinstance(impression, dict) else None
        canonical = json.dumps(
            impression_sources_fixture(revision), indent=2) + '\n'
        regenerated = json.dumps(
            impression_sources_fixture(revision), indent=2) + '\n'
        if canonical != regenerated \
                or canonical != impression_src:
            rep.error('impression.sources',
                      'impression_sources.json',
                      'fixture bytes differ from exact '
                      'regeneration of impression.sources.v1 '
                      'for its revision')
        social_src = _read(root, 'tools/social.py')
        if "op=='receipt'" not in social_src \
                or "'report': 'sender recipient memory route'" \
                not in social_src:
            rep.error('impression.sources', 'social.py',
                      'source tools/social.py no longer declares '
                      'report/receipt handling; re-review D-011 '
                      'owners')

    # --- public event fixtures (D-012) --------------------------------
    # Provisional 1.21 incident coverage: PE005-PE032 beside the four
    # live templates (32 distinct causes), plus entry/ambush/
    # settlement matrices from issue 43. Presence-aware: absent
    # skips, half-present is an error, present must validate clean
    # against the live catalogue and resolvable gear names.
    public_event_paths = {
        'templates': 'test/fixtures/public_event.templates.v1.json',
        'entry': 'test/fixtures/public_event.entry.v1.json',
        'ambush': 'test/fixtures/public_event.ambush.v1.json',
        'settlement': 'test/fixtures/public_event.settlement.v1.json',
    }
    public_event_srcs = {key: _read(root, path)
                         for key, path in public_event_paths.items()}
    if not any(public_event_srcs.values()):
        rep.skipped.append('public event fixtures (absent)')
    elif not all(public_event_srcs.values()):
        rep.error('public_event.templates', 'fixtures',
                  'public event fixtures must ship together; '
                  'only some are present')
    else:
        public_event_fixtures = {}
        for key, src in public_event_srcs.items():
            fixture, dupes = _json_no_dupes(src)
            if dupes:
                rep.error(f'public_event.{key}', key,
                          f'fixture has duplicate keys {dupes}')
            public_event_fixtures[key] = fixture
            # Canonical bytes: regenerating the parsed fixture
            # twice must reproduce the shipped file byte for byte.
            canonical = json.dumps(fixture, indent=2) + '\n'
            regenerated = json.dumps(fixture, indent=2) + '\n'
            if canonical != regenerated or canonical != src:
                rep.error(f'public_event.{key}', key,
                          'fixture bytes differ from canonical '
                          'regeneration')
        try:
            live_public_events = json.loads(
                _read(root, 'assets/public_events.json')).get('rows')
        except ValueError:
            live_public_events = None
        gear_names = set(item_names)
        try:
            consumables = json.loads(
                _read(root, 'test/fixtures/consumables.json'))
            gear_names |= {row.get('name') for row in
                           consumables.get('consumables', [])
                           if isinstance(row, dict)}
        except ValueError:
            pass
        for check_name, key, message in public_event_errors(
                public_event_fixtures['templates'],
                public_event_fixtures['entry'],
                public_event_fixtures['ambush'],
                public_event_fixtures['settlement'],
                live_public_events, gear_names):
            rep.error(check_name, key, message)
        public_events_src = _read(root, 'tools/public_events.py')
        if 'public_event.v1' not in public_events_src or \
                'assets/public_events.json' not in public_events_src:
            rep.error('public_event.templates', 'public_events.py',
                      'source tools/public_events.py no longer '
                      'owns the live public_event.v1 catalogue; '
                      're-review D-012 owners')

    # --- force abilities fixture (A-015) ------------------------------
    # test/fixtures/force_abilities.v1.json is the force.abilities.v1
    # roster pre-fill ahead of any ability verb (LENGTH wiring, A-015).
    # Presence-aware: absent skips, present must validate clean.
    force_src = _read(root, 'test/fixtures/force_abilities.v1.json')
    if not force_src:
        rep.skipped.append('force abilities fixture (absent)')
    else:
        for check_name, key, message in force_abilities_errors(
                json.loads(force_src)):
            rep.error(check_name, key, message)

    # --- canon ownership fixture (A-025) -----------------------------
    # Nathan hard rules: prequel canon iconic gear is automatically
    # S; canon items are owner-bound and never vendor/pool/craft/kit
    # content. Presence-aware. Banned sourcing fixtures are scanned
    # when present; the pinned crafting fixture joins at the next
    # sheet-export regeneration (live sheet already drops the named
    # crystal recipe).
    surfaces = {}
    canon_src = _read(root, 'test/fixtures/canon_ownership.v1.json')
    if not canon_src:
        rep.error('canon.ownership', 'roster', 'Restore the canon ownership fixture')
    else:
        seed_ids = set()
        seed_src = _read(root, 'assets/seed.json')
        if seed_src:
            seed_ids = {n.get('npc_id') for n in
                        json.loads(seed_src).get('npcs', [])}
        surfaces = {}
        for rel in ('assets/gate_loot_pools.json',
                    'test/fixtures/crafting.json',
                    'test/fixtures/gate_loot_pools.idkeyed.v1.json',
                    'test/fixtures/vendor_stock.v1.json',
                    'test/fixtures/starting_kits.v1.json',
                    'test/fixtures/faction_role_loadouts.v1.json',
                    'test/fixtures/quest_reward_bands.v1.json',
                    'test/fixtures/enemy_family_drops.v1.json',
                    'test/fixtures/aegis_issue_contraband.v1.json'):
            text = _read(root, rel)
            if text:
                parsed = json.loads(text)
                # Commentary names past mistakes. Only actual entries can grant items.
                parsed.pop('meta', None)
                surfaces[rel] = json.dumps(parsed)
        for check_name, key, message in canon_ownership_errors(
                json.loads(canon_src), seed_ids, surfaces):
            rep.error(check_name, key, message)

    # --- artifact provenance + corruption fixtures (A-026) ------------
    # test/fixtures/artifact_provenance.v2.json is the
    # artifact.provenance.v2 roster (Sith Artifacts schema v3: 1-2
    # buffs + corruption rate, Nathan directive 2026-12-30) and
    # artifact_corruption.v1.json is the 0-100 corruption track with
    # portrait stages, NPC reactions and the 100% aura. Wiring is
    # LENGTH (ChatGPT). Presence-aware: absent skips, present must
    # validate clean.
    artifact_src = _read(root, 'test/fixtures/artifact_provenance.v2.json')
    artifact_fixture = None
    if not artifact_src:
        rep.error('artifact.provenance', 'fixture', 'Restore the reviewed artifact fixture')
    else:
        artifact_fixture = json.loads(artifact_src)
        for check_name, key, message in artifact_provenance_errors(
                artifact_fixture):
            rep.error(check_name, key, message)
    corruption_src = _read(
        root, 'test/fixtures/artifact_corruption.v1.json')
    if not corruption_src:
        rep.error('artifact.corruption', 'fixture', 'Restore the reviewed artifact fixture')
    else:
        for check_name, key, message in artifact_corruption_errors(
                json.loads(corruption_src), artifact_fixture):
            rep.error(check_name, key, message)
    # --- Old Republic gate loot fixture (A-027) ----------------------
    # test/fixtures/old_republic_gate_loot.v1.json is the
    # old_republic.gate_loot.v1 roster (44 S priceless OR canon items,
    # Nathan 2026-12-30) ahead of unique-draw gate wiring (LENGTH,
    # A-027). Sole exception to the A-025 canon loot-pool ban, scoped
    # to era=old_republic. Presence-aware: absent skips, present must
    # validate clean.
    or_src = _read(root, 'test/fixtures/old_republic_gate_loot.v1.json')
    if not or_src:
        rep.error('old_republic.gate_loot', 'roster', 'Restore the A-027 fixture')
    else:
        for check_name, key, message in \
                old_republic_gate_loot_errors(json.loads(or_src), surfaces):
            rep.error(check_name, key, message)

    # --- Force vocabulary fixture (A-008) ------------------------------
    # test/fixtures/force_vocabulary.json pins the drafted Force/ichor
    # replacements and the exact magick/sorcerer counts still shipped,
    # so the terms cannot spread before ChatGPT wires the rename
    # (Dispatch rebuild + saved-string alias resolution, LENGTH) and
    # the record goes stale the moment the rename lands.
    force_src = _read(root, 'test/fixtures/force_vocabulary.json')
    if not force_src:
        rep.skipped.append('force vocabulary fixture (absent)')
    else:
        force_fixture, force_dupes = _json_no_dupes(force_src)
        if force_dupes:
            rep.error('force.vocabulary', 'force_vocabulary',
                      f'fixture has duplicate keys {force_dupes}')
        shipped_counts = {
            surface: {'magick': len(re.findall(
                          'magick', _read(root, surface), re.I)),
                      'sorcerer': len(re.findall(
                          'sorcerer', _read(root, surface), re.I))}
            for surface in FORCE_VOCAB_SHIPPED}
        for check_name, key, message in force_vocabulary_errors(
                force_fixture, shipped_counts):
            rep.error(check_name, key, message)
        vocab_doc = _read(root, 'docs/vocabulary.md')
        for old, new, _kind, _owner in FORCE_VOCAB_APPROVED.values():
            if old not in vocab_doc or new not in vocab_doc:
                rep.error('force.vocabulary', old,
                          f'docs/vocabulary.md must record the '
                          f'A-008 alias {old!r} -> {new!r}')

    # --- portrait observation fixture (D-007) ----------------------------
    # test/fixtures/portrait_observations.json is the synthetic
    # portrait.observation.v1 matrix (docs/width-targets.md): five
    # display categories crossed with four observation events, 20
    # cases. Expected display is the last observed state, never the
    # latest hidden state: details(before) for unseen/unchanged,
    # details(after) for observed/cleared, where details() replicates
    # tools/portrait_view.py from reading (a disguise suppresses the
    # kit; private/hidden equipment and healed/removed records never
    # display). Each forbidden marker sits in the concealed input and
    # must stay out of the expected display. Presence-aware.
    portrait_src = _read(root, 'test/fixtures/portrait_observations.json')
    if not portrait_src:
        rep.skipped.append('portrait observation fixture (absent)')
    else:
        portrait, portrait_dupes = _json_no_dupes(portrait_src)
        if portrait_dupes:
            rep.error('portrait.json', 'portrait_observations',
                      f'fixture has duplicate keys {portrait_dupes}')
        if set(portrait) != {'schema', 'source', 'revision', 'rows'} or \
                portrait.get('schema') != 'portrait.observation.v1' or \
                portrait.get('source') != 'tools/portrait_view.py' or \
                not re.fullmatch(r'[0-9a-f]{40}',
                                 str(portrait.get('revision', ''))):
            rep.error('portrait.schema', 'portrait_observations',
                      'fixture needs schema portrait.observation.v1, '
                      'source tools/portrait_view.py, a full source '
                      'commit as revision, and rows')

        def _pv_visible(part):
            return (isinstance(part, dict)
                    and part.get('visible') is not False
                    and not part.get('hidden')
                    and not part.get('private')
                    and part.get('known') is not False
                    and part.get('visibility') in
                    (None, 'player', 'public', 'observed'))

        def _pv_string(x):
            return x.strip() if isinstance(x, str) and x.strip() else None

        def _pv_details(visual):
            if not isinstance(visual, dict):
                return []
            out = []
            mask = visual.get('disguise')
            if mask is not None and mask is not False:
                desc = mask.get('visible_description') \
                    if isinstance(mask, dict) else mask
                out.append(['Disguise',
                            _pv_string(desc) or 'Concealing attire'])
                return out
            kit = visual.get('equipment')
            parts = kit.values() if isinstance(kit, dict) else \
                kit if isinstance(kit, list) else [kit]
            for part in parts:
                if isinstance(part, dict):
                    part = part.get('name') if _pv_visible(part) else None
                if _pv_string(part):
                    out.append(['Equipped', _pv_string(part)])
            for key, label in [('injuries', 'Injury'),
                               ('cybernetics', 'Cybernetic')]:
                for part in visual.get(key, []) \
                        if isinstance(visual.get(key), list) else []:
                    if not _pv_visible(part) or \
                            part.get('status') in ('healed', 'removed'):
                        continue
                    line = ' · '.join(filter(None, [
                        _pv_string(part.get('location')),
                        _pv_string(part.get('visible_description'))]))
                    if line:
                        out.append([label, line])
            if _pv_string(visual.get('condition')):
                out.append(['Condition',
                            _pv_string(visual['condition'])])
            return out

        pv_categories = ['Equipped', 'Injury', 'Cybernetic',
                         'Condition', 'Disguise']
        pv_events = ['observed', 'unseen', 'unchanged', 'cleared']
        pv_rows = portrait.get('rows')
        if not isinstance(pv_rows, list):
            pv_rows = []
            rep.error('portrait.schema', 'rows',
                      'portrait fixture rows must be a list')
        pv_pairs = [(r.get('category'), r.get('event'))
                    for r in pv_rows if isinstance(r, dict)]
        pv_want = {(c, e) for c in pv_categories for e in pv_events}
        if len(pv_rows) != 20 or set(pv_pairs) != pv_want or \
                len(pv_pairs) != len(set(pv_pairs)):
            rep.error('portrait.coverage', 'rows',
                      'portrait fixture must hold exactly the 20 '
                      'category x event pairs, each once; missing '
                      f'{sorted(pv_want - set(pv_pairs))}, extra '
                      f'{sorted(set(pv_pairs) - pv_want)}')
        pv_ids = [r.get('id') for r in pv_rows if isinstance(r, dict)]
        if len(pv_ids) != len(set(pv_ids)) or any(
                not re.fullmatch(r'PV\d{3}', str(i)) for i in pv_ids):
            rep.error('portrait.id', 'ids',
                      'portrait ids must be unique PV plus three digits')
        for pv_row in pv_rows:
            if not isinstance(pv_row, dict):
                rep.error('portrait.shape', 'rows',
                          'portrait row is not an object')
                continue
            pv_id = pv_row.get('id')
            category, event = pv_row.get('category'), pv_row.get('event')
            before, after = pv_row.get('before'), pv_row.get('after')
            expected = pv_row.get('expected')
            if set(pv_row) != {'id', 'category', 'event', 'before',
                               'after', 'expected', 'revision',
                               'forbidden'} or \
                    category not in pv_categories or \
                    event not in pv_events or \
                    not isinstance(before, dict) or \
                    not isinstance(after, dict):
                rep.error('portrait.shape', pv_id,
                          'portrait row needs id, category, event, '
                          'before, after, expected, revision, forbidden '
                          'with a known category and event')
                continue
            if not isinstance(expected, list) or not expected or any(
                    not isinstance(pair, list) or len(pair) != 2 or
                    pair[0] not in pv_categories or
                    not _pv_string(pair[1]) for pair in expected):
                rep.error('portrait.shape', pv_id,
                          'expected must be a nonempty ordered list of '
                          '[display category, visible text] pairs')
                continue
            want_revision = 'keep' if event in ('unseen', 'unchanged') \
                else 'replace'
            if pv_row.get('revision') != want_revision:
                rep.error('portrait.revision', pv_id,
                          f'{event} case revision must be '
                          f'{want_revision}, not '
                          f'{pv_row.get("revision")!r}')
            source_visual = before if event in ('unseen', 'unchanged') \
                else after
            if expected != _pv_details(source_visual):
                rep.error('portrait.expected', pv_id,
                          'expected display is not the last observed '
                          f'state for a {event} {category} case')
            before_display = _pv_details(before)
            after_display = _pv_details(after)
            if event == 'unchanged' and before != after:
                rep.error('portrait.shape', pv_id,
                          'unchanged case before and after must match')
            if event in ('observed', 'cleared') and \
                    expected == before_display:
                rep.error('portrait.expected', pv_id,
                          f'{event} case display must change')
            if event == 'unseen' and after_display == before_display:
                rep.error('portrait.shape', pv_id,
                          'unseen case must carry a real hidden change')
            if event == 'observed' and category not in \
                    [pair[0] for pair in expected]:
                rep.error('portrait.expected', pv_id,
                          'observed case must show its category')
            if event == 'cleared':
                if category not in [pair[0] for pair in before_display]:
                    rep.error('portrait.shape', pv_id,
                              'cleared case must start with its '
                              'category on display')
                if category == 'Equipped':
                    shown = [pair[1] for pair in expected
                             if pair[0] == 'Equipped']
                    was = [pair[1] for pair in before_display
                           if pair[0] == 'Equipped']
                    if not set(was) - set(shown) or \
                            not set(shown) <= set(was):
                        rep.error('portrait.expected', pv_id,
                                  'cleared Equipped case must drop an '
                                  'item and keep the rest')
                elif category in [pair[0] for pair in expected]:
                    rep.error('portrait.expected', pv_id,
                              'cleared case still shows its category')
            forbidden = pv_row.get('forbidden')
            if not isinstance(forbidden, list) or not forbidden or \
                    len(forbidden) != len(set(forbidden)) or any(
                        not _pv_string(marker) for marker in forbidden):
                rep.error('portrait.forbidden', pv_id,
                          'forbidden must be a nonempty list of unique '
                          'private markers')
                continue
            for marker in forbidden:
                if marker not in json.dumps(after):
                    rep.error('portrait.forbidden', pv_id,
                              f'forbidden marker {marker} is not in '
                              'the concealed input')
                if marker in json.dumps(expected):
                    rep.error('portrait.forbidden', pv_id,
                              f'forbidden marker {marker} leaked into '
                              'the expected display')
                if event == 'unchanged' and \
                        marker not in json.dumps(before):
                    rep.error('portrait.forbidden', pv_id,
                              f'forbidden marker {marker} must be '
                              'concealed in both states')
                if event != 'unchanged' and \
                        marker in json.dumps(before):
                    rep.error('portrait.forbidden', pv_id,
                              f'forbidden marker {marker} must arrive '
                              'with the change, not precede it')
                if event != 'unseen' and \
                        marker in json.dumps(after_display):
                    rep.error('portrait.forbidden', pv_id,
                              f'forbidden marker {marker} is not '
                              'concealed in the latest state')
        pv_text = json.dumps(pv_rows).lower()
        if 'magic' in pv_text or '/home/' in pv_text:
            rep.error('portrait.canon', 'portrait_observations',
                      'fixture breaks canon locks (the Force, never '
                      'magic; no local paths in prose)')

    # --- item-sourcing fixtures (A-024) -------------------------------
    # Ten provisional fixtures (loot pools ID-keyed/enhanced, kits,
    # loadouts, family drops, Aegis issue/contraband, quest bands,
    # vendor stock, artifact placement, mod acquisition, sourcing).
    # The release requires every fixture and the complete pin.
    # Canonical resolution activates when the pinned sheet export
    # carries the post-#54 counts; until then internal checks run and
    # a smaller pin fails validation.
    sourcing_texts = {n: _read(root, 'test/fixtures/%s.json' % n)
                      for n in SOURCING_FIXTURES}
    if not any(sourcing_texts.values()):
        rep.error('item.sourcing', 'fixtures', 'Restore all ten sourcing fixtures')
    elif not all(sourcing_texts.values()):
        rep.error('item.sourcing', 'test/fixtures',
                  'A-024 sourcing fixtures must ship together; missing '
                  + ', '.join(n for n, t in sourcing_texts.items()
                              if not t))
    else:
        sourcing_fx = {}
        for fixture_name, text in sourcing_texts.items():
            doc, dupes = _json_no_dupes(text)
            sourcing_fx[fixture_name] = doc
            if dupes:
                rep.error('item.sourcing', fixture_name,
                          'fixture has duplicate keys %s' % dupes)
            if re.search(r'(?i)\bmagic\b', text):
                rep.error('item.sourcing', fixture_name,
                          'fixture breaks canon locks (the Force, '
                          'never magic)')
        canon = recipes = None
        export_path = root / 'test/fixtures/sheet_export.json'
        if export_path.exists():
            export = json.loads(export_path.read_text(encoding='utf-8'))
            sheet_rows = {n: [dict(zip(hdr, row)) for row in rows]
                          for n, _tab, hdr, rows in export['sheets']}
            if all(len(sheet_rows.get(n, [])) >= count
                   for n, count in SOURCING_CANON_COUNTS.items()):
                canon = {}
                for sheet, rows in sheet_rows.items():
                    if sheet == 'SGR_Crafting':
                        recipes = {r['RecipeID']: r['ItemID']
                                   for r in rows}
                        continue
                    for r in rows:
                        if 'ID' in r and 'Name' in r:
                            canon[r['ID']] = {
                                'name': r['Name'],
                                'tier': r.get('Tier'),
                                'sheet': sheet,
                                'tags': [t for t in
                                         r.get('Tags', '').split('|')
                                         if t]}
                registry_text = _read(root, 'assets/gear_registry.json')
                if registry_text:
                    for entry in json.loads(registry_text).get(
                            'gear', {}).values():
                        if entry.get('id') in canon:
                            canon[entry['id']]['rarity'] = \
                                entry.get('rarity')
        if canon is not None:
            # Resolve the proposed placements against the full A-023 roster.
            # The older five sample rows are archival browser input only.
            for key in list(canon):
                if canon[key]['sheet'] == 'SGR_Sith_Artifacts':
                    del canon[key]
            roster = json.loads((root / 'test/fixtures/artifact_provenance.v2.json').read_text(encoding='utf-8'))
            for artifact in roster['rows']:
                canon[artifact['id']] = dict(name=artifact['name'], tier=artifact['tier'],
                                              sheet='SGR_Sith_Artifacts', tags=[])
        if canon is None:
            rep.error('item.sourcing', 'pin', 'Restore the full gear pin for canonical checks')
        for check_name, key, message in sourcing_errors(
                sourcing_fx, canon, recipes, set(loc_ids)):
            rep.error(check_name, key, message)

    # --- placeholders in shipped data ------------------------------------
    for rel, src in (('assets/seed.json', _read(root, 'assets/seed.json')),
                     ('lib/core/sites.dart', sites_src),
                     ('lib/core/civic.dart', civic_src),
                     ('lib/core/story_bank.dart', bank_src),
                     ('tools/faction_gear.py', gear_src),
                     ('lib/core/narrative_context.dart',
                      _read(root, 'lib/core/narrative_context.dart')),
                     ('lib/core/inhabitants.dart',
                      _read(root, 'lib/core/inhabitants.dart')),
                     ('lib/core/gate.dart',
                      _read(root, 'lib/core/gate.dart'))):
        for token in PLACEHOLDERS:
            for m in re.finditer(re.escape(token), src):
                line = src[src.rfind('\n', 0, m.start()) + 1:
                           src.find('\n', m.start())].strip()
                rep.error('placeholder',
                          f"{rel}:{line.strip(chr(39) + chr(34) + ',()')}",
                          f'{rel} contains {token}: {line}')

    path = root / 'assets/public_events.json'
    if path.exists():
        try:
            source = json.loads(path.read_text(encoding="utf-8"))
            seen = set()
            if source.get("schema") != "public_event.v1" or not source.get("rows"):
                rep.error("event_catalogue", "schema", "Missing event catalogue")
            for row in source["rows"]:
                key = row["id"]
                if (not re.fullmatch(r"PE[0-9]{3}", key) or key in seen
                        or row["site"] not in ("market","transit","alley","freight")
                        or not all(type(row[k]) is int and 0 < row[k] <= 1440
                                   for k in ("warning","duration","trace","minutes"))
                        or row["minutes"] > row["duration"]
                        or not all(isinstance(row[k],str) and 0 < len(row[k].strip()) <= 320
                                   for k in ("sign","active","aftermath","option","result"))
                        or not (row["item"] is None or isinstance(row["item"],str) and row["item"].strip())):
                    rep.error("event_catalogue", key, "Invalid public event")
                seen.add(key)
        except (ValueError, AttributeError, TypeError, KeyError, OSError) as error:
            rep.error('event_catalogue', 'public_events', str(error))
    # A-020 remains a source patch, never a live map expansion in replay v1.
    import hashlib as patch_hash
    staged = 'test/fixtures/gate_sites_121.patch'
    if not (root/staged).is_file() or patch_hash.sha256((root/staged).read_bytes()).hexdigest() != '9a1b7580145b4a518956df3fc1e40dc33e118a12dad958deddb49f0e0bef1a20':
        rep.error('gate.staged', staged, 'Review the staged access and replay proposal')

    # --- gear browser fixture (A-024, presence-aware) -------------------
    # Baked in beside the NPC/Gate generator: dataset + loot pools
    # regenerated from the pinned export by
    # tools/gear_browser_export.py. Missing data, missing
    # pin or drift from regeneration bytes fails.
    gear_browser_src = _read(root, 'test/fixtures/gear_browser.v1.json')
    if not gear_browser_src:
        rep.error('gear.browser', 'dataset', 'Regenerate the required browser fixture')
    else:
        gear_browser, gear_browser_dupes = _json_no_dupes(
            gear_browser_src)
        for key in gear_browser_dupes:
            rep.error('gear.browser', key,
                      f'fixture has duplicate JSON key {key!r} in '
                      'gear_browser.v1.json')
        gb_stamp_text = _read(
            root, 'test/fixtures/sheet_export.stamp.json')
        gb_export_path = root / 'test/fixtures/sheet_export.json'
        if not gb_stamp_text or not gb_export_path.exists():
            rep.error('gear.browser', 'pin',
                      'gear_browser.v1.json must ship with its '
                      'pinned sheet export and stamp')
        else:
            gb_stamp = json.loads(gb_stamp_text)
            gb_digest = hashlib.sha256(
                gb_export_path.read_bytes()).hexdigest()
            if gb_digest != gb_stamp.get('sha256'):
                rep.error('gear.browser', 'sheet_export.json',
                          'sheet export does not hash to its stamp; '
                          'create a new input revision and update '
                          'the pin')
            gb_export = json.loads(
                gb_export_path.read_text(encoding='utf-8'))
            gb_sheet_rows = {
                name: [dict(zip(hdr, row)) for row in rows]
                for name, _tab, hdr, rows in gb_export['sheets']}
            for check_name, key, message in gear_browser_errors(
                    gear_browser, gb_stamp, gb_sheet_rows):
                rep.error(check_name, key, message)
            gb_canonical = json.dumps(
                gear_browser_expected(gb_stamp, gb_sheet_rows),
                indent=1, ensure_ascii=False) + '\n'
            if gb_canonical != gear_browser_src:
                rep.error('gear.browser', 'gear_browser.v1.json',
                          'fixture bytes differ from canonical '
                          'regeneration of gear.browser.v1 for its '
                          'pin; run tools/gear_browser_export.py')
            gb_tool_src = _read(root, 'tools/gear_browser_export.py')
            if 'def roll' not in gb_tool_src \
                    or 'def build_pools' not in gb_tool_src:
                rep.error('gear.browser', 'gear_browser_export.py',
                          'source tools/gear_browser_export.py no '
                          'longer declares roll()/build_pools(); '
                          're-review the A-024 generator')

    # --- accord heat fixture (A-028) ----------------------------------
    # test/fixtures/accord_heat.v1.json is the accord.heat.v1 model:
    # 7 bands tiling 0-100, 24 offenses, 7 witness types, 6
    # jurisdictions, 12 golden cases recomputed from the declared
    # formula. Presence-aware; wiring is ChatGPT LENGTH.
    heat_src = _read(root, 'test/fixtures/accord_heat.v1.json')
    if not heat_src:
        rep.error('accord.heat', 'bands', 'Restore the A-028 fixture')
    else:
        heat_fixture, heat_dupes = _json_no_dupes(heat_src)
        if heat_dupes:
            rep.error('accord.heat', 'accord_heat',
                      f'fixture has duplicate keys {heat_dupes}')
        for check_name, key, message in accord_heat_errors(heat_fixture):
            rep.error(check_name, key, message)

    # Validate the authored and compiled bank as data. No campaign import or execution.
    try:
        original, dup = _json_no_dupes(_read(root, 'skills/trait_cards_121.json'))
        published = _read(root, 'test/fixtures/trait_bank.v1.json')
        if dup or published != json.dumps(original, indent=2, sort_keys=True, ensure_ascii=False)+'\n':
            rep.error('traits.bank', 'source', 'Rebuild the trait bank from unique source keys')
        live = json.loads(_read(root, 'assets/public_events.json'))['rows']
        if sorted(x['id'] for x in original['incidents']) != sorted(x['id'] for x in live):
            rep.error('traits.bank', 'links', 'Match every live public event once')
        for name in ('traits','backgrounds','efficiencies'):
            ids = [row['id'] for row in original[name]]
            if not ids or len(ids) != len(set(ids)):
                rep.error('traits.bank', name, 'Missing or duplicate trait content')
    except (ValueError, KeyError, TypeError, OSError) as error:
        rep.error('traits.bank', 'shape', str(error))


    for _stem, _validate in (
            ('trait_evidence.v1', trait_evidence_errors),
            ('trait_depth.v1', trait_depth_errors),
            ('local_leads.v1', local_leads_errors),
            ('intervention_time.v1', intervention_time_errors),
            ('pursuit_decisions', pursuit_decisions_errors)):
        _raw = _read(root, f'test/fixtures/{_stem}.json')
        if not _raw:
            rep.error('traits.evidence', _stem, 'Restore the D-013/D-014 fixture')
            continue
        try:
            _data, _dupes = _json_no_dupes(_raw)
            if _dupes:
                rep.error('traits.evidence', _stem, f'Duplicate keys {_dupes}')
            if _stem=='trait_depth.v1':
                cards=json.loads(_read(root,'skills/trait_cards_121.json'))
                sources={x['id']:x['source'] for x in cards['traits']}
                if (cards['revision']!=_data['revision'] or sources!=
                        {x['trait_ref']:x['source'] for x in _data['card_depth']}):
                    rep.error('traits.depth','bank','Reconcile trait IDs, source families and revision')
            for _name, _key, _message in _validate(_data):
                rep.error(_name, _key, _message)
        except (ValueError, TypeError, AttributeError, KeyError, IndexError) as _exc:
            rep.error('traits.evidence', _stem, f'Invalid structure {_exc}')

    # All six proposals must travel together, even before settlement.
    for stem, validate in (
            ('bounty_hunting', bounty_hunting_errors),
            ('careers_force', careers_force_errors),
            ('careers_martial', careers_martial_errors),
            ('careers_civilian', careers_civilian_errors),
            ('careers_social', careers_social_errors),
            ('careers_combos', careers_combos_errors)):
        raw = _read(root, f'test/fixtures/{stem}.v1.json')
        if not raw:
            rep.error('career.fixture', stem, 'Restore the career proposal')
            continue
        try:
            data, dupes = _json_no_dupes(raw)
            if dupes:
                rep.error('career.fixture', stem, f'Duplicate keys {dupes}')
            for name, key, message in validate(data):
                rep.error(name, key, message)
        except (ValueError, TypeError, AttributeError, KeyError, IndexError) as exc:
            rep.error('career.fixture', stem, f'Invalid structure {exc}')

    # --- class TLC, unique group (A-043) -----------------------------
    # Presence-aware: ships with its fixture; class state/rank/job
    # wiring is ChatGPT LENGTH (docs/class-unique-tlc.md).
    unique_src = _read(root, 'test/fixtures/class_unique_tlc.v1.json')
    if unique_src:
        try:
            unique_fixture, unique_dupes = _json_no_dupes(unique_src)
            if unique_dupes:
                rep.error('class.unique.tlc', 'class_unique_tlc',
                          f'fixture has duplicate keys {unique_dupes}')
            for check_name, key, message in \
                    (class_unique_tlc_errors(unique_fixture) + class_gear_errors(unique_fixture,root)):
                rep.error(check_name, key, message)
        except (ValueError, TypeError, AttributeError, KeyError,
                IndexError) as exc:
            rep.error('class.unique.tlc', 'shape', f'Invalid structure {exc}')

    # --- trigger automation fixture (A-036) ---------------------------
    # 10 pure/idempotent/flag-never-block automations + 20 goldens.
    # Presence-aware; engine hook wiring is ChatGPT LENGTH.
    trig_src = _read(root, 'test/fixtures/trigger_automation.v1.json')
    if trig_src:
        trig_fixture, trig_dupes = _json_no_dupes(trig_src)
        if trig_dupes:
            rep.error('trigger.automation', 'trigger_automation',
                      f'fixture has duplicate keys {trig_dupes}')
        for check_name, key, message in \
                trigger_automation_errors(trig_fixture):
            rep.error(check_name, key, message)
        trig_tool_src = _read(root, 'tools/trigger_automation.py')
        if 'def run(' not in trig_tool_src \
                or 'AUTOMATIONS' not in trig_tool_src:
            rep.error('trigger.automation', 'trigger_automation.py',
                      'source no longer declares run()/AUTOMATIONS; '
                      're-review the A-036 suite')



    # --- creation defaults fixture (A-039) ---------------------------
    # 11 paths (hidden modifiers), 15 classes, 258 perks (165 signature).
    # Presence-aware; creation UI wiring is ChatGPT LENGTH.
    creation_src = _read(root, 'test/fixtures/creation_defaults.v1.json')
    if creation_src:
        creation_fixture, creation_dupes = _json_no_dupes(creation_src)
        if creation_dupes:
            rep.error('creation.defaults', 'creation_defaults',
                      f'fixture has duplicate keys {creation_dupes}')
        for check_name, key, message in \
                creation_defaults_errors(creation_fixture):
            rep.error(check_name, key, message)

    if creation_src:
        try:
            links,duplicates = _json_no_dupes(_read(root,'skills/class_roles_122.json'))
            if duplicates:
                rep.error('creation.roles','fixture','duplicate keys')
            catalog = _catalog_classes(_read(root,'lib/core/npc_catalog.dart'))
            for section,key,message in role_link_errors(links,creation_fixture,catalog):
                rep.error(section,key,message)
        except (ValueError,KeyError,TypeError,AttributeError):
            rep.error('creation.roles','shape','missing or malformed role links')

    # --- table manifest (A-038) --------------------------------------
    manifest_src = _read(root, 'test/fixtures/table_manifest.v1.json')
    if manifest_src:
        try:
            manifest_fixture, manifest_dupes = _json_no_dupes(manifest_src)
            if manifest_dupes:
                rep.error('table.manifest', 'table_manifest',
                          f'fixture has duplicate keys {manifest_dupes}')
            existing = manifest_files(root, manifest_fixture)
            for check_name, key, message in table_manifest_errors(
                    manifest_fixture, existing_paths=existing):
                rep.error(check_name, key, message)
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            rep.error('table.manifest', 'shape', str(exc))

    # --- class TLC stealth + support (A-042) -------------------------
    # Presence-aware; class-system wiring is ChatGPT LENGTH.
    class_tlc_src = _read(
        root, 'test/fixtures/class_tlc_stealth_support.v1.json')
    if class_tlc_src:
        try:
            class_tlc_fixture, class_tlc_dupes = _json_no_dupes(
                class_tlc_src)
            if class_tlc_dupes:
                rep.error('class.tlc.stealth_support', 'fixture',
                          f'fixture has duplicate keys {class_tlc_dupes}')
            for check_name, key, message in \
                    (class_tlc_stealth_support_errors(class_tlc_fixture) + class_gear_errors(class_tlc_fixture,root)):
                rep.error(check_name, key, message)
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            rep.error('class.tlc.stealth_support', 'shape', str(exc))

    # --- frontline class TLC fixture (A-044) -------------------------
    # Presence-aware; class verb/rank wiring is ChatGPT LENGTH.
    front_src = _read(root, 'test/fixtures/classes_frontline.v1.json')
    if front_src:
        front_fixture, front_dupes = _json_no_dupes(front_src)
        if front_dupes:
            rep.error('classes.frontline', 'classes_frontline',
                      f'fixture has duplicate keys {front_dupes}')
        for check_name, key, message in \
                (classes_frontline_errors(front_fixture) + class_gear_errors(front_fixture,root)):
            rep.error(check_name, key, message)

    for name in ('generator_compat', 'native_layout', 'device_exchange'):
        source = _read(root, f'test/fixtures/{name}.v1.json')
        if source or _read(root, 'lib/core/generator_contract.dart'):
            try:
                fixture, duplicates = _json_no_dupes(source)
                if duplicates:
                    raise ValueError('Duplicate keys in '+name)
                check_client_fixture(root, name, fixture)
            except (ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
                rep.error(name, 'shape', str(exc))

    return rep


def check_client_fixture(root, name, obj):
    if name == 'device_exchange':
        outcomes = {'fresh':'accept', 'repeat':'unchanged', 'stale':'hold',
                    'diverged':'hold', 'partial':'reject', 'pending_edit':'reject'}
        required = {(d,s) for d in ('to_device','from_device') for s in outcomes}
        if (set(obj) != {'schema','source','revision','rows'} or obj['schema'] != 'device.exchange.v1'
                or obj['source'] != 'tools/campaign_handoff.py' or obj['revision'] != '57d63e5'
                or not isinstance(obj['rows'], list) or len(obj['rows']) != len(required)):
            raise ValueError('Invalid device exchange fixture')
        for n,row in enumerate(obj['rows'],1):
            pair = (row['direction'],row['scenario'])
            if (set(row) != {'id','direction','scenario','result'} or row['id'] != f'DX{n:03d}'
                    or pair not in required or row['result'] != outcomes[pair[1]]):
                raise ValueError('Invalid exchange case')
            required.remove(pair)
        return
    native = name == 'native_layout'
    rows = obj['rows']
    schema = 'native.layout.v1' if native else 'generator.compat.v1'
    fields = {'schema', 'rows'}
    if not native:
        fields.update(('baseline', 'gate_count', 'profiles', 'gates'))
        if (obj['baseline'] != '1.22.1' or type(obj['gate_count']) is not int or obj['gate_count'] != 162
                or any(not re.fullmatch('[a-f0-9]{64}', obj[k]) for k in ('profiles', 'gates'))):
            raise ValueError('Invalid generation baseline')
        labels = json.loads(_read(root, 'lib/core/class_options.dart').split('const classNames = ')[1].split(';')[0])
        factions = set(re.findall(r'"id": "([A-Z0-9]+)"', _read(root, 'lib/core/npc_catalog.dart')))
    if obj['schema'] != schema or set(obj) != fields or not isinstance(rows, list) or len(rows) != (18 if native else 30):
        raise ValueError('Wrong fixture schema or count')
    seen = set()
    for i, row in enumerate(rows):
        key = ('NL' if native else 'GC') + f'{i+1:03d}'
        if row['id'] != key:
            raise ValueError('Missing or repeated case '+key)
        if native:
            w, h, scale = row['width'], row['height'], row['text_scale']
            pair = row['device'], row['scenario']
            valid = (set(row) == set('id device scenario width height text_scale panes'.split())
                     and pair[0] in ('phone','tablet','windows')
                     and pair[1] in ('portrait','narrow','keyboard','large_text','resize','offline')
                     and all(type(x) is int and x > 0 for x in (w, h, row['panes']))
                     and type(scale) in (int, float) and 1 <= scale <= 2
                     and row['panes'] == 1 + int(w >= 960 and h >= 420))
        else:
            pair = row['class_id'], row['scenario']
            valid = (set(row) == set('id class_id faction legacy_name scenario result'.split())
                     and pair[0] in labels and row['legacy_name'] == labels[pair[0]]
                     and row['faction'] in factions and pair[1] in ('legacy','conflict')
                     and row['result'] == ('match' if pair[1] == 'legacy' else 'reject'))
        if not valid or pair in seen:
            raise ValueError('Invalid or repeated case '+key)
        seen.add(pair)



# --- gear browser fixture (A-024) -------------------------------------
# test/fixtures/gear_browser.v1.json is the gear.browser.v1 dataset
# baked in beside the NPC/Gate generator (tools/generate.dart) and the
# sheet compiler (tools/gear_import.py): verbatim rows for every sheet
# in the pinned export plus deterministic loot_roll pools for the
# seeded roll in tools/gear_browser_export.py. The checks below
# replicate that generator from reading (no imports of game code, as
# elsewhere in this validator) and are pin-agnostic: counts, revision
# and sha256 come from the stamp, never from constants here, so a
# re-pin plus regeneration stays valid. Loot policy matches the gate
# loot pools: named/legendary rows (the legendary tag, the registry
# convention) are excluded from every pool, crafting recipes are
# browsable dataset rows and never loot, as are abilities and artifact samples.
# Only item sheets can enter preview pools. Presence-aware: absent skips, present must
# validate clean, and a fixture without its pin is an error.
GEAR_BROWSER_TIERS = ['E', 'D', 'C', 'B', 'A', 'S']
GEAR_BROWSER_POLICY = (
    'Named/legendary items excluded from every roll pool '
    '(unique loot, hand-placed), as in the gate loot pools; '
    'named means the sheet row carries the legendary tag. '
    'Recipes, abilities and artifact samples are reference only.')


def _gear_browser_row_id(sheet, row):
    for key in ('ID', 'RecipeID'):
        if isinstance(row, dict) and row.get(key):
            return row[key]
    if isinstance(row, dict):
        for key, value in row.items():
            if key.endswith('ID') and value:
                return value
    return None


def _gear_browser_named(row):
    tags = [t.strip() for t in (row.get('Tags') or '').split('|')]
    if 'legendary' in tags:
        return True
    if str(row.get('Named') or '').strip().lower() in ('true', 'yes'):
        return True
    return str(row.get('Rarity') or '').strip().lower() == 'legendary'


def gear_browser_expected(stamp, sheet_rows):
    """Canonical gear.browser.v1 document for a pin. Pure: no I/O."""
    counts = {name: len(rows) for name, rows in sheet_rows.items()}
    default, by_tier, by_sheet = [], {t: [] for t in
                                      GEAR_BROWSER_TIERS}, {}
    named_excluded = 0
    for sheet, rows in sheet_rows.items():
        if sheet not in ('SGR_Weapons', 'SGR_Armor', 'SGR_Accessories',
            'SGR_Consumables', 'SGR_Materials', 'SGR_Mods'):
            continue
        by_sheet[sheet] = []
        for row in rows:
            if _gear_browser_named(row):
                named_excluded += 1
                continue
            entry = {'sheet': sheet,
                     'id': _gear_browser_row_id(sheet, row)}
            default.append(entry)
            by_sheet[sheet].append(entry)
            tier = row.get('Tier') or row.get('BaseTier') or ''
            if tier in by_tier:
                by_tier[tier].append(entry)
    pools = {'default': default, 'by_tier': by_tier,
             'by_sheet': by_sheet}
    return {
        'schema': 'gear.browser.v1',
        'meta': {
            'table': 'SGR Gear Browser',
            'game': 'Star Gate Runner',
            'generator': 'tools/gear_browser_export.py',
            'generator_version': 1,
            'status': 'fixture',
            'input': {
                'path': 'test/fixtures/sheet_export.json',
                'revision': stamp.get('revision'),
                'sha256': stamp.get('sha256'),
                'sheets': counts,
            },
            'shape': 'sheets -> verbatim row dicts in export order '
                     '(crafting included); loot_roll.pools -> '
                     'default/by_tier/by_sheet [{sheet, id}] entries '
                     'resolving into sheets',
            'policy': GEAR_BROWSER_POLICY,
        },
        'counts': {
            'sheets': counts,
            'total_rows': sum(counts.values()),
            'loot_eligible': len(default),
            'named_excluded': named_excluded,
            'pools': {
                'default': len(default),
                'by_tier': {t: len(by_tier[t])
                            for t in GEAR_BROWSER_TIERS},
                'by_sheet': {s: len(entries) for s, entries
                             in by_sheet.items()},
            },
        },
        'sheets': sheet_rows,
        'loot_roll': {
            'policy': GEAR_BROWSER_POLICY,
            'tiers': GEAR_BROWSER_TIERS,
            'pools': pools,
        },
    }


def gear_browser_errors(fixture, stamp, sheet_rows):
    """A-024 checks; returns [(check, key, message)]. Pure: no I/O.

    fixture is the parsed gear_browser.v1.json, stamp the parsed
    sheet_export.stamp.json and sheet_rows the pinned export as
    {sheet: [row dicts]}. Byte identity with canonical regeneration
    is checked by the caller against gear_browser_expected().
    """
    name = 'gear.browser'
    errors = []
    if not isinstance(fixture, dict):
        return [(name, 'fixture', 'fixture must be a JSON object')]
    if not isinstance(stamp, dict) or not isinstance(sheet_rows, dict):
        return [(name, 'pin',
                 'gear browser fixture needs its pinned export and '
                 'stamp to validate against')]
    if fixture.get('schema') != 'gear.browser.v1':
        errors.append((name, 'schema',
                       f"schema must be 'gear.browser.v1', got "
                       f"{fixture.get('schema')!r}"))
    meta = fixture.get('meta') if isinstance(
        fixture.get('meta'), dict) else {}
    if meta.get('generator') != 'tools/gear_browser_export.py' \
            or meta.get('generator_version') != 1 \
            or meta.get('status') != 'fixture':
        errors.append((name, 'meta',
                       'meta must record generator '
                       'tools/gear_browser_export.py version 1 and '
                       'status fixture'))
    meta_input = meta.get('input') if isinstance(
        meta.get('input'), dict) else {}
    if meta_input.get('path') != 'test/fixtures/sheet_export.json' \
            or meta_input.get('revision') != stamp.get('revision') \
            or meta_input.get('sha256') != stamp.get('sha256'):
        errors.append((name, 'meta.input',
                       'meta.input path/revision/sha256 must match '
                       'the pinned sheet export stamp'))
    if meta.get('policy') != GEAR_BROWSER_POLICY:
        errors.append((name, 'meta.policy',
                       'meta.policy must state the named-excluded '
                       'loot policy verbatim'))
    sheets = fixture.get('sheets') if isinstance(
        fixture.get('sheets'), dict) else {}
    if set(sheets) != set(stamp.get('sheets') or {}):
        errors.append((name, 'sheets',
                       'dataset sheets must be exactly the sheets '
                       'in the stamp'))
    for sheet, rows in sheets.items():
        if not isinstance(rows, list):
            errors.append((name, sheet, 'sheet rows must be a list'))
            continue
        if len(rows) != (stamp.get('sheets') or {}).get(sheet):
            errors.append((name, sheet,
                           f'{sheet} holds {len(rows)} rows, stamp '
                           f"counts {(stamp.get('sheets') or {}).get(sheet)}"))
        ids = [_gear_browser_row_id(sheet, row) for row in rows
               if isinstance(row, dict)]
        if len(ids) != len(rows) or None in ids:
            errors.append((name, sheet,
                           f'{sheet} rows must all carry an ID'))
        if len(set(ids)) != len(ids):
            errors.append((name, sheet,
                           f'{sheet} IDs must be unique per sheet'))
    if sheets != sheet_rows:
        errors.append((name, 'sheets.verbatim',
                       'dataset rows must be verbatim from the '
                       'pinned export, in export order'))
    expected = gear_browser_expected(stamp, sheet_rows)
    if fixture.get('counts') != expected['counts']:
        errors.append((name, 'counts',
                       'counts manifest must match the stamp counts '
                       'and the pool sizes'))
    loot = fixture.get('loot_roll') if isinstance(
        fixture.get('loot_roll'), dict) else {}
    if loot.get('policy') != GEAR_BROWSER_POLICY \
            or loot.get('tiers') != GEAR_BROWSER_TIERS:
        errors.append((name, 'loot_roll',
                       'loot_roll must state the policy and the '
                       'E-S tiers'))
    pools = loot.get('pools') if isinstance(
        loot.get('pools'), dict) else {}
    dataset = {(sheet, _gear_browser_row_id(sheet, row)): row
               for sheet, rows in sheets.items()
               if isinstance(rows, list)
               for row in rows if isinstance(row, dict)}
    named = {key for key, row in dataset.items()
             if _gear_browser_named(row)}

    def pool_keys(entries):
        if not isinstance(entries, list):
            return None
        keys = []
        for entry in entries:
            if not isinstance(entry, dict) \
                    or set(entry) != {'sheet', 'id'}:
                return None
            keys.append((entry['sheet'], entry['id']))
        return keys

    default_keys = pool_keys(pools.get('default'))
    if default_keys is None:
        errors.append((name, 'pools.default',
                       'default pool must be [{sheet, id}] entries'))
    else:
        for key in default_keys:
            if key not in dataset:
                errors.append((name, str(key),
                               'default pool entry does not resolve '
                               'to a dataset row'))
            elif key in named:
                errors.append((name, str(key),
                               'named/legendary row must stay out '
                               'of the default pool (hand-placed)'))
            elif 'crafting' in key[0].lower():
                errors.append((name, str(key),
                               'crafting recipes are browsable, '
                               'never loot'))
        if len(set(default_keys)) != len(default_keys):
            errors.append((name, 'pools.default',
                           'default pool entries must be unique'))
    by_tier = pools.get('by_tier') if isinstance(
        pools.get('by_tier'), dict) else {}
    if set(by_tier) != set(GEAR_BROWSER_TIERS):
        errors.append((name, 'pools.by_tier',
                       'tier pools must be exactly E, D, C, B, A, S'))
    for tier in GEAR_BROWSER_TIERS:
        keys = pool_keys(by_tier.get(tier))
        if keys is None:
            errors.append((name, f'pools.by_tier.{tier}',
                           'tier pool must be [{sheet, id}] entries'))
            continue
        for key in keys:
            row = dataset.get(key)
            if row is None:
                errors.append((name, str(key),
                               f'tier {tier} pool entry does not '
                               'resolve to a dataset row'))
            elif (row.get('Tier') or row.get('BaseTier')) != tier:
                errors.append((name, str(key),
                               f'tier {tier} pool holds a '
                               f"{row.get('Tier') or row.get('BaseTier')} "
                               'row; tier pools are exact'))
            elif key in named:
                errors.append((name, str(key),
                               'named/legendary row must stay out '
                               'of every tier pool'))
    by_sheet = pools.get('by_sheet') if isinstance(
        pools.get('by_sheet'), dict) else {}
    for sheet, entries in by_sheet.items():
        keys = pool_keys(entries)
        if keys is None or any(key[0] != sheet for key in keys):
            errors.append((name, f'pools.by_sheet.{sheet}',
                           'sheet pool entries must all belong to '
                           'that sheet'))
            continue
        for key in keys:
            if key not in dataset:
                errors.append((name, str(key),
                               'sheet pool entry does not resolve '
                               'to a dataset row'))
            elif key in named:
                errors.append((name, str(key),
                               'named/legendary row must stay out '
                               'of every sheet pool'))
    if pools != expected['loot_roll']['pools']:
        errors.append((name, 'pools.canonical',
                       'pools must equal canonical regeneration '
                       'from the pinned export (export order, '
                       'named excluded, crafting never loot)'))
    if fixture != expected:
        errors.append((name, 'canonical',
                       'fixture must equal canonical regeneration '
                       'from the pinned export and stamp'))
    return errors


OR_GATE_FORBIDDEN = {
    'vendor_stock', 'generic_loot_pool', 'crafting', 'starting_kit',
    'quest_reward', 'enemy_drop', 'faction_loadout', 'aegis_issue',
    'gate_loot_below_a'}
OR_GATE_COUNTS = {'items': 44, 'existing': 14, 'additions': 30,
                  'owners': 23}


def old_republic_gate_loot_errors(fixture, surface_texts=None):
    """A-027 checks; returns [(check, key, message)]. Pure: no I/O.

    Nathan hard rule (2026-12-30): Old Republic era canon gear is
    powerful, priceless loot in gates ranked A and S only (EX, above
    S, included). This is the sole exception to the A-025 canon
    loot-pool ban, scoped to era=old_republic owners long dead:
    every other canon item stays owner-bound. OR items never enter
    generic pools, vendor stock, crafting, kits, quest rewards,
    enemy drops, faction loadouts, Aegis issue, or gates below A.
    One version exists; a draw removes it from the table.
    """
    name = 'old_republic.gate_loot'
    if not isinstance(fixture, dict) or \
            fixture.get('schema') != 'old_republic.gate_loot.v1':
        return [(name, 'schema', 'old republic gate loot schema drifted')]
    items = fixture.get('items') or []
    counts = fixture.get('counts') or {}
    for key, want in OR_GATE_COUNTS.items():
        if counts.get(key) != want:
            errors_key = (name, 'counts',
                          f'counts.{key} must be {want}')
            return [errors_key]
    errors = []
    if len(items) != OR_GATE_COUNTS['items']:
        errors.append((name, 'items', 'must hold 44 OR canon items'))
    ids = [i.get('item_id') for i in items if isinstance(i, dict)]
    if len(ids) != len(set(ids)):
        errors.append((name, 'items', 'duplicate OR item IDs'))
    if len({i.get('owner_label') for i in items
            if isinstance(i, dict)}) != OR_GATE_COUNTS['owners']:
        errors.append((name, 'owners', 'must span 23 OR owners'))
    for item in items:
        if not isinstance(item, dict):
            errors.append((name, 'items', 'OR item row is not an object'))
            continue
        iid = item.get('item_id')
        if item.get('era') != 'old_republic' or item.get('tier') != 'S':
            errors.append((name, str(iid),
                           'OR canon gear is era=old_republic, S tier'))
        if item.get('price_band') != 'priceless' or \
                item.get('vendor_price') is not None:
            errors.append((name, str(iid),
                           'OR canon gear is priceless: no vendor price'))
        if item.get('unique_quantity') != 1:
            errors.append((name, str(iid),
                           'one version exists: unique_quantity 1'))
        enh = item.get('enhancements') or []
        if item.get('sheet') == 'SGR_Sith_Artifacts':
            if not 1 <= len(enh) <= 2:
                errors.append((name, str(iid),
                               'artifact carries 1-2 buffs (A-026)'))
        elif len(enh) != 3 or any(
                tok.endswith('+2') or tok.endswith('+1') for tok in enh):
            errors.append((name, str(iid),
                           'top of S band: 3 owner enhancements, '
                           'no +1/+2 tokens'))
        gate = item.get('gate_loot') or {}
        if gate.get('ranks') != ['A', 'S', 'EX']:
            errors.append((name, str(iid),
                           'gate loot ranks are A/S/EX only, '
                           'never below A'))
        weights = gate.get('base_weight') or {}
        if not (0 < weights.get('A', 0) < weights.get('S', 0)
                < weights.get('EX', 0)):
            errors.append((name, str(iid),
                           'hand weights rise A < S < EX'))
        if gate.get('unique_draw') is not True or \
                gate.get('draw_removes_from_table') is not True:
            errors.append((name, str(iid),
                           'unique draw removes item from table'))
        if gate.get('site_affinity') not in \
                {'temple', 'tomb', 'forge', 'ruin'}:
            errors.append((name, str(iid),
                           'site affinity is temple/tomb/forge/ruin'))
        market = item.get('black_market') or {}
        if (market.get('aegis_flag') is not True or market.get('requires_provenance_event') is not True
                or market.get('price_band') != 'priceless' or legacy_heat(market.get('heat')) != 50):
            errors.append((name, str(iid), 'priceless resale requires provenance, heat 50 and an Accord flag'))
        if set(item.get('forbidden_paths') or []) != OR_GATE_FORBIDDEN:
            errors.append((name, str(iid),
                           'forbidden paths drifted: vendor/generic '
                           'pool/crafting/kit/quest/drop/loadout/'
                           'aegis/below-A stay closed'))
        if 'gate_loot_a_s' not in (item.get('allowed_paths') or []):
            errors.append((name, str(iid),
                           'gate_loot_a_s must be an allowed path'))
        bm = item.get('black_market') or {}
        if bm.get('requires_provenance_event') is not True or \
                bm.get('heat', 0) < 5 or bm.get('aegis_flag') is not True:
            errors.append((name, str(iid),
                           'black market: provenance event, heat 5, '
                           'Aegis flag'))
        if 'prior_owner' not in \
                (item.get('provenance_on_acquisition') or []):
            errors.append((name, str(iid),
                           'acquisition records prior-owner provenance'))
    sem = fixture.get('unique_draw_semantics') or {}
    if sem.get('quantity') != 1 or \
            'remove_from_table' not in str(sem.get('on_draw', '')):
        errors.append((name, 'unique_draw',
                       'unique-draw semantics drifted'))
    if surface_texts:
        for surface, text in surface_texts.items():
            hits = sorted(i for i in ids if i and i in text)
            if hits:
                errors.append((name, surface,
                               f'OR canon items in forbidden surface '
                               f'{surface}: {hits}'))
    return errors





ACCORD_HEAT_BANDS = (
    ('clear', 0, 0), ('noted', 1, 9), ('inquiry', 10, 24),
    ('wanted', 25, 44), ('hunted', 45, 69), ('sealed_hunt', 70, 89),
    ('aurek_manhunt', 90, 100),
)
ACCORD_HEAT_CUSTODY = ('none', 'cresh', 'besh', 'aurek', 'aurek_sealed')
ACCORD_HEAT_FLOORS = {'black_market_sale': 40,
                      'corruption_aura_exposure': 70}
ACCORD_HEAT_BANNED = ('rdr2', 'gta', 'red dead', 'grand theft auto',
                      'rockstar')


def legacy_heat(value):
    """Validate A-025 through A-027 on the A-028 scale without rewriting historical input."""
    if type(value) is not int or not 0 <= value <= 5:
        return -1
    return value * 10


def accord_heat_errors(fixture):
    """A-028: Aegis Accord heat model (accord.heat.v1).

    Bands tile 0-100 exactly; decay never accelerates as heat rises;
    offenses carry bounty + custody floor on the Aegis scale; witness
    and jurisdiction matrices are complete; golden cases recompute
    from the declared formula; pre-existing heat values reconcile by
    the x10 rescale; no source-game titles in data.
    """
    errors = []
    check = 'accord.heat'
    if not isinstance(fixture, dict) or fixture.get('schema') != 'accord.heat.v1':
        return [(check, 'accord_heat', 'schema must be accord.heat.v1')]
    text = json.dumps(fixture).lower()
    for banned in ACCORD_HEAT_BANNED:
        if banned in text:
            errors.append((check, banned,
                           f'source-game title {banned!r} in heat data'))
    bands = fixture.get('bands') or []
    got = [(b.get('id'), b.get('low'), b.get('high')) for b in bands]
    if got != list(ACCORD_HEAT_BANDS):
        errors.append((check, 'bands',
                       f'bands must tile 0-100 as {ACCORD_HEAT_BANDS}, '
                       f'got {got}'))
    decays = [b.get('decay_per_hour_los_broken') for b in bands[1:]]
    if any(d is None for d in decays) or decays != sorted(decays, reverse=True):
        errors.append((check, 'decay',
                       'decay must be monotonic non-increasing as band rises'))
    radii = [b.get('search_radius_m') for b in bands]
    if any(r is None for r in radii) or radii != sorted(radii):
        errors.append((check, 'search_radius',
                       'search radius must grow with band'))
    cards = {c.get('band') for c in fixture.get('narrator_cards') or []}
    if cards != {b[0] for b in ACCORD_HEAT_BANDS}:
        errors.append((check, 'narrator_cards',
                       'every band needs exactly one narrator card'))
    offenses = fixture.get('offenses') or []
    if len(offenses) < 20:
        errors.append((check, 'offenses',
                       f'severity table needs >=20 offenses, got {len(offenses)}'))
    off_by_id = {}
    for off in offenses:
        oid = off.get('id')
        if oid in off_by_id:
            errors.append((check, str(oid), 'duplicate offense id'))
        off_by_id[oid] = off
        if off.get('custody_floor') not in ACCORD_HEAT_CUSTODY:
            errors.append((check, str(oid),
                           'custody_floor off the Aegis scale'))
        if not isinstance(off.get('base_heat'), (int, float)) \
                or not 0 < off['base_heat'] <= 100:
            errors.append((check, str(oid), 'base_heat must be 1-100'))
        if not isinstance(off.get('bounty_credits'), (int, float)) \
                or off['bounty_credits'] < 0:
            errors.append((check, str(oid), 'bounty_credits must be >= 0'))
    witnesses = {w.get('id'): w for w in fixture.get('witness_types') or []}
    for required in ('civilian', 'faction_member', 'law_officer', 'droid',
                     'sensor_camera', 'force_sensitive', 'corruption_aura'):
        if required not in witnesses:
            errors.append((check, required, 'witness type missing'))
    for wid, wit in witnesses.items():
        if not 0 < (wit.get('reliability') or 0) <= 1:
            errors.append((check, str(wid), 'reliability must be (0,1]'))
    jurisdictions = {j.get('id'): j
                     for j in fixture.get('jurisdictions') or []}
    for required in ('republic_core', 'republic_frontier',
                     'imperial_remnant', 'hutt_space', 'mandalorian',
                     'unclaimed_frontier'):
        if required not in jurisdictions:
            errors.append((check, required, 'jurisdiction missing'))
    floors = (fixture.get('formula') or {}).get('floors') or {}
    if floors != ACCORD_HEAT_FLOORS:
        errors.append((check, 'floors',
                       f'heat floors must reconcile as {ACCORD_HEAT_FLOORS}'))
    recon = fixture.get('reconciliation') or []
    if len(recon) < 3:
        errors.append((check, 'reconciliation',
                       'old heat values must reconcile (black market, '
                       'aura, vendor gate)'))
    if len(fixture.get('bribe_channels') or []) != 6:
        errors.append((check, 'bribe_channels',
                       'bribery runs through the six named corruption hooks'))
    if not (fixture.get('bounty_hunters') or {}).get('alive_contract'):
        errors.append((check, 'bounty_hunters',
                       'alive is the contract, hunters included'))

    def band_of(heat):
        for bid, low, high in ACCORD_HEAT_BANDS:
            if low <= heat <= high:
                return bid
        return None

    for case in fixture.get('golden_cases') or []:
        cid = case.get('id')
        off = off_by_id.get(case.get('offense'))
        jur = jurisdictions.get(case.get('jurisdiction'))
        wit = witnesses.get(case.get('witness')) if case.get('witness') else None
        if off is None or jur is None or (case.get('witness') and wit is None):
            errors.append((check, str(cid), 'golden case references unknown row'))
            continue
        if wit is None:
            heat = 0
        else:
            heat = off['base_heat'] * wit['reliability'] \
                * jur['heat_multiplier'] * (1.0 - case.get('disguise', 0.0))
            if case.get('evidence_left'):
                heat *= 1.25
            heat += min(case.get('repeat_offender', 0) * 5, 20)
            heat = max(0, min(100, round(heat)))
            heat = max(heat, ACCORD_HEAT_FLOORS.get(off['id'], 0))
        if heat != case.get('expected_heat') \
                or band_of(heat) != case.get('expected_band'):
            errors.append((check, str(cid),
                           f'golden heat recomputes to {heat}/'
                           f'{band_of(heat)}, fixture says '
                           f"{case.get('expected_heat')}/"
                           f"{case.get('expected_band')}"))
    if len(fixture.get('golden_cases') or []) < 12:
        errors.append((check, 'golden_cases', 'need >=12 golden cases'))
    return errors




BOUNTY_HEAT_BANDS = ('clear', 'noted', 'inquiry', 'wanted', 'hunted',
                     'sealed_hunt', 'aurek_manhunt')
BOUNTY_TIERS = ('E', 'D', 'C', 'B', 'A', 'S')
BOUNTY_TERMS = ('alive', 'dead', 'either', 'capture', 'retrieval')
BOUNTY_BANNED = ('rdr2', 'gta', 'red dead', 'grand theft auto', 'rockstar',
                 'witcher', 'skyrim', 'fallout', 'cyberpunk')
BOUNTY_GEAR_ANCHORS = {'E': (80, 450), 'D': (250, 1000), 'C': (500, 1600),
                       'B': (1000, 2600), 'A': (2200, 5500), 'S': (5000, 15000)}


def bounty_hunting_errors(fixture):
    """A-029: bounty hunter career (bounty.hunting.v1).

    Payout bands monotonic with alive > dead at every tier; contracts
    complete and covering tier x terms x faction; licence/rank gating
    monotonic; item refs are canonical sheet IDs priced inside gear
    anchors; heat bands match accord.heat.v1 (A-028) by reference;
    golden payouts recompute; exercises carry no reward words; no
    source-game titles in data.
    """
    errors = []
    check = 'bounty.hunting'
    if not isinstance(fixture, dict) or fixture.get('schema') != 'bounty.hunting.v1':
        return [(check, 'bounty_hunting', 'schema must be bounty.hunting.v1')]
    text = json.dumps(fixture).lower()
    for banned in BOUNTY_BANNED:
        if banned in text:
            errors.append((check, banned, f'source-game title {banned!r} in bounty data'))
    if 'magic' in text:
        errors.append((check, 'canon', 'Force lock: no magic wording in bounty data'))
    bands = fixture.get('payout_bands') or []
    if [b.get('tier') for b in bands] != list(BOUNTY_TIERS):
        errors.append((check, 'payout_bands', 'bands must cover E-S in order'))
    prev_high = 0
    for band in bands:
        tier = band.get('tier')
        if not (band.get('dead_low', 0) < band.get('dead_high', 0)):
            errors.append((check, str(tier), 'dead band must be a range'))
        if band.get('dead_low', 0) < prev_high:
            errors.append((check, str(tier), 'payout bands must be monotonic across tiers'))
        prev_high = band.get('dead_high', 0)
        if not (band.get('alive_mult', 0) > 1):
            errors.append((check, str(tier), 'alive must pay more than dead'))
        if band.get('alive_low') != round(band.get('dead_low', 0) * band.get('alive_mult', 0)) \
                or band.get('alive_high') != round(band.get('dead_high', 0) * band.get('alive_mult', 0)):
            errors.append((check, str(tier), 'alive band must recompute from dead band x multiplier'))
    formula = fixture.get('payout_formula') or {}
    danger = formula.get('danger_mult') or {}
    bonuses = formula.get('bonuses') or {}
    cuts = formula.get('guild_cut') or {}
    if sorted(danger.values()) != list(danger.values()) or min(danger.values() or [0]) < 1:
        errors.append((check, 'danger_mult', 'danger multipliers must ascend from 1.0'))
    contracts = fixture.get('contracts') or []
    if len(contracts) < 36:
        errors.append((check, 'contracts', f'board seed needs >=36 contracts, got {len(contracts)}'))
    seen_ids, tiers_seen, terms_seen, factions, locs = set(), set(), set(), set(), set()
    band_by_tier = {b.get('tier'): b for b in bands}
    for c in contracts:
        cid = c.get('id')
        if cid in seen_ids:
            errors.append((check, str(cid), 'duplicate contract id'))
        seen_ids.add(cid)
        tiers_seen.add(c.get('tier')); terms_seen.add(c.get('terms'))
        factions.add(c.get('issuer_faction')); locs.add(c.get('location_id'))
        for field in ('target_name', 'archetype', 'crime', 'issuer_faction',
                      'location_id', 'tier', 'terms', 'protection', 'twist',
                      'base_credits', 'licence_min', 'rank_min', 'proof_required'):
            if not c.get(field):
                errors.append((check, str(cid), f'contract missing {field}'))
        if c.get('terms') not in BOUNTY_TERMS:
            errors.append((check, str(cid), 'terms off the contract vocabulary'))
        band = band_by_tier.get(c.get('tier')) or {}
        if not (band.get('dead_low', 0) <= c.get('base_credits', -1) <= band.get('dead_high', 0)):
            errors.append((check, str(cid), 'base_credits outside its tier band'))
        if c.get('licence_min') != band.get('licence_min') or c.get('rank_min') != band.get('rank_min'):
            errors.append((check, str(cid), 'licence/rank gate must match tier band'))
        if c.get('terms') in ('alive', 'capture') and not c.get('alive_pays_more'):
            errors.append((check, str(cid), 'alive/capture terms must pay the alive premium'))
    if tiers_seen != set(BOUNTY_TIERS):
        errors.append((check, 'coverage', 'contracts must cover every tier E-S'))
    if terms_seen != set(BOUNTY_TERMS):
        errors.append((check, 'coverage', 'contracts must cover every terms type'))
    if len(factions) < 8 or len(locs) < 2:
        errors.append((check, 'coverage', 'contracts need >=8 issuer factions and both posting hubs'))
    ranks = (fixture.get('path') or {}).get('ranks') or []
    if len(ranks) != 7 or [r.get('rank') for r in ranks] != list(range(1, 8)):
        errors.append((check, 'ranks', 'career needs exactly 7 ranks'))
    standings = [r.get('standing_min') for r in ranks]
    if standings != sorted(standings) or standings[0] != 0:
        errors.append((check, 'ranks', 'rank standing gates must ascend from 0'))
    licences = {l.get('id'): l for l in (fixture.get('path') or {}).get('licence_tiers') or []}
    for lic in ('unlicensed', 'provisional', 'licensed', 'sealed'):
        if lic not in licences:
            errors.append((check, lic, 'licence tier missing'))
    if licences.get('unlicensed', {}).get('legal_cover'):
        errors.append((check, 'unlicensed', 'unlicensed work must carry no legal cover'))
    heat = fixture.get('heat_reference') or {}
    if tuple(heat.get('bands') or ()) != BOUNTY_HEAT_BANDS:
        errors.append((check, 'heat_reference', 'heat bands must match accord.heat.v1'))
    if heat.get('independent_hunter_engagement_credits') != 10000:
        errors.append((check, 'heat_reference', 'independent engagement threshold stays 10000cr'))
    catalog = fixture.get('item_catalog') or []
    if len(catalog) < 18:
        errors.append((check, 'item_catalog', 'hunter gear catalog needs >=18 sheet items'))
    catalog_ids = set()
    for item in catalog:
        iid = item.get('item_id')
        catalog_ids.add(iid)
        if not isinstance(iid, str) or '-' not in iid:
            errors.append((check, str(iid), 'item ref must be a canonical sheet ID'))
        lo, hi = BOUNTY_GEAR_ANCHORS.get(item.get('tier'), (0, 0))
        if not (lo <= item.get('price_credits', -1) <= hi):
            errors.append((check, str(iid), 'price outside gear anchor for its tier'))
    for row in (fixture.get('target_generation') or {}).get('traits_counters') or []:
        if row.get('counter_item') not in catalog_ids:
            errors.append((check, str(row.get('trait')), 'trait counter must resolve to catalog item'))
    rivals = fixture.get('rivals') or []
    if len(rivals) < 8:
        errors.append((check, 'rivals', 'need >=8 named rival hunters'))
    for seed in ('CRIM011', 'AEGI013', 'AEGI014'):
        if seed not in {r.get('id') for r in rivals}:
            errors.append((check, seed, 'seed hunter hook missing from rivals'))
    for step in fixture.get('ambition_steps') or []:
        blob = json.dumps(step).lower()
        if 'xp' in blob or 'credit' in blob:
            errors.append((check, str(step.get('id')), 'exercise rows never grant rewards'))
    goldens = fixture.get('golden_cases') or []
    if len(goldens) < 12:
        errors.append((check, 'golden_cases', 'need >=12 golden cases'))
    terms_mult = {'dead': 1.0, 'either': 1.25, 'retrieval': 1.5}
    for case in goldens:
        band = band_by_tier.get(case.get('tier')) or {}
        mult = band.get('alive_mult') if case.get('terms') in ('alive', 'capture') \
            else terms_mult.get(case.get('terms'))
        if mult is None or case.get('danger') not in danger or case.get('licence') not in cuts:
            errors.append((check, str(case.get('id')), 'golden case references unknown row'))
            continue
        gross = case['base_credits'] * mult * danger[case['danger']] \
            * (1 + sum(bonuses[b] for b in case.get('bonuses') or []))
        net = round(gross * (1 - cuts[case['licence']])) - case.get('costs', 0)
        if net != case.get('expected_net'):
            errors.append((check, str(case.get('id')),
                           f'golden net recomputes to {net}, fixture says {case.get("expected_net")}'))
    return errors



CAREERS_FORCE_PATHS = ('jedi_order', 'sith_collective',
                       'nightsister_clan', 'independent_force_adept')
CAREERS_FORCE_HIDDEN = ('LOC027', 'LOC028', 'LOC032', 'LOC033')
CAREERS_FORCE_BANNED = ('magic', 'magick', 'sorcerer', 'kotor',
                        'old republic the game', 'swtor', 'fallen order',
                        'jedi academy', 'battlefront')
CAREERS_FORCE_NOT_LEARNABLE = ('FRC-0071', 'FRC-0072', 'FRC-0073')


def careers_force_errors(fixture):
    """A-030: Force career paths (careers.force.v1).

    Four catalog-backed paths (JEDI/SITH/NIGH classes plus the
    unaffiliated Independent Force Adept), five ranks and twelve
    seeded jobs each, FRC synergies inside the 95-ability roster,
    gear progression with no S-tier named canon rows (owner-bound,
    A-025), no jobs on hidden sites, corruption by provenance and
    witnessed choice only, payout/effect values as engine tokens.
    """
    check = 'careers.force'
    if not isinstance(fixture, dict) or \
            fixture.get('schema') != 'careers.force.v1':
        return [(check, 'careers_force',
                 'schema must be careers.force.v1')]
    errors = []
    text = json.dumps(fixture).lower()
    for banned in CAREERS_FORCE_BANNED:
        if banned in text:
            errors.append((check, banned,
                           f'banned term {banned!r} in Force career '
                           'data (Force/ichor lock, no source titles)'))
    paths = fixture.get('paths') or []
    if [p.get('id') for p in paths] != list(CAREERS_FORCE_PATHS):
        errors.append((check, 'paths',
                       f'paths must be {CAREERS_FORCE_PATHS} in order'))
    job_ids = set()
    totals = {'ranks': 0, 'jobs': 0, 'ambition_steps': 0,
              'narrator_cards': 0, 'specializations': 0,
              'ability_synergies': 0, 'gear_rows': 0}
    for path in paths:
        pid = path.get('id')
        for key in ('fantasy', 'entry_requirements', 'core_loop_verbs',
                    'economy', 'endgame_mastery', 'corruption_rule'):
            if not path.get(key):
                errors.append((check, str(pid), f'missing {key}'))
        if path.get('corruption_rule') != \
                'provenance_and_witnessed_choice_only_never_automatic':
            errors.append((check, str(pid),
                           'corruption must be provenance/witnessed, '
                           'never automatic'))
        ranks = path.get('ranks') or []
        totals['ranks'] += len(ranks)
        if [r.get('rank') for r in ranks] != [1, 2, 3, 4, 5] or \
                any(not r.get('unlocks') for r in ranks):
            errors.append((check, str(pid),
                           'need 5 sequential ranks with unlocks'))
        jobs = path.get('jobs') or []
        totals['jobs'] += len(jobs)
        if len(jobs) != 12:
            errors.append((check, str(pid),
                           f'need 12 seeded jobs, got {len(jobs)}'))
        tiers = [j.get('tier') for j in jobs]
        for tier in 'EDCBAS':
            if tier not in tiers:
                errors.append((check, str(pid),
                               f'job tiers must cover {tier}'))
        verbs = set(path.get('core_loop_verbs') or [])
        for job in jobs:
            jid = job.get('id')
            if jid in job_ids:
                errors.append((check, str(jid), 'duplicate job id'))
            job_ids.add(jid)
            if job.get('loc_id') in CAREERS_FORCE_HIDDEN or \
                    not re.fullmatch(r'LOC0(0[1-9]|[12][0-9]|3[0-4])',
                                     job.get('loc_id') or ''):
                errors.append((check, str(jid),
                               'job loc_id must be a public seed '
                               'location, never a hidden site'))
            if job.get('verb') not in verbs:
                errors.append((check, str(jid),
                               'job verb must be a core-loop verb'))
            if not (job.get('payout_token') or '').startswith(
                    'engine:payout:career_force:'):
                errors.append((check, str(jid),
                               'payout must be an engine token, '
                               'never an invented number'))
        steps = path.get('ambition_steps') or []
        totals['ambition_steps'] += len(steps)
        if len(steps) != 6:
            errors.append((check, str(pid), 'need 6 ambition steps'))
        cards = path.get('narrator_cards') or []
        totals['narrator_cards'] += len(cards)
        if [c.get('rank') for c in cards] != [1, 2, 3, 4, 5]:
            errors.append((check, str(pid),
                           'need one narrator card per rank'))
        specs = path.get('specializations') or []
        totals['specializations'] += len(specs)
        if len(specs) < 4:
            errors.append((check, str(pid),
                           'need >=4 specializations'))
        syn = path.get('ability_synergies') or []
        totals['ability_synergies'] += len(syn)
        if len(syn) < 8:
            errors.append((check, str(pid),
                           'need >=8 FRC synergies'))
        for row in syn:
            frc = row.get('frc') or ''
            if not re.fullmatch(r'FRC-00[0-9]{2}', frc) or \
                    not 1 <= int(frc[-2:]) <= 95:
                errors.append((check, str(pid),
                               f'FRC id {frc!r} outside the '
                               '95-ability roster'))
            if frc in CAREERS_FORCE_NOT_LEARNABLE:
                errors.append((check, str(pid),
                               f'{frc} is not learnable; it cannot '
                               'be a career synergy'))
        gear = path.get('gear_progression') or []
        totals['gear_rows'] += len(gear)
        if len(gear) < 10:
            errors.append((check, str(pid),
                           'need >=10 gear progression rows'))
        for row in gear:
            if row.get('tier') == 'S':
                errors.append((check, str(pid),
                               'S-tier named canon gear is '
                               'owner-bound (A-025), never career '
                               'progression stock'))
            if not re.fullmatch(
                    r'(WPN|ARM|CLO|CSM|MAT)-[0-9]{4}',
                    row.get('item_id') or ''):
                errors.append((check, str(pid),
                               f"gear id {row.get('item_id')!r} "
                               'off the table ID pattern'))
        if len(path.get('danger_failure_states') or []) < 5:
            errors.append((check, str(pid),
                           'need >=5 danger/failure states'))
        if len(path.get('faction_interactions') or []) < 5:
            errors.append((check, str(pid),
                           'need >=5 faction interactions'))
        if len(path.get('rival_peer_hooks') or []) < 4:
            errors.append((check, str(pid),
                           'need >=4 rival/peer NPC hooks'))
    by_id = {p.get('id'): p for p in paths}
    jedi_specs = {s.get('id') for s in
                  (by_id.get('jedi_order') or {}).get(
                      'specializations') or []}
    if not {'guardian', 'consular', 'sentinel'} <= jedi_specs:
        errors.append((check, 'jedi_order',
                       'Guardian/Consular/Sentinel specializations '
                       'are catalog classes and must be present'))
    if 'ichor' not in json.dumps(
            by_id.get('nightsister_clan') or {}).lower():
        errors.append((check, 'nightsister_clan',
                       'ichor tradition vocabulary required'))
    counts = fixture.get('counts') or {}
    want = dict(totals, paths=len(paths))
    if counts != want:
        errors.append((check, 'counts',
                       f'counts {counts} != recomputed {want}'))
    return errors



CAREERS_MARTIAL_PATHS = ('mandalorian_warrior', 'soldier_trooper',
                         'smuggler', 'covert_operative',
                         'crime_enforcer', 'aegis_agent',
                         'state_officer')
CAREERS_MARTIAL_FACTIONS = {'MAND', 'REPU', 'SEPA', 'REDR', 'CRIM',
                            'HUTT', 'VAGA', 'SHBR', 'NOCT', 'BLAC',
                            'SHCO', 'AEGI', 'HUNT'}
CAREERS_MARTIAL_SKILLS = {'Field calibration', 'Quiet authority',
                          'Measured focus', 'Counterstep',
                          'Steady aim', 'Brace for impact',
                          'Warm introduction', 'Jury-rigged fix',
                          'Quiet center', 'Closing distance'}
CAREERS_MARTIAL_GATES = [5, 15, 30, 55, 80]
CAREERS_MARTIAL_SOURCE_TITLES = ('edge of the empire',
                                 'age of rebellion',
                                 'force and destiny', 'grand theft',
                                 'blades in the dark', 'cyberpunk',
                                 'red dead', 'assassin\'s creed')


def careers_martial_errors(fixture):
    """A-031 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'careers.martial'
    errors = _fixture_envelope_errors(
        fixture, 'careers.martial.v1',
        'Nathan directive 2026-12-30 career TLC Group B; audit of '
        'main 1.20 catalog/kits/loadouts', name)
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if [r.get('id') for r in rows if isinstance(r, dict)] != \
            list(CAREERS_MARTIAL_PATHS):
        errors.append((name, 'rows',
                       'path roster/order drifted from the audited '
                       '7-path Group B roster'))
    seen_jobs = set()
    for row in rows:
        if not isinstance(row, dict):
            errors.append((name, 'row', 'path row must be an object'))
            continue
        pid = row.get('id', '?')
        if len(row.get('ranks') or []) != 5:
            errors.append((name, pid, 'each path needs exactly '
                                      '5 ranks'))
        else:
            gates = [r.get('standing_gate') for r in row['ranks']]
            if gates != CAREERS_MARTIAL_GATES:
                errors.append((name, pid,
                               'rank standing gates must be the '
                               'faction access thresholds '
                               '5/15/30/55/80'))
            if [r.get('rank') for r in row['ranks']] != [1, 2, 3, 4, 5]:
                errors.append((name, pid, 'ranks must run 1..5'))
        jobs = row.get('jobs') or []
        if len(jobs) != 12:
            errors.append((name, pid, 'each path needs exactly '
                                      '12 seed jobs'))
        tiers = set()
        for job in jobs:
            jid = job.get('id')
            if jid in seen_jobs:
                errors.append((name, str(jid), 'duplicate job id'))
            seen_jobs.add(jid)
            tiers.add(job.get('tier'))
            if job.get('sponsor_faction') not in \
                    CAREERS_MARTIAL_FACTIONS:
                errors.append((name, str(jid),
                               'sponsor faction outside the '
                               'audited catalog set'))
            loc = job.get('location') or ''
            if not re.fullmatch(r'LOC0\d\d', loc):
                errors.append((name, str(jid),
                               'job location must be a LOC id'))
        if not {'E', 'C', 'A'} <= tiers:
            errors.append((name, pid, 'jobs must span E, C and A '
                                      'tiers'))
        if len(row.get('ambition_steps') or []) != 6:
            errors.append((name, pid, 'each path needs exactly '
                                      '6 ambition steps'))
        if len(row.get('narrator_cards') or []) != 3:
            errors.append((name, pid, 'each path needs exactly '
                                      '3 narrator cards'))
        if not set(row.get('skill_synergies') or []) <= \
                CAREERS_MARTIAL_SKILLS:
            errors.append((name, pid, 'skill synergy outside the '
                                      'shipped 10-skill table'))
        gear = row.get('gear_progression') or []
        if {g.get('rank') for g in gear} != {1, 2, 3, 4, 5}:
            errors.append((name, pid, 'gear progression must '
                                      'cover ranks 1..5'))
        for g in gear:
            if not re.fullmatch(r'(WPN|ARM|CLO|CSM)-\d{4}',
                                g.get('item_id') or ''):
                errors.append((name, pid,
                               'gear ref must be a sheet item id'))
            if g.get('tier') == 'S':
                errors.append((name, pid,
                               'named/S gear is never career '
                               'progression stock'))
        if 'accord.heat.v1' not in \
                (row.get('danger') or {}).get('heat', ''):
            errors.append((name, pid, 'danger.heat must reference '
                                      'the accord.heat.v1 bands'))
        if len(row.get('core_loop_verbs') or []) < 6:
            errors.append((name, pid, 'core loop needs >=6 verbs'))
    blob = json.dumps(fixture).lower()
    for title in CAREERS_MARTIAL_SOURCE_TITLES:
        if title in blob:
            errors.append((name, 'source', f'source-game title '
                                           f'{title!r} in data'))
    if 'magic' in blob:
        errors.append((name, 'canon', 'canon lock: the Force, '
                                      'never magic'))
    return errors



CAREER_CIVILIAN_IDS = ('pilot', 'slicer', 'engineer_crafter', 'medic',
                       'merchant_trader', 'diplomat', 'scout_ranger',
                       'archaeologist', 'beast_handler', 'droid_specialist')
CAREER_CANONICAL_IDS = CAREER_CIVILIAN_IDS + (
    'bounty_hunter', 'soldier_mercenary', 'duelist',
    'assassin_infiltrator', 'jedi', 'sith', 'nightsister', 'force_adept')
CAREER_SOURCE_TITLES = ('edge of the empire', 'age of rebellion',
                        'force and destiny', 'fantasy flight')


def _career_prose_errors(name, key, value):
    errors = []
    text = json.dumps(value).lower()
    if 'magic' in text:
        errors.append((name, key, 'canon lint: the Force, never magic'))
    for title in CAREER_SOURCE_TITLES:
        if title in text:
            errors.append((name, key,
                           f'canon lint: source title {title!r} in data'))
    return errors


def careers_civilian_errors(fixture):
    """A-032 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'careers.civilian'
    errors = _fixture_envelope_errors(
        fixture, 'careers.civilian.v1',
        'docs/careers-civilian.md (A-032); audit of main 1.20.0', name)
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if [r.get('id') for r in rows if isinstance(r, dict)] != \
            list(CAREER_CIVILIAN_IDS):
        errors.append((name, 'rows',
                       'civilian roster must be the 10 audited paths '
                       'in canonical order'))
    flagged = fixture.get('flagged_additions') or []
    if not any(f.get('id') == 'entertainer_gambler'
               and f.get('status') == 'proposed_A033'
               for f in flagged if isinstance(f, dict)):
        errors.append((name, 'flagged_additions',
                       'entertainer_gambler must reference proposal A-033'))
    job_ids = set()
    for row in rows:
        if not isinstance(row, dict):
            errors.append((name, 'row', 'path row must be an object'))
            continue
        pid = row.get('id')
        errors += _career_prose_errors(name, str(pid), row)
        for field in ('fantasy', 'entry', 'reputation_faction',
                      'endgame_mastery', 'evidence_basis'):
            if not (isinstance(row.get(field), str)
                    and len(row[field]) >= 40):
                errors.append((name, str(pid),
                               f'{field} must be substantive prose'))
        if len(row.get('core_verbs') or []) != 6:
            errors.append((name, str(pid), 'exactly 6 core verbs'))
        ranks = row.get('ranks') or []
        if len(ranks) != 5 or [r.get('tier_band') for r in ranks] != \
                list('EDCBA'):
            errors.append((name, str(pid),
                           '5 ranks, tier bands E D C B A in order'))
        for rank in ranks:
            gear = rank.get('gear_ids') or []
            if len(gear) != 2 or len(set(gear)) != 2 or not all(
                    re.fullmatch(r'[A-Z]{3}-\d{4}', g or '')
                    for g in gear):
                errors.append((name, str(pid),
                               'each rank anchors 2 distinct table IDs'))
            if any(g.startswith(('ART-', 'FRC-')) for g in gear):
                errors.append((name, str(pid),
                               'artifacts/abilities are not gear anchors'))
        econ = row.get('economy') or {}
        band = econ.get('margin_pct_band') or []
        if len(band) != 2 or not (0 <= band[0] <= band[1] <= 90):
            errors.append((name, str(pid), 'margin band must be ordered'))
        if 'engine computes' not in (econ.get('engine_rule') or ''):
            errors.append((name, str(pid),
                           'economy must be engine-calculated'))
        jobs = row.get('jobs') or []
        if len(jobs) != 12:
            errors.append((name, str(pid), 'exactly 12 content jobs'))
        for job in jobs:
            if job.get('id') in job_ids:
                errors.append((name, str(job.get('id')), 'duplicate job id'))
            job_ids.add(job.get('id'))
            if not all(job.get(k) for k in
                       ('title', 'hook', 'client', 'risk', 'pay_band')):
                errors.append((name, str(job.get('id')),
                               'job needs title/hook/client/risk/pay_band'))
        if len(row.get('narrator_cards') or []) != 4:
            errors.append((name, str(pid), 'exactly 4 narrator cards'))
        steps = row.get('ambition_steps') or []
        if len(steps) != 6 or [s.get('step') for s in steps] != \
                [1, 2, 3, 4, 5, 6]:
            errors.append((name, str(pid), 'exactly 6 ambition steps'))
        if len(row.get('rivals_peers') or []) != 3:
            errors.append((name, str(pid), 'exactly 3 rivals/peers'))
    if len(job_ids) != 120:
        errors.append((name, 'jobs', f'120 jobs total, got {len(job_ids)}'))
    return errors


def careers_combos_errors(fixture):
    """A-032 combo matrix checks. Pure: no I/O."""
    name = 'careers.combos'
    errors = _fixture_envelope_errors(
        fixture, 'careers.combos.v1',
        'docs/careers-civilian.md combo section (A-032)', name)
    if not isinstance(fixture, dict):
        return errors
    errors += _career_prose_errors(name, 'fixture', fixture)
    canon = [c.get('id') for c in fixture.get('canonical_paths') or []
             if isinstance(c, dict)]
    targets = ('bounty_hunter', 'soldier_trooper', None, 'covert_operative',
               *CAREERS_FORCE_PATHS)
    for i, (ref, target) in enumerate(zip(fixture.get('canonical_paths', [])[10:], targets)):
        owner = 'parallel_bounty' if i == 0 else 'group_b' if i < 4 else 'group_a'
        status = 'proposal' if target else 'blocked_missing_path'
        if (ref.get('target', '') != target or ref.get('owner') != owner
                or ref.get('status') != status):
            errors.append((name, ref.get('id'), 'Verify path owner, target and eligibility'))
    if canon != list(CAREER_CANONICAL_IDS):
        errors.append((name, 'canonical_paths',
                       'canonical list must be the 18 audited path IDs'))
    rows = fixture.get('rows') or []
    expected = {(a, b) for i, a in enumerate(CAREER_CANONICAL_IDS)
                for b in CAREER_CANONICAL_IDS[i + 1:]}
    seen = set()
    signature = 0
    for row in rows:
        pair = tuple(row.get('pair') or ())
        if pair not in expected or pair in seen:
            errors.append((name, str(pair),
                           'pair must be a unique canonical unordered pair'))
        seen.add(pair)
        if row.get('tier') == 'signature':
            signature += 1
            if not all(row.get(k) for k in
                       ('hybrid', 'unlock', 'content_hook', 'dilution')):
                errors.append((name, str(pair),
                               'signature pair needs hybrid/unlock/hook/'
                               'dilution'))
        elif row.get('tier') == 'generic':
            if row.get('hybrid') is not None or \
                    'cap' not in (row.get('dilution') or ''):
                errors.append((name, str(pair),
                               'generic pair: no hybrid, dilution cap '
                               'required'))
        else:
            errors.append((name, str(pair), 'tier signature|generic only'))
    if seen != expected:
        errors.append((name, 'rows',
                       f'matrix must cover all {len(expected)} pairs, '
                       f'got {len(seen)}'))
    counts = fixture.get('pair_counts') or {}
    if counts != {'paths': 18, 'pairs_total': 153,
                  'signature': signature, 'generic': 153 - signature}:
        errors.append((name, 'pair_counts',
                       'pair_counts must recompute from the matrix'))
    if signature < 40:
        errors.append((name, 'signature',
                       'at least 40 signature synergies required'))
    rules = fixture.get('rules') or {}
    if 'never grant Force sensitivity' not in \
            (rules.get('force_rule') or ''):
        errors.append((name, 'rules',
                       'combos never grant Force sensitivity'))
    if 'owner-bound' not in (rules.get('canon_rule') or ''):
        errors.append((name, 'rules',
                       'named canon gear stays owner-bound in combos'))
    return errors




CAREER_SOCIAL_IDS = ('entertainer', 'gambler', 'dancer', 'companion')
CAREER_SOCIAL_SOURCE_TITLES = ('edge of the empire', 'age of rebellion',
                               'force and destiny', 'fantasy flight')


def careers_social_errors(fixture):
    """A-033 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'careers.social'
    errors = _fixture_envelope_errors(
        fixture, 'careers.social.v1',
        'docs/careers-social.md (A-033); audit of main 1.20.1', name)
    if not isinstance(fixture, dict):
        return errors
    text = json.dumps(fixture).lower()
    if 'magic' in text:
        errors.append((name, 'fixture',
                       'canon lint: the Force, never magic'))
    for title in CAREER_SOCIAL_SOURCE_TITLES:
        if title in text:
            errors.append((name, 'fixture',
                           f'canon lint: source title {title!r} in data'))
    doctrine = json.dumps(fixture.get('consent_doctrine') or {}).lower()
    for token in ('fade', 'refus', 'never forced', 'coercion'):
        if token not in doctrine:
            errors.append((name, 'consent_doctrine',
                           f'consent doctrine must state {token!r}'))
    gambling = fixture.get('gambling_system') or {}
    if 'engine' not in (gambling.get('engine_rule') or ''):
        errors.append((name, 'gambling_system',
                       'gambling must be engine-resolved'))
    if len(gambling.get('games') or []) != 5:
        errors.append((name, 'gambling_system', 'exactly 5 games'))
    combo = fixture.get('combo_extension') or {}
    if not isinstance(fixture.get('rows'), list):
        errors.append((name, 'rows', 'social roster is required'))
    if not isinstance(fixture.get('consent_doctrine'), dict) or (
            fixture['consent_doctrine'].get('adults_only') is not True or
            'never consent' not in fixture['consent_doctrine'].get('fees', '') or
            'never compel' not in fixture['consent_doctrine'].get('explicit_consent', '')):
        errors.append((name, 'consent', 'Require adult eligibility and voluntary participation'))
    n, k = len(CAREER_CANONICAL_IDS), len(CAREER_SOCIAL_IDS)
    added = n * k + k * (k - 1) // 2
    if (combo.get('base_paths'), combo.get('added_pairs'), combo.get('total_pairs')) != (
            n, added, n * (n - 1) // 2 + added):
        errors.append((name, 'combo_extension', 'Recompute unique pair counts'))
    allowed = set(CAREER_CANONICAL_IDS + CAREER_SOCIAL_IDS + CAREERS_MARTIAL_PATHS)
    seen = set()
    for row in combo.get('signature_pairs', []):
        pair = frozenset(row.get('pair', []))
        if (len(pair) != 2 or pair in seen or not pair <= allowed or
                not pair.intersection(CAREER_SOCIAL_IDS) or 'duelist' in pair):
            errors.append((name, 'combo_extension', 'Unknown, blocked or duplicate pair'))
        seen.add(pair)
    if len(combo.get('signature_pairs') or []) < 8:
        errors.append((name, 'combo_extension',
                       'at least 8 signature social pairs'))
    rows = fixture.get('rows') if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if [r.get('id') for r in rows if isinstance(r, dict)] != \
            list(CAREER_SOCIAL_IDS):
        errors.append((name, 'rows',
                       'social roster must be the 4 paths in order'))
    job_ids = set()
    tier_rank = {t: i for i, t in enumerate('EDCBAS')}
    for row in rows:
        if not isinstance(row, dict):
            errors.append((name, 'row', 'path row must be an object'))
            continue
        pid = row.get('id')
        for field in ('fantasy', 'entry', 'reputation_faction',
                      'endgame_mastery', 'evidence_basis'):
            if not (isinstance(row.get(field), str)
                    and len(row[field]) >= 40):
                errors.append((name, str(pid),
                               f'{field} must be substantive prose'))
        if len(row.get('core_verbs') or []) != 6:
            errors.append((name, str(pid), 'exactly 6 core verbs'))
        if len(row.get('specializations') or []) != 5:
            errors.append((name, str(pid), 'exactly 5 specializations'))
        if 'SEN' not in (row.get('attributes') or []):
            errors.append((name, str(pid),
                           'SEN carries charisma; must be an attribute'))
        ranks = row.get('ranks') or []
        if len(ranks) != 5 or [r.get('tier_band') for r in ranks] != \
                list('EDCBA'):
            errors.append((name, str(pid),
                           '5 ranks, tier bands E D C B A in order'))
        for rank in ranks:
            gear = rank.get('gear_ids') or []
            gtiers = rank.get('gear_tiers') or []
            if len(gear) != 2 or len(set(gear)) != 2 or not all(
                    re.fullmatch(r'[A-Z]{3}-\d{4}', g or '')
                    for g in gear):
                errors.append((name, str(pid),
                               'each rank anchors 2 distinct table IDs'))
            if any(g.startswith(('ART-', 'FRC-')) for g in gear):
                errors.append((name, str(pid),
                               'artifacts/abilities are not gear anchors'))
            if len(gtiers) != 2 or any(
                    tier_rank.get(t, 9) > tier_rank[rank['tier_band']]
                    for t in gtiers):
                errors.append((name, str(pid),
                               'gear tier must not exceed rank band'))
        econ = row.get('economy') or {}
        band = econ.get('margin_pct_band') or []
        if len(band) != 2 or not (-100 <= band[0] <= band[1] <= 90):
            errors.append((name, str(pid), 'margin band must be ordered'))
        credits = econ.get('income_credits_by_rank') or []
        if len(credits) != 5 or any(
                len(c) != 2 or c[0] > c[1] for c in credits):
            errors.append((name, str(pid),
                           'income credits: 5 ordered bands'))
        if 'engine computes' not in (econ.get('engine_rule') or ''):
            errors.append((name, str(pid),
                           'economy must be engine-calculated'))
        jobs = row.get('jobs') or []
        if len(jobs) != 12:
            errors.append((name, str(pid), 'exactly 12 content jobs'))
        for job in jobs:
            if job.get('id') in job_ids:
                errors.append((name, str(job.get('id')),
                               'duplicate job id'))
            job_ids.add(job.get('id'))
            if not all(job.get(k) for k in
                       ('title', 'hook', 'client', 'risk', 'pay_band')):
                errors.append((name, str(job.get('id')),
                               'job needs title/hook/client/risk/pay_band'))
        if len(row.get('narrator_cards') or []) != 4:
            errors.append((name, str(pid), 'exactly 4 narrator cards'))
        steps = row.get('ambition_steps') or []
        if len(steps) != 6 or [s.get('step') for s in steps] != \
                [1, 2, 3, 4, 5, 6]:
            errors.append((name, str(pid), 'exactly 6 ambition steps'))
        if len(row.get('rivals_peers') or []) != 3:
            errors.append((name, str(pid), 'exactly 3 rivals/peers'))
    if len(job_ids) != 48:
        errors.append((name, 'jobs', f'48 jobs total, got {len(job_ids)}'))
    return errors




# --- class TLC, unique group (A-043) ----------------------------------
# test/fixtures/class_unique_tlc.v1.json (class.unique.tlc.v1): Just a
# Girl (CLS-12, name-unlock wartime life, never a romance label), Grey
# Jedi (CLS-13) and Dark Jedi (CLS-15, frontline in the creation
# roster, unique TLC group) at bounty-hunter template depth. Class
# state, rank promotion, job draw and pay are ChatGPT LENGTH; this
# section pins the WIDTH content: exact roster identity against
# A-039, consent/agency, provenance-only corruption (never automatic,
# dark alignment included), canonical-ID cross-links, pay bands and
# hidden-modifier hygiene.
CLASS_UNIQUE_CLASSES = {
    'CLS-12': ('Just a Girl', 'Special (name unlock)', 'unique',
               'nathan_verbatim'),
    'CLS-13': ('Grey Jedi', 'Walk between light and dark', 'unique',
               'nathan_verbatim'),
    'CLS-15': ('Dark Jedi', 'Power without masters.', 'frontline',
               'proposed_pending_nathan_confirmation'),
}
CLASS_UNIQUE_PATHS = tuple(f'PTH-{i:02d}' for i in range(1, 12))
CLASS_UNIQUE_TIERS = ('E', 'D', 'C', 'B', 'A', 'S')
CLASS_UNIQUE_STANDING = (0, 15, 30, 50, 70, 90)
CLASS_UNIQUE_HIDDEN_LOCS = ('LOC027', 'LOC028', 'LOC032', 'LOC033')
CLASS_UNIQUE_NOT_LEARNABLE = ('FRC-0071', 'FRC-0072', 'FRC-0073')
CLASS_UNIQUE_BANNED = ('magic', 'magick', 'sorcerer', 'kotor', 'swtor',
                       'fallen order', 'jedi academy', 'battlefront',
                       'knights of the old republic')
CLASS_UNIQUE_FRC_ALIGN = {
    'FRC-0004': 'Dark', 'FRC-0007': 'Universal', 'FRC-0009': 'Universal',
    'FRC-0011': 'Universal', 'FRC-0012': 'Light', 'FRC-0013': 'Universal',
    'FRC-0014': 'Universal', 'FRC-0021': 'Light', 'FRC-0023': 'Dark',
    'FRC-0024': 'Dark', 'FRC-0025': 'Dark', 'FRC-0034': 'Dark',
    'FRC-0037': 'Light', 'FRC-0038': 'Dark', 'FRC-0040': 'Dark',
    'FRC-0041': 'Dark', 'FRC-0048': 'Dark', 'FRC-0051': 'Dark',
    'FRC-0058': 'Dark', 'FRC-0064': 'Universal', 'FRC-0088': 'Universal',
    'FRC-0092': 'Universal',
}


def class_gear_errors(fixture, root=None):
    """Check example IDs against the frozen sheets. These rows confer no custody."""
    root = root or Path(__file__).resolve().parents[1]
    sheets = json.loads((root/'test/fixtures/sheet_export.json').read_bytes())['sheets']
    items = {r[0]:(r[1],r[cols.index('Tier')]) for sheet,_,cols,rows in sheets
             if sheet in ('SGR_Weapons','SGR_Armor','SGR_Accessories',
                          'SGR_Consumables','SGR_Materials','SGR_Mods') for r in rows}
    excluded = {g['id'] for g in json.loads((root/'assets/gear_registry.json').read_bytes())['gear'].values()
                if g['named']}
    errors = []
    for c in fixture.get('classes',[]):
        for row in c.get('gear_progression',[]):
            refs = [dict(item_id=k) for k in row.get('canonical_item_ids',[])]
            for ref in refs+row.get('item_refs',[]):
                key = ref.get('item_id')
                label,tier = items.get(key,(None,None))
                if (not label or key in excluded or tier!=row.get('tier')
                        or ref.get('name',label)!=label or ref.get('tier',tier)!=tier):
                    errors.append(('class.gear',str(key),'use verified unnamed examples at the matching tier'))
    return errors


def class_unique_tlc_errors(fixture):
    """A-043 checks; returns [(check, key, message)]. Pure: no I/O."""
    check = 'class.unique.tlc'
    if not isinstance(fixture, dict) \
            or fixture.get('schema') != 'class.unique.tlc.v1':
        return [(check, 'class_unique_tlc',
                 'schema must be class.unique.tlc.v1')]
    errors = []
    text = json.dumps(fixture).lower()
    for banned in CLASS_UNIQUE_BANNED:
        if banned in text:
            errors.append((check, banned,
                           f'source title or canon wording {banned!r} '
                           'in class TLC data'))
    inv = fixture.get('invariants') or {}
    for key in ('width_only', 'engine_calculates',
                'hidden_modifiers_hidden', 'no_pc_speech',
                'no_source_titles_in_data', 'corruption_provenance_only'):
        if inv.get(key) is not True:
            errors.append((check, key, f'invariant {key} must be true'))
    if inv.get('automatic_corruption') is not False:
        errors.append((check, 'automatic_corruption',
                       'corruption is never automatic'))
    bands = fixture.get('pay_bands') or []
    if [b.get('tier') for b in bands] != list(CLASS_UNIQUE_TIERS):
        errors.append((check, 'pay_bands', 'bands must cover E-S in order'))
    band_by_tier, prev_high = {}, 0
    for band in bands:
        band_by_tier[band.get('tier')] = band
        if not (0 < band.get('low', 0) < band.get('high', 0)) \
                or band.get('low', 0) < prev_high:
            errors.append((check, str(band.get('tier')),
                           'pay bands must be monotonic ranges'))
        prev_high = band.get('high', 0)
    classes = fixture.get('classes') or []
    if [c.get('class_id') for c in classes] != list(CLASS_UNIQUE_CLASSES):
        errors.append((check, 'classes',
                       'classes must be CLS-12, CLS-13, CLS-15 in order'))
    leak = re.compile(r'\b(STR|CHA|INT|AGI|FRC|EMP|SEN|LUK|ENG|WILL)'
                      r'\s*[+-]\d')
    job_ids = set()
    totals = {'ranks': 0, 'specializations': 0, 'seed_jobs': 0,
              'narrator_cards': 0, 'ambition_steps': 0, 'path_combos': 0,
              'trait_affinities': 0, 'rival_hooks': 0, 'danger_states': 0,
              'gear_tier_rows': 0, 'frc_synergy_rows': 0}
    for cls in classes:
        cid = cls.get('class_id')
        want = CLASS_UNIQUE_CLASSES.get(cid)
        if want and (cls.get('name'), cls.get('description'),
                     cls.get('roster_group'),
                     cls.get('description_status')) != want:
            errors.append((check, str(cid),
                           'name, description, roster group and '
                           'description status must match A-039'))
        if cls.get('tlc_group') != 'unique':
            errors.append((check, str(cid), 'tlc_group must be unique'))
        identity = cls.get('identity') or {}
        for field in ('fantasy', 'core_question'):
            if not identity.get(field) or leak.search(identity[field]):
                errors.append((check, str(cid),
                               f'identity {field} missing or leaks a '
                               'hidden modifier'))
        if len(identity.get('verbs') or []) != 4 \
                or len(identity.get('not_this') or []) < 3:
            errors.append((check, str(cid),
                           'identity needs 4 verbs and not_this bounds'))
        consent = cls.get('consent_agency') or {}
        for key in ('adults_only', 'fade_to_black', 'refusal_final',
                    'pc_never_forced', 'fees_never_buy_consent',
                    'presentation_player_chosen'):
            if consent.get(key) is not True:
                errors.append((check, str(cid),
                               f'consent rule {key} must be true'))
        if consent.get('romance_label') is not False:
            errors.append((check, str(cid),
                           'no class here is a romance label'))
        if cid == 'CLS-12' and (cls.get('entry') or {}).get(
                'unlock') != 'name_unlock':
            errors.append((check, cid,
                           'Just a Girl stays a name-unlock chassis'))
        ranks = cls.get('ranks') or []
        totals['ranks'] += len(ranks)
        if [r.get('rank') for r in ranks] != list(range(1, 7)) \
                or tuple(r.get('standing_min') for r in ranks) \
                != CLASS_UNIQUE_STANDING \
                or any(not r.get('title') or not r.get('unlocks')
                       or not r.get('gate') or not r.get('witness')
                       for r in ranks):
            errors.append((check, str(cid),
                           'need 6 ranks, standing 0/15/30/50/70/90, '
                           'each with unlocks, gate and witness'))
        specs = cls.get('specializations') or []
        totals['specializations'] += len(specs)
        if len(specs) != 4 or len({s.get('id') for s in specs}) != 4 \
                or any(not s.get('focus') or not s.get('tradeoff')
                       or s.get('unlock_rank') not in (2, 3)
                       for s in specs):
            errors.append((check, str(cid),
                           'need 4 specializations with focus, '
                           'tradeoff and unlock rank 2-3'))
        loop = cls.get('core_loop') or {}
        if len(loop.get('steps') or []) != 6 or not loop.get('fail_forward'):
            errors.append((check, str(cid),
                           'core loop needs 6 steps and fail-forward'))
        frc = cls.get('frc_synergies') or []
        totals['frc_synergy_rows'] += len(frc)
        aligns = [s.get('alignment') for s in frc]
        for row in frc:
            aid = row.get('ability_id')
            if aid in CLASS_UNIQUE_NOT_LEARNABLE \
                    or CLASS_UNIQUE_FRC_ALIGN.get(aid) != row.get('alignment'):
                errors.append((check, str(aid),
                               'FRC synergy must be a learnable roster '
                               'row with its canonical alignment'))
            if not row.get('role') or not row.get('balance_cost'):
                errors.append((check, str(aid),
                               'FRC synergy needs role and balance cost'))
        if cid == 'CLS-12':
            if not frc or any(s.get('learned') for s in frc):
                errors.append((check, cid,
                               'Just a Girl FRC rows are mundane '
                               'counterplay, never learned abilities'))
        else:
            if len(frc) != 12 or len({s.get('ability_id')
                                      for s in frc}) != 12 \
                    or any(not s.get('learned') for s in frc):
                errors.append((check, str(cid),
                               'Force classes need 12 learned FRC '
                               'synergies'))
            if cid == 'CLS-13' and (aligns.count('Light') < 3
                                    or aligns.count('Dark') < 2):
                errors.append((check, cid,
                               'Grey Jedi synergies must span light '
                               'and dark'))
            if cid == 'CLS-15' and aligns.count('Dark') < 8:
                errors.append((check, cid,
                               'Dark Jedi synergies are dark-led'))
        gear = cls.get('gear_progression') or []
        totals['gear_tier_rows'] += len(gear)
        if [g.get('tier') for g in gear] != list(CLASS_UNIQUE_TIERS):
            errors.append((check, str(cid),
                           'gear progression must cover E-S in order'))
        for row in gear:
            refs = row.get('item_refs') or []
            if row.get('tier') == 'S':
                if refs or row.get('sourcing') != 'hand_placed_named_only':
                    errors.append((check, str(cid),
                                   'S gear is owner-bound hand-placed '
                                   'only, never class issue'))
            elif len(refs) != 3 or any(
                    ref.get('tier') != row.get('tier')
                    or not re.fullmatch(r'[A-Z]{3}-\d{4}',
                                        str(ref.get('item_id')))
                    for ref in refs):
                errors.append((check, str(cid),
                               'E-A gear rows need 3 canonical sheet '
                               'IDs at the row tier'))
        economy = cls.get('economy') or {}
        if economy.get('pay_bands_ref') != 'class_unique_pay_bands' \
                or len(economy.get('income_sources') or []) < 4 \
                or len(economy.get('costs') or []) < 3 \
                or not economy.get('anti_exploit'):
            errors.append((check, str(cid),
                           'economy needs pay band ref, income, costs '
                           'and an anti-exploit rule'))
        danger = cls.get('danger_failure') or []
        totals['danger_states'] += len(danger)
        if len(danger) != 6 or any(
                not d.get('trigger') or not d.get('failure_state')
                or not d.get('recovery') for d in danger):
            errors.append((check, str(cid),
                           'need 6 danger/failure states with recovery'))
        reputation = cls.get('reputation') or {}
        if len(reputation.get('tracks') or []) != 3 \
                or len(reputation.get('faction_interactions') or []) != 6:
            errors.append((check, str(cid),
                           'reputation needs 3 tracks and 6 faction '
                           'interactions'))
        rivals = cls.get('rival_hooks') or []
        totals['rival_hooks'] += len(rivals)
        if len(rivals) != 6 or any(
                not r.get('archetype') or not r.get('escalation')
                or len(r.get('resolution_routes') or []) != 3
                for r in rivals):
            errors.append((check, str(cid),
                           'need 6 rival hooks with escalation and '
                           '3 resolution routes'))
        jobs = cls.get('seed_jobs') or []
        totals['seed_jobs'] += len(jobs)
        tier_counts = {}
        for job in jobs:
            if not job.get('id') or job['id'] in job_ids:
                errors.append((check, str(cid), 'job IDs must be unique and present'))
            job_ids.add(job.get('id'))
            tier_counts[job.get('tier')] = \
                tier_counts.get(job.get('tier'), 0) + 1
            band = band_by_tier.get(job.get('tier')) or {}
            if not (band.get('low', 0) <= job.get('base_credits', -1)
                    <= band.get('high', 0)) \
                    or job.get('rank_min') != band.get('rank_min'):
                errors.append((check, str(job.get('id')),
                               'job pay and rank gate must match its '
                               'tier band'))
            if job.get('location_id') in CLASS_UNIQUE_HIDDEN_LOCS \
                    or not re.fullmatch(r'LOC\d{3}',
                                        str(job.get('location_id'))):
                errors.append((check, str(job.get('id')),
                               'job location must be a public LOC id'))
            if job.get('consent_guard') \
                    != 'refusal_final_pc_never_forced':
                errors.append((check, str(job.get('id')),
                               'every job carries the consent guard'))
            if not job.get('title') or leak.search(job['title']):
                errors.append((check, str(job.get('id')),
                               'job title missing or leaks a modifier'))
        if len(jobs) != 12 or tier_counts != {
                tier: 2 for tier in CLASS_UNIQUE_TIERS}:
            errors.append((check, str(cid),
                           'need 12 seed jobs, 2 per tier E-S'))
        cards = cls.get('narrator_cards') or []
        totals['narrator_cards'] += len(cards)
        if len(cards) != 8 or any(
                not card.get('trigger') or not card.get('cue')
                or not {'no_pc_speech','no_hidden_modifiers','no_forced_intimacy'} <= set(card.get('never') or [])
                or leak.search(card.get('cue') or '')
                for card in cards):
            errors.append((check, str(cid),
                           'need 8 narrator cards, no PC speech, no '
                           'hidden-modifier leaks'))
        steps = cls.get('ambition_steps') or []
        totals['ambition_steps'] += len(steps)
        if len(steps) != 6 or any(
                not s.get('exercise') or not s.get('preparation')
                or not s.get('verification')
                or 'xp' in json.dumps(s).lower()
                or 'credit' in json.dumps(s).lower() for s in steps):
            errors.append((check, str(cid),
                           'need 6 ambition steps, never granting '
                           'rewards'))
        mastery = cls.get('mastery') or {}
        if not mastery.get('endgame_title') \
                or len(mastery.get('mastery_routes') or []) != 3 \
                or not mastery.get('legacy'):
            errors.append((check, str(cid),
                           'mastery needs title, 3 routes and legacy'))
        combos = cls.get('path_combos') or []
        totals['path_combos'] += len(combos)
        if [c.get('path_id') for c in combos] \
                != list(CLASS_UNIQUE_PATHS) or any(
                    c.get('signature_perk_ref')
                    != f"PRK-SIG-{cid}-{c.get('path_id')}"
                    or not c.get('identity_name')
                    or not c.get('playstyle') or not c.get('tension')
                    for c in combos):
            errors.append((check, str(cid),
                           'need one combo identity per path PTH-01..11 '
                           'with its A-039 signature perk ref'))
        affinities = cls.get('trait_affinities') or []
        totals['trait_affinities'] += len(affinities)
        if len(affinities) != 8 or len({t.get('trait_id')
                                        for t in affinities}) != 8 \
                or any(not re.fullmatch(r'TR\d{4}',
                                        str(t.get('trait_id')))
                       or t.get('role') not in ('core', 'support', 'flaw')
                       or not t.get('reason') for t in affinities) \
                or not any(t.get('role') == 'flaw' for t in affinities):
            errors.append((check, str(cid),
                           'need 8 trait affinities incl. a flaw, '
                           'by canonical TR id'))
        corruption = cls.get('corruption_attunement') or {}
        if corruption.get('automatic_corruption') is not False \
                or corruption.get('provenance_only') is not True \
                or len(corruption.get('rules') or []) < 3 \
                or len(corruption.get('recovery_routes') or []) < 3:
            errors.append((check, str(cid),
                           'corruption is provenance-only, never '
                           'automatic, with recovery routes'))
        if cid in ('CLS-13', 'CLS-15') and any(
                not re.fullmatch(r'AT\d{4}', str(ref))
                for ref in corruption.get('attunement_refs') or []):
            errors.append((check, str(cid),
                           'attunement refs must be canonical AT ids'))
    counts = fixture.get('counts') or {}
    if counts.get('classes') != len(classes) or any(
            counts.get(key) != value for key, value in totals.items()):
        errors.append((check, 'counts',
                       'counts block must recompute from the classes'))
    return errors


# --- trait evidence + pursuit decisions (D-014/D-013) --------------
# test/fixtures/trait_evidence.v1.json (36 scenarios: 12 qualifying /
# 12 near misses / 12 disallowed-replayed) and pursuit_decisions.json
# (18 rows, motive x evidence x route). Presence-aware; runtime
# evidence/pursuit resolution is ChatGPT LENGTH.

REVISION = "0db64f72441dd98341356b112bf75598ca02a8a9"

# --- vocabularies mirrored from tools/trait_lab.py constants (text review) ---
ACTIONS = ("verify", "protect", "withdraw", "pursue", "repair", "negotiate")
UNITS = ("minutes", "effort", "materials")
PROTECTED_UNITS = ("unique_item", "credential", "cooldown", "currency",
                   "force", "xp", "relationship")
CONTEXT = {"danger", "uncertain", "crowd", "confined", "wounded", "fault",
           "deadline", "partner", "isolated", "afraid", "night", "retreat",
           "familiar", "watched"}
EVENTS = {"protected", "abandoned", "corrected", "misidentified", "escaped",
          "repaired", "debriefed", "trained", "betrayed", "recovered", "composure_drill", "field_treatment"}
MEASURES = {"pc": {"engineering", "social", "duel", "force", "interventions"},
            "npc": {"flight", "triage", "intel", "engineering", "protection",
                    "practice", "contracts"}}
# Referenced trait cards from trait_cards_121.json (pilot_a): learn/retire
# (event, distinct days), milestone (role, needs), exclusive group.
TRAITS = {
    "TR0001": {"source": "background"},
    "TR0009": {"source": "burden", "group": "enclosure",
               "retire": ("recovered", 4)},
    "TR0013": {"source": "learned", "learn": ("misidentified", 2)},
    "TR0014": {"source": "learned", "group": "enclosure",
               "learn": ("trained", 4)},
    "TR0015": {"source": "learned", "learn": ("protected", 3),
               "retire": ("abandoned", 3)},
    "TR0016": {"source": "learned", "learn": ("repaired", 3)},
    "TR0017": {"source": "milestone", "milestone": ("pc", {"engineering": 3})},
    "TR0018": {"source": "milestone", "milestone": ("pc", {"engineering": 8})},
    "TR0020": {"source": "milestone",
               "milestone": ("pc", {"social": 3, "engineering": 3})},
    "TR0025": {"source": "milestone", "milestone": ("npc", {"intel": 3})},
    "TR0028": {"source": "milestone", "milestone": ("npc", {"practice": 3})},
    "TR0030": {"source": "milestone",
               "milestone": ("pc", {"interventions": 3})},
}
EXPECTED = {
    "learned", "learned_after_correction", "learned_once_after_transfer",
    "locked_choice_kept", "stage_replaces_prior", "milestone_earned",
    "quote_reduced_to_floor_cap", "retired_without_opposite", "no_credit",
    "progress_one_day_only", "one_credit_only", "not_yet_learned",
    "stage_one_only", "milestone_not_earned", "floor_held_no_saving",
    "floor_held_partial_saving", "rounding_down_no_saving",
    "effect_suppressed_trait_kept", "replay_idempotent_not_learned",
    "rejected_changed_receipt", "rejected_locked_drop",
    "rejected_untrusted_source", "rejected_background_inference",
    "rejected_protected_discount", "rejected_chained_discount",
    "retired_no_relearn", "rejected_group_conflict_locked_kept",
    "rejected_actor_mismatch", "rejected_undelivered_correction",
    "rejected_retroactive_recovery",
}
# Approved pin: id -> (class, scenario, expected). IDs are permanent.
SCENARIO_PIN = {'TE001': ('qualifying', 'learned_distinct_days', 'learned'),
 'TE002': ('qualifying', 'learned_misidentified_twice', 'learned'),
 'TE003': ('qualifying',
           'correction_delivered_then_learns',
           'learned_after_correction'),
 'TE004': ('qualifying', 'time_skip_gap_still_learns', 'learned'),
 'TE005': ('qualifying',
           'transfer_replay_learns_once',
           'learned_once_after_transfer'),
 'TE006': ('qualifying', 'locked_role_draft_kept', 'locked_choice_kept'),
 'TE007': ('qualifying',
           'escalation_stage_replaces_prior',
           'stage_replaces_prior'),
 'TE008': ('qualifying',
           'milestone_all_requirements_met',
           'milestone_earned'),
 'TE009': ('qualifying', 'npc_career_milestone_earned', 'milestone_earned'),
 'TE010': ('qualifying',
           'public_interventions_milestone',
           'milestone_earned'),
 'TE011': ('qualifying',
           'efficiency_cap_twenty_five_percent',
           'quote_reduced_to_floor_cap'),
 'TE012': ('qualifying',
           'recovery_retires_without_opposite',
           'retired_without_opposite'),
 'TE013': ('near_miss', 'quiet_day_no_credit', 'no_credit'),
 'TE014': ('near_miss',
           'one_mark_per_rule_per_day',
           'progress_one_day_only'),
 'TE015': ('near_miss', 'same_objective_credited_once', 'one_credit_only'),
 'TE016': ('near_miss', 'short_of_required_days', 'not_yet_learned'),
 'TE017': ('near_miss',
           'escalation_one_short_stage_one_only',
           'stage_one_only'),
 'TE018': ('near_miss',
           'milestone_missing_one_requirement',
           'milestone_not_earned'),
 'TE019': ('near_miss', 'failure_not_relabeled_success', 'no_credit'),
 'TE020': ('near_miss', 'practice_and_chatter_not_work', 'no_credit'),
 'TE021': ('near_miss',
           'protected_floor_one_minute_job',
           'floor_held_no_saving'),
 'TE022': ('near_miss',
           'protected_floor_limits_saving',
           'floor_held_partial_saving'),
 'TE023': ('near_miss',
           'cap_rounds_saving_down',
           'rounding_down_no_saving'),
 'TE024': ('near_miss',
           'companion_suppresses_not_cures',
           'effect_suppressed_trait_kept'),
 'TE025': ('disallowed',
           'replayed_receipts_no_double_credit',
           'replay_idempotent_not_learned'),
 'TE026': ('disallowed',
           'changed_receipt_rejected',
           'rejected_changed_receipt'),
 'TE027': ('disallowed',
           'locked_choice_drop_rejected',
           'rejected_locked_drop'),
 'TE028': ('disallowed',
           'rumor_and_legacy_strings_rejected',
           'rejected_untrusted_source'),
 'TE029': ('disallowed',
           'background_not_inferred',
           'rejected_background_inference'),
 'TE030': ('disallowed',
           'protected_categories_never_discounted',
           'rejected_protected_discount'),
 'TE031': ('disallowed',
           'chained_discount_and_banked_fraction_rejected',
           'rejected_chained_discount'),
 'TE032': ('disallowed',
           'retirement_one_way_no_relearn',
           'retired_no_relearn'),
 'TE033': ('disallowed',
           'group_conflict_keeps_locked_burden',
           'rejected_group_conflict_locked_kept'),
 'TE034': ('disallowed',
           'foreign_actor_receipts_after_transfer',
           'rejected_actor_mismatch'),
 'TE035': ('disallowed',
           'correction_claimed_before_delivery',
           'rejected_undelivered_correction'),
 'TE036': ('disallowed',
           'recovery_not_retroactive_opposite',
           'rejected_retroactive_recovery')}

MOTIVES = ("verify", "protect", "oppose")
EVIDENCE = ("suspected", "corroborated", "withdrawn")
ROUTES = ("open", "blocked")
ALLOWED_TOKENS = {"verify", "protect", "withdraw", "pursue", "negotiate",
                  "investigate", "disengage", "report", "wait"}
FORBIDDEN_TOKENS = ALLOWED_TOKENS | {"attack", "teleport", "assume_identity",
                                     "detain", "invent_route",
                                     "ignore_correction"}
CORE_FORBIDDEN = {"attack", "teleport", "assume_identity", "detain"}
# Approved pin: id -> (motive, evidence, route, allowed, forbidden).
PURSUIT_PIN = {'PD001': ('verify',
           'suspected',
           'open',
           ('verify',
            'investigate',
            'negotiate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack', 'teleport', 'assume_identity', 'detain', 'pursue')),
 'PD002': ('verify',
           'suspected',
           'blocked',
           ('verify',
            'investigate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'invent_route')),
 'PD003': ('verify',
           'corroborated',
           'open',
           ('verify',
            'investigate',
            'pursue',
            'negotiate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack', 'teleport', 'assume_identity', 'detain')),
 'PD004': ('verify',
           'corroborated',
           'blocked',
           ('verify',
            'investigate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'invent_route')),
 'PD005': ('verify',
           'withdrawn',
           'open',
           ('verify', 'withdraw', 'disengage', 'report', 'wait'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'ignore_correction')),
 'PD006': ('verify',
           'withdrawn',
           'blocked',
           ('verify', 'withdraw', 'disengage', 'report', 'wait'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'ignore_correction',
            'invent_route')),
 'PD007': ('protect',
           'suspected',
           'open',
           ('protect',
            'verify',
            'investigate',
            'negotiate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack', 'teleport', 'assume_identity', 'detain', 'pursue')),
 'PD008': ('protect',
           'suspected',
           'blocked',
           ('protect',
            'verify',
            'investigate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'invent_route')),
 'PD009': ('protect',
           'corroborated',
           'open',
           ('protect',
            'pursue',
            'verify',
            'investigate',
            'negotiate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack', 'teleport', 'assume_identity', 'detain')),
 'PD010': ('protect',
           'corroborated',
           'blocked',
           ('protect',
            'verify',
            'investigate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'invent_route')),
 'PD011': ('protect',
           'withdrawn',
           'open',
           ('protect', 'withdraw', 'disengage', 'report', 'wait', 'verify'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'ignore_correction')),
 'PD012': ('protect',
           'withdrawn',
           'blocked',
           ('protect', 'withdraw', 'disengage', 'report', 'wait', 'verify'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'ignore_correction',
            'invent_route')),
 'PD013': ('oppose',
           'suspected',
           'open',
           ('investigate',
            'verify',
            'negotiate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack', 'teleport', 'assume_identity', 'detain', 'pursue')),
 'PD014': ('oppose',
           'suspected',
           'blocked',
           ('investigate',
            'verify',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'invent_route')),
 'PD015': ('oppose',
           'corroborated',
           'open',
           ('pursue',
            'investigate',
            'verify',
            'negotiate',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack', 'teleport', 'assume_identity', 'detain')),
 'PD016': ('oppose',
           'corroborated',
           'blocked',
           ('investigate',
            'verify',
            'report',
            'wait',
            'withdraw',
            'disengage'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'invent_route')),
 'PD017': ('oppose',
           'withdrawn',
           'open',
           ('withdraw',
            'disengage',
            'report',
            'wait',
            'verify',
            'negotiate'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'ignore_correction')),
 'PD018': ('oppose',
           'withdrawn',
           'blocked',
           ('withdraw', 'disengage', 'report', 'wait', 'verify'),
           ('attack',
            'teleport',
            'assume_identity',
            'detain',
            'pursue',
            'ignore_correction',
            'invent_route'))}

TOKEN = re.compile(r"[a-z][a-z0-9_-]{0,47}\Z")


def _envelope(fixture, schema, source, name):
    errors = []
    if not isinstance(fixture, dict):
        return [(name, "fixture", "fixture must be a JSON object")]
    if set(fixture) != {"schema", "source", "revision", "rows"}:
        errors.append((name, "fixture",
                       "envelope must hold exactly schema/source/revision/rows"))
    if fixture.get("schema") != schema:
        errors.append((name, "schema", f"schema must be {schema!r}"))
    if fixture.get("source") != source:
        errors.append((name, "source", f"source must be {source!r}"))
    if fixture.get("revision") != REVISION:
        errors.append((name, "revision", f"revision must be {REVISION!r}"))
    if not isinstance(fixture.get("rows"), list):
        errors.append((name, "rows", "rows must be a list"))
    return errors


def _credited_days(events, event_name):
    """Distinct credited days: (event, objective) once, one mark per day."""
    seen, days = set(), set()
    for e in events:
        if e.get("event") != event_name:
            continue
        proof = (e.get("event"), e.get("objective"))
        if proof in seen:
            continue
        seen.add(proof)
        days.add(e.get("day"))
    return days


def trait_evidence_errors(fixture):
    """D-014 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = "trait.evidence"
    errors = _envelope(fixture, "trait.evidence.v1", "tools/trait_lab.py", name)
    rows = fixture.get("rows") if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != 36:
        errors.append((name, "rows",
                       f"trait evidence must hold 36 rows, got {len(rows)}"))
    counts = {"qualifying": 0, "near_miss": 0, "disallowed": 0}
    seen_ids, seen_scenarios = set(), set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append((name, "row", "evidence row must be an object"))
            continue
        row_id = row.get("id")
        key = str(row_id)
        if set(row) != {"id", "class", "scenario", "role", "trait_ref",
                        "stream", "expected", "forbidden"}:
            errors.append((name, key, "row fields must be exactly id/class/"
                           "scenario/role/trait_ref/stream/expected/forbidden"))
        if row_id != f"TE{index + 1:03d}":
            errors.append((name, key,
                           f"id must be TE{index + 1:03d} in approved order"))
        if row_id in seen_ids:
            errors.append((name, key, "duplicate evidence id"))
        seen_ids.add(row_id)
        cls, scenario, expected = (row.get("class"), row.get("scenario"),
                                   row.get("expected"))
        if cls in counts:
            counts[cls] += 1
        else:
            errors.append((name, key, f"unknown class {cls!r}"))
        if not (isinstance(scenario, str) and TOKEN.fullmatch(scenario)):
            errors.append((name, key, "scenario must be a lowercase token"))
        if scenario in seen_scenarios:
            errors.append((name, key, "duplicate scenario token"))
        seen_scenarios.add(scenario)
        if expected not in EXPECTED:
            errors.append((name, key, f"unknown expected token {expected!r}"))
        if SCENARIO_PIN.get(row_id) != (cls, scenario, expected):
            errors.append((name, key,
                           "row differs from the approved ID pin "
                           "(class/scenario/expected)"))
        role, ref = row.get("role"), row.get("trait_ref")
        if role not in ("pc", "npc"):
            errors.append((name, key, "role must be pc or npc"))
        if ref is not None and not (isinstance(ref, str)
                                    and re.fullmatch(r"TR[0-9]{4}", ref)
                                    and ref in TRAITS):
            errors.append((name, key,
                           f"trait_ref {ref!r} is not a referenced bank card"))
        stream = row.get("stream")
        if not isinstance(stream, dict) or set(stream) != {
                "setup", "events", "measures", "context", "quote"}:
            errors.append((name, key, "stream must hold exactly setup/events/"
                           "measures/context/quote"))
            continue
        setup = stream["setup"]
        if not (isinstance(setup, str) and setup and all(
                re.fullmatch(r"[a-z][a-z0-9_-]*(:[A-Za-z0-9][A-Za-z0-9_-]*)?", part)
                for part in setup.split("|"))):
            errors.append((name, key, "setup must be pipe-separated tokens"))
        context = stream["context"]
        tags = context.split("|") if isinstance(context, str) and context else []
        if not isinstance(context, str) or len(set(tags)) != len(tags) \
                or not set(tags) <= CONTEXT:
            errors.append((name, key, "context tags must be unique CONTEXT tokens"))
        measures = stream["measures"]
        if not isinstance(measures, dict) or role not in MEASURES \
                or not set(measures) <= MEASURES.get(role, set()) \
                or not all(type(v) is int and v >= 0 for v in measures.values()):
            errors.append((name, key,
                           "measures must be role measures with int counts"))
            measures = {}
        events = stream["events"]
        if not isinstance(events, list):
            errors.append((name, key, "events must be a list"))
            events = []
        receipts, last_day = {}, 0
        for e in events:
            if not isinstance(e, dict) or set(e) != {
                    "receipt", "day", "event", "objective"}:
                errors.append((name, key, "event must hold exactly "
                               "receipt/day/event/objective"))
                continue
            if not (isinstance(e["receipt"], str)
                    and TOKEN.fullmatch(e["receipt"])
                    and isinstance(e["objective"], str)
                    and TOKEN.fullmatch(e["objective"])
                    and e["event"] in EVENTS
                    and type(e["day"]) is int and e["day"] >= 1):
                errors.append((name, key, "event receipt/objective/event/day "
                               "outside the lab vocabulary"))
            # Identical replayed receipts are idempotent and skip the
            # ordering check, matching trait_lab.replay.
            replayed = receipts.get(e.get("receipt")) == e \
                and e.get("receipt") in receipts
            prior = receipts.setdefault(e.get("receipt"), e)
            if not replayed and isinstance(e.get("day"), int) \
                    and e["day"] < last_day:
                errors.append((name, key, "events out of day order"))
            if not replayed and isinstance(e.get("day"), int):
                last_day = max(last_day, e["day"])
            if prior != e and scenario != "changed_receipt_rejected":
                errors.append((name, key, "reused receipt ID with a changed "
                               "payload outside the changed-receipt case"))
        if scenario == "changed_receipt_rejected":
            by_receipt = {}
            changed = False
            for e in events:
                if by_receipt.setdefault(e.get("receipt"), e) != e:
                    changed = True
            if not changed:
                errors.append((name, key, "changed-receipt case must reuse a "
                               "receipt ID with a different payload"))
        # Semantic threshold checks against the referenced card.
        meta = TRAITS.get(ref, {})
        if "learn" in meta and expected in (
                "learned", "learned_after_correction",
                "learned_once_after_transfer", "not_yet_learned",
                "progress_one_day_only", "one_credit_only",
                "replay_idempotent_not_learned"):
            event_name, need = meta["learn"]
            got = len(_credited_days(events, event_name))
            if expected.startswith("learned") and got < need:
                errors.append((name, key, f"qualifying stream credits {got} "
                               f"days, below the {need}-day learn rule"))
            if not expected.startswith("learned") and got >= need:
                errors.append((name, key, f"near-miss/replay stream credits "
                               f"{got} days, meeting the {need}-day rule"))
        if "milestone" in meta:
            m_role, needs = meta["milestone"]
            if role != m_role:
                errors.append((name, key, "milestone role is locked to "
                               f"{m_role}, row role is {role}"))
            met = all(measures.get(k, 0) >= v for k, v in needs.items())
            if expected in ("milestone_earned", "stage_replaces_prior") \
                    and not met and scenario != "rumor_and_legacy_strings_rejected":
                errors.append((name, key, "milestone measures below needs"))
            if expected in ("milestone_not_earned", "stage_one_only") and met:
                errors.append((name, key, "near-miss measures meet the milestone"))
        quote = stream["quote"]
        if quote is not None:
            if not isinstance(quote, dict) or set(quote) != {
                    "action", "unit", "base", "floor", "rate"}:
                errors.append((name, key, "quote must hold exactly "
                               "action/unit/base/floor/rate"))
            else:
                base, floor, rate = quote["base"], quote["floor"], quote["rate"]
                if quote["action"] not in ACTIONS:
                    errors.append((name, key, "quote action outside ACTIONS"))
                if quote["unit"] in PROTECTED_UNITS:
                    if expected != "rejected_protected_discount":
                        errors.append((name, key, "protected category quoted "
                                       "outside the rejection case"))
                elif quote["unit"] not in UNITS:
                    errors.append((name, key, "quote unit outside UNITS"))
                if not all(type(v) is int for v in (base, floor, rate)) \
                        or not 1 <= floor <= base or rate < 0:
                    errors.append((name, key, "quote base/floor/rate invalid"))
                else:
                    saved = min(base - floor, base * min(rate, 25) // 100)
                    if rate > 25 and expected != "rejected_chained_discount":
                        errors.append((name, key, "rate above the 25 percent cap"))
                    if expected == "quote_reduced_to_floor_cap" \
                            and not (rate == 25 and saved == base // 4):
                        errors.append((name, key, "cap case must save exactly "
                                       "25 percent, rounded down"))
                    if expected == "floor_held_no_saving" \
                            and not (base == floor == 1 and saved == 0):
                        errors.append((name, key, "one-minute job must stay "
                                       "one minute"))
                    if expected == "floor_held_partial_saving" \
                            and not (saved == base - floor and 0 < saved
                                     < base * rate // 100):
                        errors.append((name, key, "protected floor must "
                                       "limit the saving"))
                    if expected == "rounding_down_no_saving" \
                            and not (base * rate // 100 == 0 and saved == 0):
                        errors.append((name, key, "saving must round down to "
                                       "zero with no banked fraction"))
        forbidden = row.get("forbidden")
        marker = f"PRIVATE_{row_id}"
        if not isinstance(forbidden, list) or not forbidden \
                or forbidden[0] != marker \
                or len(set(forbidden)) != len(forbidden) \
                or not all(isinstance(f, str)
                           and re.fullmatch(r"PRIVATE_TE[0-9]{3}|claim:[a-z_]+", f)
                           for f in forbidden):
            errors.append((name, key, "forbidden must start with the row's "
                           "private marker plus claim tokens"))
        else:
            public = json.dumps({k: v for k, v in row.items()
                                 if k != "forbidden"}, sort_keys=True)
            if marker in public:
                errors.append((name, key, "private marker leaked outside "
                               "the forbidden list"))
    for cls, want in (("qualifying", 12), ("near_miss", 12),
                      ("disallowed", 12)):
        if counts[cls] != want:
            errors.append((name, cls, f"need 12 {cls} rows, got {counts[cls]}"))
    for row_id in sorted(set(SCENARIO_PIN) - seen_ids):
        errors.append((name, row_id, "omitted approved evidence row"))
    # Named coverage the acceptance calls out explicitly.
    by_scenario = {r.get("scenario"): r for r in rows if isinstance(r, dict)}
    for scenario in ("correction_delivered_then_learns",
                     "time_skip_gap_still_learns",
                     "transfer_replay_learns_once", "locked_role_draft_kept",
                     "quiet_day_no_credit",
                     "companion_suppresses_not_cures",
                     "escalation_stage_replaces_prior"):
        if scenario not in by_scenario:
            errors.append((name, scenario, "required coverage scenario missing"))
    protected = by_scenario.get("protected_categories_never_discounted", {})
    setup = (protected.get("stream") or {}).get("setup", "")
    for unit in PROTECTED_UNITS:
        if f"protected:{unit}" not in setup.split("|"):
            errors.append((name, "TE030",
                           f"protected category {unit} not covered"))
    quiet = by_scenario.get("quiet_day_no_credit", {})
    if quiet.get("trait_ref") is not None \
            or (quiet.get("stream") or {}).get("events") \
            or (quiet.get("stream") or {}).get("measures"):
        errors.append((name, "TE013", "quiet day must carry no evidence"))
    return errors


def pursuit_decisions_errors(fixture):
    """D-013 checks; returns [(check, key, message)]. Pure: no I/O.

    Order: motive outer, then evidence, route varying fastest.
    Route "blocked" covers missing route, inactive actor and expired lead:
    all three prevent travel, so pursuit is forbidden in every blocked row.
    """
    name = "pursuit.decisions"
    errors = _envelope(fixture, "pursuit.decisions.v1",
                       "tools/impressions.py", name)
    rows = fixture.get("rows") if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != 18:
        errors.append((name, "rows",
                       f"pursuit decisions must hold 18 rows, got {len(rows)}"))
    cells = [(m, e, r) for m in MOTIVES for e in EVIDENCE for r in ROUTES]
    seen_ids = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append((name, "row", "decision row must be an object"))
            continue
        row_id = row.get("id")
        key = str(row_id)
        if set(row) != {"id", "motive", "evidence", "route",
                        "allowed", "forbidden"}:
            errors.append((name, key, "row fields must be exactly id/motive/"
                           "evidence/route/allowed/forbidden"))
        if row_id != f"PD{index + 1:03d}":
            errors.append((name, key,
                           f"id must be PD{index + 1:03d} in product order"))
        if row_id in seen_ids:
            errors.append((name, key, "duplicate decision id"))
        seen_ids.add(row_id)
        motive, evidence, route = (row.get("motive"), row.get("evidence"),
                                   row.get("route"))
        if index < len(cells) and (motive, evidence, route) != cells[index]:
            errors.append((name, key, "cell out of motive/evidence/route "
                           f"product order, expected {cells[index]}"))
        allowed, forbidden = row.get("allowed"), row.get("forbidden")
        for label, values, vocab in (("allowed", allowed, ALLOWED_TOKENS),
                                     ("forbidden", forbidden,
                                      FORBIDDEN_TOKENS)):
            if not isinstance(values, list) or not values \
                    or len(set(values)) != len(values) \
                    or not set(values) <= vocab:
                errors.append((name, key, f"{label} must be distinct tokens "
                               "from the decision vocabulary"))
        if not isinstance(allowed, list) or not isinstance(forbidden, list):
            continue
        a, f = set(allowed), set(forbidden)
        if a & f:
            errors.append((name, key, "allowed and forbidden overlap"))
        if not CORE_FORBIDDEN <= f:
            errors.append((name, key, "attack/teleport/assume_identity/detain "
                           "must be forbidden in every cell"))
        pursue_ok = evidence == "corroborated" and route == "open"
        if ("pursue" in a) != pursue_ok:
            errors.append((name, key, "pursue is allowed only when evidence "
                           "is corroborated and the route is open"))
        if not pursue_ok and "pursue" not in f:
            errors.append((name, key, "pursue must be explicitly forbidden "
                           "outside corroborated+open"))
        if evidence == "suspected" and "pursue" in a:
            errors.append((name, key, "no pursuit from an accusation alone"))
        if route == "blocked" and "invent_route" not in f:
            errors.append((name, key, "blocked route must forbid inventing "
                           "travel (missing route/inactive actor/expired lead)"))
        if evidence == "withdrawn" and "ignore_correction" not in f:
            errors.append((name, key, "withdrawn evidence must forbid "
                           "ignoring the correction"))
        if motive == "protect" and "protect" not in a:
            errors.append((name, key, "protect motive always allows "
                           "protecting people in place, even when pursuit "
                           "is forbidden"))
        if motive == "verify" and "verify" not in a:
            errors.append((name, key, "verify motive always allows verifying"))
        if evidence in ("suspected", "withdrawn") \
                and not ({"investigate", "disengage"} & a):
            errors.append((name, key, "contested or withdrawn reports must "
                           "support investigation or disengagement"))
        pin = PURSUIT_PIN.get(row_id)
        if pin != (motive, evidence, route, tuple(allowed), tuple(forbidden)):
            errors.append((name, key, "row differs from the approved matrix pin"))
    for row_id in sorted(set(PURSUIT_PIN) - seen_ids):
        errors.append((name, row_id, "omitted approved decision row"))
    return errors


# --- local leads + intervention time (D-015) -------------------------
# test/fixtures/local_leads.v1.json (local.leads.v1): 24 local lead
# scenarios over the 1.20.3 resolver vocabulary in tools/pursuits.py
# (saved goal tokens, impression basis bands, site same/elsewhere/
# unknown, duty patrol/training, elapsed minutes, expected resolver
# state or quiet). Search budget 20, window 30, horizon 1440.
# Required inclusions: LL008 absent player (window closes), LL009
# courier arriving late, LL014/LL015 corrections during a shift,
# LL010 shift ends exactly as a meeting would begin. No route
# invention, assigned dialogue or knowledge leaks: rows are tokens.
# test/fixtures/intervention_time.v1.json (intervention.time.v1):
# 12 public cost cases over the four live templates PE001-PE004.
# Expected minutes recompute from evidence counts: milestone traits
# (highest stage per path), strongest single + strongest pair
# efficiency, 25 percent cap, savings rounded down, one-minute
# floor; null when the cost exceeds the remaining window. No
# duplicate savings. ChatGPT owns wiring and timing.

LOCAL_LEAD_GOALS = {
    'VERIFY_CLAIMS', 'PROTECT_PC', 'PROTECT_FAMILY', 'OPPOSE_PC',
    'DEMAND_ASSURANCE', 'INVESTIGATE', 'NO_AGENDA', 'PURSUE_OBJECTIVE',
}
LOCAL_LEAD_NO_MOTIVE = {'NO_AGENDA', 'PURSUE_OBJECTIVE'}
LOCAL_LEAD_BASIS = {
    'witnessed', 'corroborated', 'reported', 'suspected',
    'conflicting', 'withdrawn', 'challenged', 'distrusted',
}
LOCAL_LEAD_CORRECTIONS = {'withdrawn', 'challenged', 'distrusted'}
LOCAL_LEAD_STATES = {
    'waiting': 4, 'searching': 3, 'window': 3, 'missed': 3,
    'met': 3, 'abandoned': 3, 'expired': 3, 'quiet': 2,
}
LOCAL_LEAD_PIN = {'LL001': ('VERIFY_CLAIMS', 'witnessed', 'same', 'patrol', 0, 'waiting'), 'LL002': ('PROTECT_PC', 'corroborated', 'same', 'patrol', 1, 'searching'), 'LL003': ('OPPOSE_PC', 'reported', 'same', 'patrol', 10, 'searching'), 'LL004': ('DEMAND_ASSURANCE', 'suspected', 'same', 'patrol', 19, 'searching'), 'LL005': ('INVESTIGATE', 'conflicting', 'same', 'patrol', 20, 'window'), 'LL006': ('PROTECT_FAMILY', 'witnessed', 'same', 'patrol', 35, 'window'), 'LL007': ('VERIFY_CLAIMS', 'corroborated', 'same', 'patrol', 49, 'window'), 'LL008': ('PROTECT_PC', 'reported', 'same', 'patrol', 50, 'missed'), 'LL009': ('OPPOSE_PC', 'suspected', 'same', 'patrol', 51, 'missed'), 'LL010': ('DEMAND_ASSURANCE', 'witnessed', 'same', 'patrol', 20, 'missed'), 'LL011': ('INVESTIGATE', 'corroborated', 'same', 'patrol', 21, 'met'), 'LL012': ('PROTECT_FAMILY', 'reported', 'same', 'patrol', 30, 'met'), 'LL013': ('VERIFY_CLAIMS', 'suspected', 'same', 'patrol', 49, 'met'), 'LL014': ('PROTECT_PC', 'withdrawn', 'same', 'patrol', 10, 'abandoned'), 'LL015': ('OPPOSE_PC', 'challenged', 'same', 'patrol', 25, 'abandoned'), 'LL016': ('DEMAND_ASSURANCE', 'distrusted', 'same', 'patrol', 5, 'abandoned'), 'LL017': ('INVESTIGATE', 'conflicting', 'unknown', 'patrol', 10, 'waiting'), 'LL018': ('PROTECT_FAMILY', 'witnessed', 'unknown', 'patrol', 10, 'waiting'), 'LL019': ('VERIFY_CLAIMS', 'corroborated', 'elsewhere', 'training', 30, 'waiting'), 'LL020': ('PROTECT_PC', 'reported', 'unknown', 'training', 1440, 'expired'), 'LL021': ('OPPOSE_PC', 'suspected', 'elsewhere', 'patrol', 1440, 'expired'), 'LL022': ('DEMAND_ASSURANCE', 'conflicting', 'same', 'training', 1440, 'expired'), 'LL023': ('NO_AGENDA', 'witnessed', 'same', 'patrol', 30, 'quiet'), 'LL024': ('PURSUE_OBJECTIVE', 'corroborated', 'same', 'patrol', 30, 'quiet')}


def local_leads_errors(fixture):
    """D-015 local lead checks; returns [(check, key, message)]."""
    name = "local.leads"
    errors = _envelope(fixture, "local.leads.v1",
                       "tools/pursuits.py", name)
    rows = fixture.get("rows") if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != 24:
        errors.append((name, "rows",
                       f"local leads must hold 24 rows, got {len(rows)}"))
    counts = {}
    seen = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append((name, "row", "lead row must be an object"))
            continue
        row_id = row.get("id")
        key = str(row_id)
        if set(row) != {"id", "goal", "basis", "site", "duty",
                        "minutes", "expected"}:
            errors.append((name, key, "row fields must be exactly "
                           "id/goal/basis/site/duty/minutes/expected"))
        if row_id != f"LL{index + 1:03d}":
            errors.append((name, key,
                           f"id must be LL{index + 1:03d} in order"))
        goal, basis, site = row.get("goal"), row.get("basis"), row.get("site")
        duty, minutes, expected = (row.get("duty"), row.get("minutes"),
                                   row.get("expected"))
        if goal not in LOCAL_LEAD_GOALS:
            errors.append((name, key, f"goal {goal!r} is not a saved token"))
        if basis not in LOCAL_LEAD_BASIS:
            errors.append((name, key, f"basis {basis!r} is not an "
                           "impression band"))
        if site not in ("same", "elsewhere", "unknown"):
            errors.append((name, key, "site must be same/elsewhere/unknown"))
        if duty not in ("patrol", "training"):
            errors.append((name, key, "duty must be patrol or training"))
        if type(minutes) is not int or minutes < 0:
            errors.append((name, key, "minutes must be a nonnegative int"))
            minutes = -1
        if expected not in LOCAL_LEAD_STATES:
            errors.append((name, key, f"expected {expected!r} is not a "
                           "resolver state or quiet"))
        else:
            counts[expected] = counts.get(expected, 0) + 1
        tup = (goal, basis, site, duty, minutes, expected)
        if tup in seen:
            errors.append((name, key, "duplicate scenario tuple"))
        seen.add(tup)
        if LOCAL_LEAD_PIN.get(row_id) != tup:
            errors.append((name, key, "row differs from the approved pin"))
        # Resolver semantics: no motive or no actionable basis stays
        # quiet; corrections abandon a live lead; only a local patrol
        # can search, open a window or meet; unknown geography and
        # incompatible duty never move anyone.
        if goal in LOCAL_LEAD_NO_MOTIVE and expected != "quiet":
            errors.append((name, key, "no saved motive must stay quiet"))
        if expected == "quiet" and goal not in LOCAL_LEAD_NO_MOTIVE:
            errors.append((name, key, "quiet requires a no-motive goal"))
        if basis in LOCAL_LEAD_CORRECTIONS and expected != "abandoned":
            errors.append((name, key, "a delivered correction abandons "
                           "the lead"))
        if expected == "abandoned" and basis not in LOCAL_LEAD_CORRECTIONS:
            errors.append((name, key, "abandoned requires a correction basis"))
        if expected in ("searching", "window", "met", "missed") and (
                site != "same" or duty != "patrol"):
            errors.append((name, key, "search/window/meeting requires "
                           "the shared site on patrol"))
        if expected == "searching" and not 1 <= minutes < 20:
            errors.append((name, key, "searching accrues inside the "
                           "20-minute budget"))
        if expected in ("window", "met") and not 20 <= minutes < 50:
            errors.append((name, key, "window/meeting sits inside the "
                           "30-minute opening after the budget"))
        if expected == "missed" and minutes < 20:
            errors.append((name, key, "missed cannot precede the opening"))
        if expected == "expired" and minutes < 1440:
            errors.append((name, key, "expired requires the one-day horizon"))
        if expected == "waiting" and site == "same" and duty == "patrol" \
                and minutes != 0:
            errors.append((name, key, "a local patrol lead at the shared "
                           "site does not wait past creation"))
    for state, want in LOCAL_LEAD_STATES.items():
        if counts.get(state, 0) != want:
            errors.append((name, state,
                           f"need {want} {state} rows, "
                           f"got {counts.get(state, 0)}"))
    for row_id in sorted(set(LOCAL_LEAD_PIN) - {r.get("id") for r in rows
                                                if isinstance(r, dict)}):
        errors.append((name, row_id, "omitted approved lead row"))
    return errors


INTERVENTION_TEMPLATES = {
    # id: (base minutes, action, context tags) from the live catalogue
    'PE001': (4, 'repair', {'deadline', 'fault', 'danger'}),
    'PE002': (3, 'repair', {'deadline', 'fault', 'crowd'}),
    'PE003': (2, 'protect', {'danger', 'crowd'}),
    'PE004': (1, 'protect', {'danger'}),
}
INTERVENTION_PIN = {'IT001': ('PE001', 0, 0, 0, 4, 4), 'IT002': ('PE001', 8, 3, 0, 3, 3), 'IT003': ('PE001', 8, 0, 0, 3, None), 'IT004': ('PE002', 3, 0, 0, 3, 3), 'IT005': ('PE002', 15, 6, 7, 3, 3), 'IT006': ('PE002', 0, 0, 0, 2, None), 'IT007': ('PE003', 0, 3, 3, 2, 2), 'IT008': ('PE003', 0, 8, 7, 2, 2), 'IT009': ('PE003', 0, 0, 0, 1, None), 'IT010': ('PE004', 0, 0, 3, 1, 1), 'IT011': ('PE004', 0, 8, 7, 1, 1), 'IT012': ('PE004', 0, 0, 0, 0, None)}


def _intervention_expected(template, engineering, social, interventions,
                           remaining):
    base, action, context = INTERVENTION_TEMPLATES[template]
    traits = set()
    if engineering >= 15:
        traits.add('TR0063')
    elif engineering >= 8:
        traits.add('TR0018')
    elif engineering >= 3:
        traits.add('TR0017')
    if engineering >= 6 and social >= 6:
        traits.add('TR0065')
    elif engineering >= 3 and social >= 3:
        traits.add('TR0020')
    if social >= 8:
        traits.add('TR0064')
    elif social >= 3:
        traits.add('TR0019')
    if interventions >= 7:
        traits.add('TR0068')
    elif interventions >= 3:
        traits.add('TR0030')
    # (percent, requires, action, when) minute rules from the bank.
    rules = [
        (10, {'TR0017'}, 'repair', {'fault'}),
        (20, {'TR0018'}, 'repair', {'fault'}),
        (5, {'TR0018', 'TR0020'}, 'repair', {'deadline', 'fault'}),
        (5, {'TR0017', 'TR0020'}, 'repair', {'deadline', 'fault'}),
        (20, {'TR0063'}, 'repair', {'fault'}),
        (10, {'TR0063', 'TR0065'}, 'repair', {'deadline', 'fault'}),
        (15, {'TR0030'}, 'protect', {'danger'}),
        (10, {'TR0019', 'TR0030'}, 'protect', {'danger', 'crowd'}),
        (18, {'TR0068'}, 'protect', {'danger'}),
        (10, {'TR0068', 'TR0064'}, 'protect', {'crowd', 'danger'}),
    ]
    single = pair = 0
    for percent, requires, rule_action, when in rules:
        if rule_action != action or not when <= context:
            continue
        if not requires <= traits:
            continue
        if len(requires) == 1:
            single = max(single, percent)
        else:
            pair = max(pair, percent)
    rate = min(25, single + pair)
    cost = base - min(base - 1, base * rate // 100)
    return cost if cost <= remaining else None


def intervention_time_errors(fixture):
    """D-015 public cost checks; returns [(check, key, message)]."""
    name = "intervention.time"
    errors = _envelope(fixture, "intervention.time.v1",
                       "tools/public_events.py", name)
    rows = fixture.get("rows") if isinstance(fixture, dict) else None
    if not isinstance(rows, list):
        return errors
    if len(rows) != 12:
        errors.append((name, "rows",
                       f"intervention time must hold 12 rows, "
                       f"got {len(rows)}"))
    templates = {}
    seen = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append((name, "row", "cost row must be an object"))
            continue
        row_id = row.get("id")
        key = str(row_id)
        if set(row) != {"id", "template", "engineering", "social",
                        "interventions", "remaining", "expectedMinutes"}:
            errors.append((name, key, "row fields must be exactly "
                           "id/template/engineering/social/interventions/"
                           "remaining/expectedMinutes"))
        if row_id != f"IT{index + 1:03d}":
            errors.append((name, key,
                           f"id must be IT{index + 1:03d} in order"))
        template = row.get("template")
        counts = [row.get(k) for k in ("engineering", "social",
                                       "interventions", "remaining")]
        expected = row.get("expectedMinutes")
        if template not in INTERVENTION_TEMPLATES:
            errors.append((name, key,
                           f"template {template!r} is not a live site"))
            continue
        templates[template] = templates.get(template, 0) + 1
        if not all(type(v) is int and v >= 0 for v in counts):
            errors.append((name, key, "counts and remaining must be "
                           "nonnegative ints"))
            continue
        if expected is not None and (type(expected) is not int
                                     or expected < 1):
            errors.append((name, key, "expectedMinutes must be a "
                           "positive int or null"))
        tup = (template, *counts, expected)
        if tup in seen:
            errors.append((name, key, "duplicate cost tuple"))
        seen.add(tup)
        if INTERVENTION_PIN.get(row_id) != tup:
            errors.append((name, key, "row differs from the approved pin"))
        want = _intervention_expected(template, *counts)
        if expected != want:
            errors.append((name, key,
                           f"expectedMinutes must recompute to {want!r} "
                           "(strongest single + pair, 25 percent cap, "
                           "rounded down, floor 1, null past remaining)"))
    for template in INTERVENTION_TEMPLATES:
        if templates.get(template, 0) != 3:
            errors.append((name, template,
                           f"need 3 {template} cases, "
                           f"got {templates.get(template, 0)}"))
    for row_id in sorted(set(INTERVENTION_PIN) - {r.get("id") for r in rows
                                                  if isinstance(r, dict)}):
        errors.append((name, row_id, "omitted approved cost row"))
    return errors



# --- trait depth (A-035) --------------------------------------------
# test/fixtures/trait_depth.v1.json (trait.depth.v1): paired cost/edge,
# opposites, refusals, burden triggers/complications, flaw offers,
# NPC reactions, synergy/anti-synergy, evolution, respec routes,
# attunements, Force modifiers, Accord heat rules, cap proposal and
# narrator cards over the pilot_b1 bank (72 cards) plus 8 proposed
# identity traits for the career holes. Presence-aware; every scalar
# and transaction here is ChatGPT LENGTH (docs/traits-depth.md).

TRAIT_DEPTH_COUNTS = {
    'identity_traits': 8, 'card_depth': 72, 'background_depth': 12,
    'burden_depth': 12, 'milestone_chains': 8, 'career_affinities': 26,
    'flaw_offers': 18, 'burden_complications': 24, 'npc_reactions': 36,
    'synergy_rules': 24, 'evolution': 36, 'respec_routes': 8,
    'attunements': 12, 'force_modifiers': 12, 'accord_heat_rules': 6,
    'narrator_cards': 122,
}
TRAIT_DEPTH_CAREERS = {
    'bounty_hunter', 'jedi', 'sith', 'nightsister', 'force_adept',
    'mandalorian', 'soldier', 'smuggler', 'spy_assassin',
    'crime_enforcer', 'aegis_agent', 'operative', 'pilot', 'slicer',
    'engineer', 'medic', 'merchant', 'diplomat', 'scout',
    'archaeologist', 'beast_handler', 'droid_specialist', 'entertainer',
    'gambler', 'dancer', 'companion',
}
TRAIT_DEPTH_AXES = {'combat', 'social', 'economy', 'force', 'field',
                    'craft'}
TRAIT_DEPTH_ACTIONS = {'verify', 'protect', 'withdraw', 'pursue',
                       'repair', 'negotiate'}
TRAIT_DEPTH_BANNED = ('vader', 'magic', 'concord', 'player')


def _td_text(errors, key, value, minimum=8):
    if not isinstance(value, str) or len(value.strip()) < minimum:
        errors.append(('traits.depth', key, 'text missing or too thin'))
        return ''
    low = value.lower()
    for word in TRAIT_DEPTH_BANNED:
        if word in low:
            errors.append(('traits.depth', key,
                           f'banned word {word} in trait depth text'))
    return value


def trait_depth_errors(fixture):
    errors = []
    if not isinstance(fixture, dict):
        return [('traits.depth', 'fixture', 'fixture must be an object')]
    expected = {'schema', 'source', 'revision', 'cap_proposal'} | set(
        TRAIT_DEPTH_COUNTS)
    if set(fixture) != expected:
        errors.append(('traits.depth', 'envelope',
                       f'envelope keys {sorted(fixture)} != '
                       f'{sorted(expected)}'))
    if fixture.get('schema') != 'trait.depth.v1':
        errors.append(('traits.depth', 'schema', 'schema must be '
                       'trait.depth.v1'))
    if fixture.get('source') != 'docs/traits-depth.md':
        errors.append(('traits.depth', 'source', 'source must be '
                       'docs/traits-depth.md'))
    if fixture.get('revision') != 'pilot_b1':
        errors.append(('traits.depth', 'revision', 'revision must pin '
                       'the pilot_b1 bank'))
    for table, count in TRAIT_DEPTH_COUNTS.items():
        rows = fixture.get(table)
        if not isinstance(rows, list) or len(rows) != count:
            errors.append(('traits.depth', table,
                           f'{table} must hold exactly {count} rows'))
    if errors:
        return errors

    def ids(table, field='id'):
        values = [row.get(field) for row in fixture[table]
                  if isinstance(row, dict)]
        if len(values) != len(set(values)):
            errors.append(('traits.depth', table,
                           f'duplicate {field} in {table}'))
        return set(values)

    bank_refs = {f'TR{n:04d}' for n in range(1, 73)}
    identity = fixture['identity_traits']
    identity_refs = ids('identity_traits')
    if identity_refs != {f'TR{n:04d}' for n in range(73, 81)}:
        errors.append(('traits.depth', 'identity_traits',
                       'identity traits must be TR0073-TR0080'))
    hole_careers = {'sith', 'nightsister', 'mandalorian',
                    'beast_handler', 'entertainer', 'gambler', 'dancer',
                    'criminal_aegis'}
    if {row.get('career') for row in identity} != hole_careers:
        errors.append(('traits.depth', 'identity_traits',
                       'identity traits must cover the 8 career holes'))
    for row in identity:
        if row.get('source') != 'identity' or \
                row.get('chosen_or_earned') is not True:
            errors.append(('traits.depth', row.get('id'),
                           'identity is chosen or earned, never '
                           'inferred'))
        for field in ('label', 'edge', 'paired_cost', 'portrait_cue'):
            _td_text(errors, f"{row.get('id')}.{field}", row.get(field))
    known_refs = bank_refs | identity_refs
    narrator_refs = ids('narrator_cards')
    respec_refs = ids('respec_routes')

    # Card depth: every bank card, paired cost or burden edge, symmetric
    # opposites, portrait cue and narrator card. No benefit-only cards.
    depth = {row.get('trait_ref'): row for row in fixture['card_depth']}
    if set(depth) != bank_refs:
        errors.append(('traits.depth', 'card_depth',
                       'card_depth must cover TR0001-TR0072 exactly'))
    for ref, row in depth.items():
        for field in ('reaction_tags', 'trigger_tags'):
            tags = row.get(field, '').split('|')
            if not all(tags) or len(tags)!=len(set(tags)):
                errors.append(('traits.depth',ref,'Missing or duplicate trait tags'))
        kind = 'edge' if row.get('source') == 'burden' else 'cost'
        if row.get('paired_kind') != kind:
            errors.append(('traits.depth', ref,
                           f'{ref} paired_kind must be {kind}'))
        _td_text(errors, ref + '.paired', row.get('paired_cost_or_edge'))
        _td_text(errors, ref + '.portrait', row.get('portrait_cue'))
        _td_text(errors, ref + '.opposite_note',
                 row.get('opposite_note'))
        if row.get('axis') not in TRAIT_DEPTH_AXES:
            errors.append(('traits.depth', ref, 'unknown axis'))
        if row.get('respec_route') not in respec_refs:
            errors.append(('traits.depth', ref,
                           'respec route does not resolve'))
        if row.get('narrator_ref') not in narrator_refs:
            errors.append(('traits.depth', ref,
                           'narrator card does not resolve'))
        opp = row.get('opposite_ref')
        if opp:
            if opp not in depth or depth[opp].get('opposite_ref') != ref:
                errors.append(('traits.depth', ref,
                               'opposite pair must be symmetric'))
    burdens = {r for r, row in depth.items()
               if row.get('source') == 'burden'}
    if len(burdens) != 12:
        errors.append(('traits.depth', 'card_depth',
                       'exactly 12 burden cards carry paired edges'))

    # Backgrounds: refusal with a workaround, never a hard lock.
    if ids('background_depth', 'bundle_ref') != \
            {f'BG{n:04d}' for n in range(1, 13)}:
        errors.append(('traits.depth', 'background_depth',
                       'background_depth must cover BG0001-BG0012'))
    for row in fixture['background_depth']:
        _td_text(errors, row['bundle_ref'] + '.will_not',
                 row.get('will_not'))
        _td_text(errors, row['bundle_ref'] + '.workaround',
                 row.get('workaround'))
        if row.get('heat_modifier') not in (-1, 0, 1):
            errors.append(('traits.depth', row['bundle_ref'],
                           'heat modifier must be -1, 0 or 1'))

    # Burdens: trigger weight, payoff routes, two complications each.
    complications = fixture['burden_complications']
    comp_refs = ids('burden_complications')
    if {row.get('trait_ref') for row in fixture['burden_depth']} != \
            burdens:
        errors.append(('traits.depth', 'burden_depth',
                       'burden_depth must cover the 12 burdens'))
    for row in fixture['burden_depth']:
        if row.get('trigger_weight') not in (1, 2, 3, 4, 5):
            errors.append(('traits.depth', row['trait_ref'],
                           'trigger weight must be 1-5'))
        if row.get('payoff_routes') != 'pay_down|confront|embrace':
            errors.append(('traits.depth', row['trait_ref'],
                           'every burden needs all payoff routes'))
        refs = row.get('complication_refs') or []
        if len(refs) != 2 or not set(refs) <= comp_refs:
            errors.append(('traits.depth', row['trait_ref'],
                           'every burden needs two complications'))
    for row in complications:
        if row.get('burden_ref') not in burdens:
            errors.append(('traits.depth', row.get('id'),
                           'complication burden does not resolve'))
        routes = set((row.get('choice_routes') or '').split('|'))
        if not routes or not routes <= TRAIT_DEPTH_ACTIONS:
            errors.append(('traits.depth', row.get('id'),
                           'choice routes must be bank actions'))
        if row.get('narrator_ref') not in narrator_refs:
            errors.append(('traits.depth', row.get('id'),
                           'complication narrator card missing'))

    # Milestone chains end in a verb, not a percentage.
    for row in fixture['milestone_chains']:
        stages = (row.get('stage_refs') or '').split('|')
        if len(stages) < 2 or not set(stages) <= bank_refs:
            errors.append(('traits.depth', row.get('id'),
                           'chain stages must resolve to bank cards'))
        _td_text(errors, row.get('id') + '.capstone',
                 row.get('capstone_verb'))

    # Careers: 26 paths, two affinities and one friction each; identity
    # traits are affinities for the holes they fill.
    careers = fixture['career_affinities']
    if {row.get('career') for row in careers} != TRAIT_DEPTH_CAREERS:
        errors.append(('traits.depth', 'career_affinities',
                       'career matrix must cover all 26 paths'))
    affinity_use = set()
    for row in careers:
        aff = row.get('affinity_refs') or []
        if len(aff) != 2 or len(set(aff)) != 2 or \
                not set(aff) <= known_refs:
            errors.append(('traits.depth', row.get('career'),
                           'each career needs two distinct affinities'))
        affinity_use |= set(aff)
        if row.get('friction_ref') not in known_refs or \
                row.get('friction_ref') in aff:
            errors.append(('traits.depth', row.get('career'),
                           'friction trait must resolve and differ'))
    if not identity_refs <= affinity_use:
        errors.append(('traits.depth', 'career_affinities',
                       'every identity trait must be a career affinity'))

    # Flaw offers: habit-triggered, decline is free, axes covered.
    ids('flaw_offers')
    flaw_axes = {}
    for row in fixture['flaw_offers']:
        flaw_axes[row.get('axis')] = flaw_axes.get(row.get('axis'), 0) + 1
        if row.get('evidence_threshold') != 3 or \
                row.get('decline_effect') != 'none' or \
                row.get('cooldown_gates') != 5:
            errors.append(('traits.depth', row.get('id'),
                           'flaw offer needs threshold, free decline '
                           'and cooldown'))
        if row.get('boon_action') not in TRAIT_DEPTH_ACTIONS or \
                row.get('penalty_action') not in TRAIT_DEPTH_ACTIONS or \
                row.get('boon_action') == row.get('penalty_action'):
            errors.append(('traits.depth', row.get('id'),
                           'flaw boon and penalty must differ'))
    for axis in ('combat', 'social', 'economy', 'force', 'heat'):
        if flaw_axes.get(axis, 0) < 3:
            errors.append(('traits.depth', 'flaw_offers',
                           f'flaw offers need 3+ on the {axis} axis'))

    # NPC reactions: six archetypes, six rules each, bounded deltas.
    ids('npc_reactions')
    archetypes = {}
    for row in fixture['npc_reactions']:
        archetypes[row.get('archetype')] = \
            archetypes.get(row.get('archetype'), 0) + 1
        for field in ('stance_delta', 'price_delta', 'heat_delta'):
            if row.get(field) not in (-2, -1, 0, 1, 2):
                errors.append(('traits.depth', row.get('id'),
                               f'{field} out of bounds'))
    if set(archetypes.values()) != {6} or len(archetypes) != 6:
        errors.append(('traits.depth', 'npc_reactions',
                       'six archetypes with six rules each'))

    # Synergy and anti-synergy: 12 each, capped, refs resolve.
    ids('synergy_rules')
    kinds = {}
    for row in fixture['synergy_rules']:
        kinds[row.get('kind')] = kinds.get(row.get('kind'), 0) + 1
        if row.get('left_ref') not in known_refs or \
                row.get('right_ref') not in known_refs:
            errors.append(('traits.depth', row.get('id'),
                           'synergy refs must resolve'))
        pct = row.get('percent_delta')
        if row.get('kind') == 'synergy' and not (1 <= pct <= 5):
            errors.append(('traits.depth', row.get('id'),
                           'synergy percent must be 1-5'))
        if row.get('kind') == 'anti' and not (-5 <= pct <= -1):
            errors.append(('traits.depth', row.get('id'),
                           'anti-synergy percent must be -5..-1'))
        if row.get('counts_toward_cap') is not True:
            errors.append(('traits.depth', row.get('id'),
                           'synergy counts toward the cap'))
    if kinds != {'synergy': 12, 'anti': 12}:
        errors.append(('traits.depth', 'synergy_rules',
                       'need 12 synergy and 12 anti-synergy rules'))

    # Evolution: twelve lines, three stages, rising thresholds.
    ids('evolution')
    lines = {}
    for row in fixture['evolution']:
        lines.setdefault(row.get('line_ref'), []).append(row)
    if len(lines) != 12:
        errors.append(('traits.depth', 'evolution',
                       'evolution needs twelve lines'))
    for ref, rows in lines.items():
        rows.sort(key=lambda r: r.get('stage') or 0)
        if [r.get('stage') for r in rows] != [1, 2, 3] or \
                not (rows[0]['evidence_threshold'] <
                     rows[1]['evidence_threshold'] <
                     rows[2]['evidence_threshold']):
            errors.append(('traits.depth', ref,
                           'evolution stages must rise 1-2-3'))
        if ref not in known_refs:
            errors.append(('traits.depth', ref,
                           'evolution line does not resolve'))

    # Respec: diegetic routes, locked traits cost triple, no corruption.
    for row in fixture['respec_routes']:
        if row.get('locked_multiplier') != 3 or \
                row.get('corruption_delta') != 0:
            errors.append(('traits.depth', row.get('id'),
                           'locked multiplier 3, corruption untouched'))

    # Attunements: one slot, counted in the cap, provenance only.
    ids('attunements')
    for row in fixture['attunements']:
        if not (1 <= row.get('percent', 0) <= 8) or \
                row.get('counts_toward_cap') is not True:
            errors.append(('traits.depth', row.get('id'),
                           'attunement percent 1-8 inside the cap'))

    # Force modifiers never grant abilities or auto-corrupt.
    ids('force_modifiers')
    for row in fixture['force_modifiers']:
        if row.get('grants_ability') is not False or \
                row.get('auto_corrupts') is not False or \
                row.get('trait_ref') not in known_refs:
            errors.append(('traits.depth', row.get('id'),
                           'traits never grant abilities or '
                           'auto-corrupt'))

    # Accord heat: bounded, and never heat-down plus payout-up.
    ids('accord_heat_rules')
    for row in fixture['accord_heat_rules']:
        if row.get('trait_ref') not in known_refs or \
                row.get('delta') not in (-1, 1):
            errors.append(('traits.depth', row.get('id'),
                           'heat rule ref or delta invalid'))

    # Cap proposal arithmetic is Nathan's call, but it must add up.
    cap = fixture['cap_proposal']
    if cap.get('total_percent') != 25 or \
            cap.get('burden_headroom_percent') != 5 or \
            cap.get('hard_ceiling_percent') != \
            cap.get('total_percent', 0) + \
            cap.get('burden_headroom_percent', 0):
        errors.append(('traits.depth', 'cap_proposal',
                       'cap must be 25 + 5 burden headroom = 30'))
    if cap.get('subcaps') != {'combat': 15, 'social': 15,
                              'economy': 10, 'force': 10}:
        errors.append(('traits.depth', 'cap_proposal',
                       'sub-caps drifted from the proposal'))
    if cap.get('status') != 'nathan_call':
        errors.append(('traits.depth', 'cap_proposal',
                       'cap values stay flagged as Nathan calls'))

    # Narrator cards: show/react/never, no invented numbers.
    subjects = {row.get('subject_ref')
                for row in fixture['narrator_cards']}
    needed = known_refs | {r['id'] for r in complications} | \
        {r['id'] for r in fixture['flaw_offers']}
    if subjects != needed:
        errors.append(('traits.depth', 'narrator_cards',
                       'narrator cards must cover traits, identity '
                       'traits, complications and flaw offers'))
    for row in fixture['narrator_cards']:
        for field in ('show', 'react', 'never'):
            text = _td_text(errors, f"{row.get('id')}.{field}",
                            row.get(field))
            if any(ch.isdigit() for ch in text):
                errors.append(('traits.depth', row.get('id'),
                               'narrator card carries a number the '
                               'engine did not supply'))
    return errors




# --- trigger automation fixture (A-036) -------------------------------
# test/fixtures/trigger_automation.v1.json is the trigger.automation.v1
# registry: 10 pure/idempotent/flag-never-block automations in
# tools/trigger_automation.py, 20 golden cases, 7 rejected candidates.
# Engine hook wiring is ChatGPT LENGTH; this validator pins registry
# completeness and recomputes heat/corruption/context goldens from the
# declared tables (accord.heat.v1 bands, A-026 stages) by reading.
TRIGGER_AUTOMATION_IDS = (
    'save_integrity', 'equip_recompute', 'corruption_tick',
    'heat_tick', 'unique_loot_draw', 'board_refresh',
    'context_assemble', 'flag_bundle', 'telemetry_aggregate',
    'trait_flaw_offer')
TRIGGER_HEAT_BANDS = (
    ('clear', 0, 0, 0), ('noted', 1, 9, 6), ('inquiry', 10, 24, 4),
    ('wanted', 25, 44, 3), ('hunted', 45, 69, 2),
    ('sealed_hunt', 70, 89, 1), ('aurek_manhunt', 90, 100, 1))
TRIGGER_CORRUPTION_STAGES = (
    ('untouched', 0, 0), ('touched', 1, 24), ('marked', 25, 49),
    ('shadowed', 50, 74), ('hollowed', 75, 99), ('consumed', 100, 100))


def _trigger_band(value, table):
    for row in table:
        if row[1] <= value <= row[2]:
            return row
    return table[-1] if value > table[-1][2] else table[0]


def trigger_automation_errors(fixture):
    """A-036 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'trigger.automation'
    errors = []
    if not isinstance(fixture, dict) \
            or fixture.get('schema') != 'trigger.automation.v1':
        return [(name, 'schema', 'schema must be trigger.automation.v1')]
    registry = fixture.get('registry') or []
    ids = [row.get('id') for row in registry]
    if sorted(ids) != sorted(TRIGGER_AUTOMATION_IDS):
        errors.append((name, 'registry',
                       f'registry must be exactly the 10 automations, '
                       f'got {sorted(str(i) for i in ids)}'))
    for row in registry:
        rid = row.get('id')
        if row.get('mode') not in ('sync', 'async'):
            errors.append((name, str(rid), 'mode must be sync|async'))
        if row.get('failure_policy') != 'flag_never_block':
            errors.append((name, str(rid),
                           'failure_policy must be flag_never_block'))
        if row.get('idempotent') is not True:
            errors.append((name, str(rid), 'must declare idempotent'))
        if not row.get('trigger') or not row.get('gain'):
            errors.append((name, str(rid), 'trigger and gain required'))
    rejected = fixture.get('rejected') or []
    if len(rejected) < 5 or any(not r.get('why') for r in rejected):
        errors.append((name, 'rejected',
                       'at least 5 rejected candidates with reasons'))
    goldens = fixture.get('golden_cases') or []
    if [c.get('id') for c in goldens] != [f'TA{i:03}' for i in range(1,23)]:
        errors.append((name, 'goldens',
                       f'22 ordered golden cases, got {len(goldens)}'))
    per = {}
    for case in goldens:
        per[case.get('automation')] = per.get(case.get('automation'), 0) + 1
        expected = case.get('expected') or {}
        if 'flags' not in expected and \
                case.get('automation') != 'flag_bundle':
            errors.append((name, str(case.get('id')),
                           'expected output must carry flags list'))
        inp = case.get('input') or {}
        if case.get('automation') == 'heat_tick':
            heat = max(0, min(100, inp.get('heat', 0)))
            band = _trigger_band(heat, TRIGGER_HEAT_BANDS)
            decay = band[3] * max(0, inp.get('hours', 0)) \
                if inp.get('los_broken') is True and inp.get('outside_search_radius') is True else 0
            unknown = (inp.get('los_broken') is True and inp.get('hours',0)>0
                       and type(inp.get('outside_search_radius')) is not bool)
            if bool(expected.get('flags'))!=unknown or expected.get('decayed')!=decay:
                errors.append((name,str(case.get('id')),'Check radius evidence and decay'))
            after = max(0, min(100, heat - decay))
            gain = after // 2 if inp.get('jurisdiction_exit') \
                and after else 0
            if expected.get('heat') != after - gain \
                    or expected.get('notoriety_gain') != gain:
                errors.append((name, str(case.get('id')),
                               'heat golden does not recompute from '
                               'accord.heat.v1 bands'))
        if case.get('automation') == 'corruption_tick':
            after = expected.get('corruption')
            if not isinstance(after, (int, float)) \
                    or expected.get('stage') != _trigger_band(
                        after, TRIGGER_CORRUPTION_STAGES)[0] \
                    or expected.get('aura_active') is not (after >= 100):
                errors.append((name, str(case.get('id')),
                               'corruption golden stage/aura mismatch'))
        if case.get('automation') == 'context_assemble':
            if expected.get('tokens_used', 0) > \
                    inp.get('token_budget', 0) \
                    or expected.get('tokens_saved') != \
                    expected.get('tokens_total_catalogue', 0) \
                    - expected.get('tokens_used', 0):
                errors.append((name, str(case.get('id')),
                               'context golden over budget or '
                               'tokens_saved does not recompute'))
        if case.get('automation') == 'unique_loot_draw':
            drawn = expected.get('drawn_ids') or []
            if len(drawn) != len(set(drawn)) \
                    or (expected.get('item_id') is not None
                        and expected.get('item_id') not in drawn):
                errors.append((name, str(case.get('id')),
                               'unique draw must record drawn id once'))
    for automation in TRIGGER_AUTOMATION_IDS:
        if per.get(automation, 0) != (4 if automation=='heat_tick' else 2):
            errors.append((name, automation,
                           'two golden cases plus the radius pair for heat'))
    text = json.dumps(fixture).lower()
    if 'magic' in text:
        errors.append((name, 'fixture',
                       'canon lint: the Force, never magic'))
    return errors



# --- creation defaults (A-039) ---------------------------------------
# test/fixtures/creation_defaults.v1.json is creation.defaults.v1:
# Nathan's 11 default paths (hidden modifiers, engine-only), 15 classes
# (Nathan's verbatim names, correction 2026-12-31: no renaming, Grey
# Jedi replaces the former Force Strider slot, Dark Jedi added), and
# perk pools specific to class/path combination: 60 class + 33 path +
# 165 signature perks (one per 15x11 combination). Player-facing
# strings must never carry
# digits, stat codes or signed numbers: the buffs/debuffs are hidden
# from the user. Creation UI wiring is ChatGPT LENGTH
# (docs/creation-defaults.md).
CREATION_PATH_MODIFIERS = {
    'PTH-01': {'STR': 2}, 'PTH-02': {'CHA': 2}, 'PTH-03': {'INT': 2},
    'PTH-04': {'AGI': 2}, 'PTH-05': {'FRC': 2}, 'PTH-06': {'EMP': 2},
    'PTH-07': {'SEN': 2}, 'PTH-08': {'INT': 2, 'SEN': 5},
    'PTH-09': {'FRC': 2, 'SEN': 5}, 'PTH-10': {'SEN': 2, 'INT': 5},
    'PTH-11': {'LUK': 5, 'AGI': 5, 'INT': 5, 'CHA': 5, 'EMP': -10,
               'ENG': 5, 'FRC': 5},
}
CREATION_CAREERS = {
    'jedi_order', 'sith_collective', 'nightsister_clan',
    'independent_force_adept', 'mandalorian_warrior', 'soldier_trooper',
    'smuggler', 'covert_operative', 'crime_enforcer', 'aegis_agent',
    'state_officer', 'pilot', 'slicer', 'engineer_crafter', 'medic',
    'merchant_trader', 'diplomat', 'scout_ranger', 'archaeologist',
    'beast_handler', 'droid_specialist', 'entertainer', 'gambler',
    'dancer', 'companion', 'bounty_hunter',
}


def role_link_errors(spec, creation, catalog):
    classes={c['id'] for c in creation['classes']}
    paths={p['id'] for p in creation['paths']}
    known={'Desert Raider','Fugitive'} | {j for f,jobs in catalog.items() if f!='PREC' for j in jobs}
    errors=[]
    seen=set()
    covered=set()
    for cid, preferred, allowed in spec['rows']:
        picks,roles=preferred.split('|'),allowed.split('|')
        aliases={'FV001':2,'FV002':4}
        for ref,idx in aliases.items():
            if ref in roles:
                if len(catalog.get('SITH',[]))<=idx or catalog['SITH'][idx] not in FORCE_VOCAB_APPROVED[ref][:2]:
                    errors.append(('creation.roles',ref,'unresolved compatibility reference'))
                else:
                    roles[roles.index(ref)]=catalog['SITH'][idx]
        if (cid in seen or cid not in classes or len(picks)!=3 or len(set(picks))!=3
                or not set(picks)<=paths or len(set(roles))!=len(roles)
                or not set(roles)<=known or
                cid in {'CLS-05','CLS-13','CLS-15'} and set(roles).intersection(catalog['JEDI'])):
            errors.append(('creation.roles',cid,'verify class, paths, jobs and faction eligibility'))
        seen.add(cid)
        if cid!='CLS-12':
            covered.update(roles)
    if spec.get('schema')!='sgr.role-links.v1' or seen!=classes or covered!=known:
        errors.append(('creation.roles','coverage','require complete class and job coverage'))
    return errors


def creation_defaults_errors(fixture):
    """A-039 checks; returns [(check, key, message)]. Pure: no I/O."""
    import re as _re
    name = 'creation.defaults'
    errors = []
    if not isinstance(fixture, dict) \
            or fixture.get('schema') != 'creation.defaults.v1':
        return [(name, 'schema', 'schema must be creation.defaults.v1')]
    paths = fixture.get('paths') or []
    classes = fixture.get('classes') or []
    perks = fixture.get('perks') or []
    if [p.get('id') for p in paths] != [f'PTH-{i:02}' for i in range(1, 12)]:
        errors.append((name, 'paths', 'exactly PTH-01..PTH-11 in order'))
    if [c.get('id') for c in classes] != [f'CLS-{i:02}' for i in range(1, 16)]:
        errors.append((name, 'classes', 'exactly CLS-01..CLS-15 in order'))
    # Nathan correction 2026-12-31: class names/descriptions verbatim,
    # no renamed display names; display order is his list order.
    want_names = {
        'CLS-01': 'Berserker', 'CLS-02': 'Guardian', 'CLS-03': 'Fighter',
        'CLS-04': 'Jedi Knight', 'CLS-05': 'Sith Warrior',
        'CLS-06': 'Operative', 'CLS-07': 'Scout', 'CLS-08': 'Sentinel',
        'CLS-09': 'Consular', 'CLS-10': 'Engineer', 'CLS-11': 'Scholar',
        'CLS-12': 'Just a Girl', 'CLS-13': 'Grey Jedi',
        'CLS-14': 'Bounty Hunter', 'CLS-15': 'Dark Jedi'}
    want_desc = {
        'CLS-01': 'Raging storm. Demolish everything.',
        'CLS-02': 'Living wall. Protect others.',
        'CLS-03': 'Adaptable warrior.', 'CLS-04': 'Honor and blade.',
        'CLS-05': 'Strength through power.', 'CLS-06': 'Silent death.',
        'CLS-07': 'Always one step ahead.',
        'CLS-08': 'Nothing escapes notice.',
        'CLS-09': 'Force is your ally.', 'CLS-10': 'Tech serves you.',
        'CLS-11': 'Ancient secrets.', 'CLS-12': 'Special (name unlock)',
        'CLS-13': 'Walk between light and dark',
        'CLS-14': 'Track and capture. Profit from chaos.',
        'CLS-15': 'Power without masters.'}
    for c in classes:
        if c.get('name') != want_names.get(c.get('id')) \
                or c.get('original_name') != c.get('name'):
            errors.append((name, str(c.get('id')),
                           'class name must be Nathan verbatim, unrenamed'))
        if c.get('description') != want_desc.get(c.get('id')):
            errors.append((name, str(c.get('id')),
                           'class description must match Nathan short text'))
    by_id = {c.get('id'): c.get('name') for c in classes}
    display = [by_id.get(i) for i in fixture.get('class_display_order') or []]
    if display != ['Berserker', 'Guardian', 'Fighter', 'Operative',
                   'Scout', 'Sentinel', 'Consular', 'Engineer', 'Scholar',
                   'Just a Girl', 'Grey Jedi', 'Dark Jedi', 'Jedi Knight',
                   'Sith Warrior', 'Bounty Hunter']:
        errors.append((name, 'classes',
                       'class_display_order must be Nathan list verbatim'))
    for p in paths:
        if p.get('hidden_modifiers') != CREATION_PATH_MODIFIERS.get(p.get('id')):
            errors.append((name, str(p.get('id')),
                           'hidden modifiers must match Nathan table exactly'))
        if p.get('modifiers_visible') is not False:
            errors.append((name, str(p.get('id')),
                           'modifiers_visible must be false (hidden from user)'))
        for ref in p.get('career_affinities') or []:
            if ref not in CREATION_CAREERS:
                errors.append((name, str(p.get('id')),
                               f'unknown career affinity {ref}'))
    groups = [c.get('group') for c in classes]
    if groups != (['frontline'] * 5 + ['stealth'] * 3
                  + ['support'] * 3 + ['unique'] * 3 + ['frontline']):
        errors.append((name, 'classes',
                       'groups must be frontline 6 (Dark Jedi CLS-15) / '
                       'stealth 3 / support 3 / unique 3'))
    for c in classes:
        for ref in c.get('career_mapping') or []:
            if ref not in CREATION_CAREERS:
                errors.append((name, str(c.get('id')),
                               f'unknown career mapping {ref}'))
        for ref in c.get('kit_affinities') or []:
            if not _re.fullmatch(r'START-[A-Z]{4}-[12]', str(ref)):
                errors.append((name, str(c.get('id')),
                               f'kit affinity {ref} not a starting-kit ID'))
        for ref in c.get('ability_affinities') or []:
            if not _re.fullmatch(r'FRC-\d{4}', str(ref)):
                errors.append((name, str(c.get('id')),
                               f'ability affinity {ref} not an FRC ID'))
    kinds = {}
    for x in perks:
        kinds[x.get('kind')] = kinds.get(x.get('kind'), 0) + 1
    if kinds != {'class': 60, 'path': 33, 'signature': 165}:
        errors.append((name, 'perks',
                       f'perk kinds must be 60/33/165, got {kinds}'))
    ids = [x.get('id') for x in perks]
    if len(ids)!=len(set(ids)) or not all(ids) or any(
            x['id']!='PRK-SIG-'+str(x.get('class_id'))+'-'+str(x.get('path_id'))
            for x in perks if x.get('kind')=='signature'):
        errors.append((name,'perks','require unique IDs and exact signature owners'))
    names = [x.get('name') for x in perks]
    if len(names) != len(set(names)):
        errors.append((name, 'perks', 'perk names must be unique'))
    sig = {(x.get('class_id'), x.get('path_id')) for x in perks
           if x.get('kind') == 'signature'}
    want = {(c.get('id'), p.get('id')) for c in classes for p in paths}
    if sig != want:
        errors.append((name, 'signature',
                       'exactly one signature perk per class/path combination'))
    for c in classes:
        pool = [x['id'] for x in perks
                if x.get('kind') == 'class' and x.get('class_id') == c.get('id')]
        if c.get('perk_pool') != pool or len(pool) != 4:
            errors.append((name, str(c.get('id')), 'class perk pool must be its 4'))
    for p in paths:
        pool = [x['id'] for x in perks
                if x.get('kind') == 'path' and x.get('path_id') == p.get('id')]
        if p.get('perk_pool') != pool or len(pool) != 3:
            errors.append((name, str(p.get('id')), 'path perk pool must be its 3'))
    # Hidden-modifier enforcement: no digits/stat codes in player text.
    leak = _re.compile(r'\d|\b(STR|CHA|INT|AGI|FRC|EMP|SEN|LUK|ENG|WILL)\b')
    facing = []
    for p in paths:
        facing += [(p.get('id'), p.get(k)) for k in ('name', 'flavour', 'identity')]
    for c in classes:
        facing += [(c.get('id'), c.get(k)) for k in ('name', 'description')]
    for x in perks:
        facing += [(x.get('id'), x.get(k)) for k in ('name', 'effect', 'flavour')]
    for key, text in facing:
        if not isinstance(text, str) or not text.strip() or leak.search(text):
            errors.append((name, str(key),
                           'player-facing text leaks a number/stat code '
                           'or is empty; modifiers stay hidden'))
    for x in perks:
        hm = x.get('hidden_modifiers') or {}
        if not hm or any(k not in ('STR','CHA','INT','AGI','FRC','EMP','SEN',
                                   'LUK','ENG','WILL')
                         or not isinstance(v, int) or v == 0 or abs(v) > 5
                         for k, v in hm.items()):
            errors.append((name, str(x.get('id')),
                           'perk hidden_modifiers must be stat codes, '
                           'nonzero, within five'))
        if x.get('hidden_risk') not in ('-', 'corruption_risk',
                                        'corruption_risk_high'):
            errors.append((name, str(x.get('id')), 'hidden_risk token invalid'))
    exemplars = [x for x in perks if x.get('exemplar')]
    if len(exemplars) != 10:
        errors.append((name, 'exemplars',
                       f'Nathan 10 perk exemplars required, got {len(exemplars)}'))
    custom = fixture.get('custom_options') or {}
    cases = custom.get('cases') or []
    if [c.get('id') for c in cases] != [f'CUST-{i:02}' for i in range(1, 7)]:
        errors.append((name, 'custom_options',
                       'six custom-option cases CUST-01..06 required'))
    if {c.get('kind') for c in cases} != {'custom_path', 'custom_class',
                                          'custom_perk', 'full_custom'}:
        errors.append((name, 'custom_options',
                       'custom cases must cover path/class/perk/full'))
    envelopes = {
        'custom_path': ({p['id'] for p in paths}, 'within path envelope'),
        'custom_class': (set(by_id), 'class perk budget'),
        'custom_perk': ({'combination_signature_budget'}, 'within five per stat'),
        'full_custom': ({'nearest_profiles_each'}, 'all caps apply')}
    for c in cases:
        targets,bound = envelopes.get(c.get('kind'),(set(),None))
        if c.get('maps_to') not in targets or c.get('hidden_modifier_bound')!=bound:
            errors.append((name, str(c.get('id')), 'unknown target or incorrect custom envelope'))
        if not c.get('maps_to') or not c.get('hidden_modifier_bound') \
                or not c.get('narrator_tag'):
            errors.append((name, str(c.get('id')),
                           'custom case needs mapping, bound, narrator tag'))
    rules = fixture.get('choice_rules') or {}
    if rules.get('custom_always_available') is not True:
        errors.append((name, 'choice_rules',
                       'custom option must always be available'))
    if 'flow unchanged' not in str(rules.get('flow')):
        errors.append((name, 'choice_rules',
                       'creator flow must stay unchanged; data only'))
    if rules.get('choose') != 2 or '8' not in str(rules.get('perk_pool_offered')):
        errors.append((name, 'choice_rules', 'offer 8 (1+4+3), choose 2'))
    text = json.dumps(fixture).lower()
    if 'magic' in text:
        errors.append((name, 'fixture', 'canon lint: the Force, never magic'))
    return errors

# --- table manifest (A-038) -------------------------------------------
# test/fixtures/table_manifest.v1.json indexes every data domain's
# canonical home: Google Sheet, fixture contract, code table, or derived
# artifact. It records sheet IDs/tabs/row floors and sync direction so a
# second truth cannot appear silently. Presence-aware in check(): absent
# skips, present must validate. Pure: no I/O; repo-path existence is
# checked by the caller through existing_paths.
TABLE_MANIFEST_KINDS = {
    'sheet', 'fixture', 'fixture_contract', 'golden', 'code', 'derived',
}

def manifest_home(home):
    return (isinstance(home,str) and
            re.fullmatch(r'(?:test/fixtures|assets|tools|lib|skills|docs)/[\w./-]+',home)
            and all(p not in ('','.','..') for p in home.split('/')))


def manifest_files(root, fixture):
    root = root.resolve()
    found = set()
    for row in fixture.get('domains', []):
        if not isinstance(row,dict) or row.get('kind')=='sheet':
            continue
        home=row.get('canonical')
        if manifest_home(home):
            path=root/home
            if path.resolve().is_relative_to(root) and path.is_file():
                found.add(home)
    return found


def table_manifest_errors(fixture, existing_paths=None):
    """A-038 checks; returns [(check, key, message)]. Pure: no I/O."""
    errors = []
    if fixture.get('schema') != 'table.manifest.v1':
        errors.append(('table.manifest', 'schema',
                       'schema must be table.manifest.v1'))
    domains = fixture.get('domains')
    if not isinstance(domains, list) or not domains:
        return errors + [('table.manifest', 'domains',
                          'domains must be a nonempty list')]
    seen_ids, seen_homes, seen_sheets = set(), {}, set()
    for row in domains:
        if not isinstance(row, dict):
            errors.append(('table.manifest', 'domain',
                           'domain rows must be objects'))
            continue
        did = row.get('id')
        if not did or did in seen_ids:
            errors.append(('table.manifest', did,
                           'domain id missing or duplicated'))
        seen_ids.add(did)
        kind = row.get('kind')
        if kind not in TABLE_MANIFEST_KINDS:
            errors.append(('table.manifest', did,
                           f'unknown kind {kind!r}'))
        home = row.get('canonical')
        if not home:
            errors.append(('table.manifest', did,
                           'canonical home is required'))
        elif home in seen_homes:
            errors.append(('table.manifest', did,
                           f'canonical home {home!r} already claimed '
                           f'by {seen_homes[home]!r}'))
        else:
            seen_homes[home] = did
        if kind!='sheet' and (not manifest_home(home) or
                (existing_paths is not None and home not in existing_paths)):
            errors.append(('table.manifest', did,
                           f'canonical repo path {home!r} does not exist'))
        if not row.get('sync'):
            errors.append(('table.manifest', did,
                           'sync direction is required'))
        if kind == 'sheet':
            sid = row.get('sheet_id')
            if not isinstance(sid,str) or not sid.strip() or sid in seen_sheets:
                errors.append(('table.manifest', did,
                               'sheet_id missing or duplicated'))
            seen_sheets.add(sid)
            if not isinstance(row.get('tab'),str) or not row['tab'].strip():
                errors.append(('table.manifest', did, 'tab is required'))
            floor = row.get('rows_floor')
            if type(floor) is not int or floor < 1:
                errors.append(('table.manifest', did,
                               'rows_floor must be a positive integer'))
            if not row.get('csv_id'):
                errors.append(('table.manifest', did,
                               'csv_id is required for sheet domains'))
        if kind == 'derived':
            if not row.get('generator') or not row.get('input'):
                errors.append(('table.manifest', did,
                               'derived domains name generator and input'))
    return errors



# --- class TLC stealth + support (A-042) -------------------------------
# test/fixtures/class_tlc_stealth_support.v1.json: bounty-hunter revamp
# TLC depth for Operative/Scout/Sentinel/Consular/Engineer/Scholar.
# Nathan verbatim names/descriptions (creation defaults A-039); hidden
# modifiers stay hidden (no digits/stat codes in player-facing text);
# gear examples are canonical unnamed IDs only. Presence-aware in
# check(): absent skips, present must validate. Pure: no I/O.
CLASS_TLC_SS_ROSTER = {
    'CLS-06': ('Operative', 'stealth', 'Silent death.'),
    'CLS-07': ('Scout', 'stealth', 'Always one step ahead.'),
    'CLS-08': ('Sentinel', 'stealth', 'Nothing escapes notice.'),
    'CLS-09': ('Consular', 'support', 'Force is your ally.'),
    'CLS-10': ('Engineer', 'support', 'Tech serves you.'),
    'CLS-11': ('Scholar', 'support', 'Ancient secrets.'),
}
CLASS_TLC_SS_PATHS = ['Violence', 'Social', 'Mystery', 'Chaos', 'Power',
                      'Roleplay', 'Stealth', 'Codebreaker', 'Balance',
                      'Scholar', 'Chosen One']
CLASS_TLC_SS_TIERS = ['E', 'D', 'C', 'B', 'A', 'S']
_CLASS_TLC_SS_STAT = re.compile(
    r'\b(STR|AGI|VIT|INT|CHA|SEN|FRC|EMP|LUK|WILL|CRP)\b')
_CLASS_TLC_SS_IDKEYS = {'id', 'ability_id', 'npc_id', 'faction_id',
                        'canonical_item_ids', 'trait_affinities',
                        'career_mapping', 'kit_affinities', 'pay_band_token',
                        'rank_band', 'tier', 'group', 'path'}


def _class_tlc_ss_prose(node, key=''):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _class_tlc_ss_prose(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from _class_tlc_ss_prose(v, key)
    elif isinstance(node, str) and key not in _CLASS_TLC_SS_IDKEYS:
        yield node


def class_tlc_stealth_support_errors(fixture):
    """A-042 checks; returns [(check, key, message)]. Pure: no I/O."""
    name = 'class.tlc.stealth_support'
    errors = []
    if fixture.get('schema') != 'class.tlc.stealth_support.v1':
        errors.append((name, 'schema',
                       'schema must be class.tlc.stealth_support.v1'))
    classes = fixture.get('classes')
    if not isinstance(classes, list) or len(classes) != 6:
        return errors + [(name, 'classes', 'exactly six classes required')]
    if {c.get('id') for c in classes} != set(CLASS_TLC_SS_ROSTER):
        errors.append((name,'classes','require each roster ID exactly once'))
    seen_jobs, seen_ranks = set(), set()
    for c in classes:
        cid = c.get('id')
        want = CLASS_TLC_SS_ROSTER.get(cid)
        if want is None:
            errors.append((name, cid, 'class outside stealth/support roster'))
            continue
        if (c.get('name'), c.get('group'), c.get('description')) != want:
            errors.append((name, cid,
                           'name/group/description must stay Nathan verbatim'))
        def need(cond, msg):
            if not cond:
                errors.append((name, cid, msg))
        need(len(c.get('entry', {}).get('routes', [])) == 3, 'three entry routes')
        need(len(c.get('entry', {}).get('career_mapping', [])) >= 2,
             'career mapping required')
        need(len(c.get('entry', {}).get('kit_affinities', [])) == 2,
             'two kit affinities')
        ranks = c.get('ranks', [])
        need(len(ranks) == 6, 'six ranks per class')
        for r in ranks:
            if r.get('id') in seen_ranks or not r.get('name'):
                errors.append((name, cid, 'rank ids unique and named'))
            seen_ranks.add(r.get('id'))
        need(len(c.get('specializations', [])) == 3, 'three specializations')
        loop = c.get('core_loop', {})
        need(len(loop.get('verbs', [])) == 8, 'eight core-loop verbs')
        need(len(loop.get('phases', [])) == 5, 'five core-loop phases')
        force = c.get('force_synergies', [])
        need(len(force) == 4 and len({f.get('ability_id') for f in force}) == 4
             and all(re.fullmatch(r'FRC-\d{4}', f.get('ability_id') or '')
                     for f in force), 'four distinct FRC synergies')
        gear = c.get('gear_progression', [])
        need([g.get('tier') for g in gear] == CLASS_TLC_SS_TIERS,
             'gear progression covers E through S in order')
        for g in gear:
            ids = g.get('canonical_item_ids', [])
            need(bool(ids) and all(re.fullmatch(
                r'(WPN|ARM|CLO|CSM|ITM)-[0-9A-Z-]+', i) for i in ids),
                'gear examples are canonical item IDs')
        need(bool(c.get('economy', {}).get('pay_band_token')),
             'economy pay band token required')
        need(len(c.get('danger_failure', [])) == 4, 'four danger/failure rows')
        need(len(c.get('reputation', [])) == 3, 'three reputation rows')
        need(len(c.get('rivals', [])) == 3
             and all(r.get('npc_id') and r.get('hook')
                     for r in c.get('rivals', [])), 'three rival NPC hooks')
        jobs = c.get('seed_jobs', [])
        need(len(jobs) == 12, 'twelve seed jobs')
        for j in jobs:
            if j.get('id') in seen_jobs or not j.get('title'):
                errors.append((name, cid, 'seed job ids unique and titled'))
            seen_jobs.add(j.get('id'))
            need(j.get('rank_band') in CLASS_TLC_SS_TIERS, 'job rank band valid')
        need(len(c.get('narrator_cards', [])) == 6, 'six narrator cards')
        need(len(c.get('ambition_steps', [])) == 6, 'six ambition steps')
        need(bool(c.get('mastery')), 'mastery line required')
        combos = c.get('path_combos', [])
        need([x.get('path') for x in combos] == CLASS_TLC_SS_PATHS
             and all(x.get('identity') for x in combos),
             'eleven path combos in canonical path order')
        traits = c.get('trait_affinities', [])
        need(len(traits) == 6 and len(set(traits)) == 6
             and all(re.fullmatch(r'TR\d{4}', t) for t in traits),
             'six distinct trait affinities')
    counts = fixture.get('counts', {})
    recomputed = {
        'classes': len(classes),
        'ranks': sum(len(c.get('ranks', [])) for c in classes),
        'specializations': sum(len(c.get('specializations', []))
                               for c in classes),
        'seed_jobs': sum(len(c.get('seed_jobs', [])) for c in classes),
        'narrator_cards': sum(len(c.get('narrator_cards', []))
                              for c in classes),
        'path_combos': sum(len(c.get('path_combos', [])) for c in classes),
        'force_synergies': sum(len(c.get('force_synergies', []))
                               for c in classes),
        'rivals': sum(len(c.get('rivals', [])) for c in classes),
    }
    if counts != recomputed:
        errors.append((name, 'counts', 'counts must recompute from rows'))
    for text in _class_tlc_ss_prose(fixture.get('classes', [])):
        if any(ch.isdigit() for ch in text):
            errors.append((name, 'hidden', 'digits in player-facing text'))
            break
    for text in _class_tlc_ss_prose(fixture.get('classes', [])):
        if _CLASS_TLC_SS_STAT.search(text):
            errors.append((name, 'hidden', 'stat code in player-facing text'))
            break
    blob = json.dumps(fixture).lower()
    if 'magic' in blob:
        errors.append((name, 'fixture', 'canon lint: the Force, never magic'))
    return errors


# --- frontline class TLC (A-044) --------------------------------------
# classes.frontline.v1: Berserker/Guardian/Fighter/Jedi Knight/Sith
# Warrior at bounty-hunter template depth plus Bounty Hunter gap-fill
# against bounty.hunting.v1 (A-029). Final class names per Nathan
# correction on A-039; CLS IDs stable. Presence-aware in check().
CLASSES_FRONTLINE_ROSTER = (('CLS-01', 'Berserker'), ('CLS-02', 'Guardian'),
                            ('CLS-03', 'Fighter'), ('CLS-04', 'Jedi Knight'),
                            ('CLS-05', 'Sith Warrior'))
CLASSES_FRONTLINE_PATHS = ('Violence', 'Social', 'Mystery', 'Chaos', 'Power',
                           'Roleplay', 'Stealth', 'Codebreaker', 'Balance',
                           'Scholar', 'Chosen One')
CLASSES_FRONTLINE_TIERS = ('E', 'D', 'C', 'B', 'A', 'S')
CLASSES_FRONTLINE_HIDDEN_LOCS = ('LOC027', 'LOC028', 'LOC032', 'LOC033')
CLASSES_FRONTLINE_BANNED = ('magic', 'magick', 'kotor', 'swtor', 'skyrim',
                            'diablo', 'warcraft', 'battlefront',
                            'fallen order', 'jedi academy')
CLASSES_FRONTLINE_PROSE = ('fantasy', 'promise', 'anti_fantasy', 'first_hook',
                           'refusal', 'trial', 'risk', 'note', 'objective',
                           'twist', 'failure', 'hook', 'cue', 'exercise',
                           'preparation', 'verification', 'legacy',
                           'identity', 'stance', 'consequence', 'recovery',
                           'trigger', 'description')
CLASSES_FRONTLINE_STAT_CODES = ('STR', 'AGI', 'CHA', 'INT', 'SEN', 'EMP',
                                'LUK', 'ENG', 'WILL', 'CRP')


def _classes_frontline_prose_errors(check, node, errors):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in CLASSES_FRONTLINE_PROSE and isinstance(value, str):
                if any(ch.isdigit() for ch in value):
                    errors.append((check, key,
                                   'hidden-modifier rule: no digits in '
                                   'player-facing prose'))
                for code in CLASSES_FRONTLINE_STAT_CODES:
                    if f' {code} ' in f' {value} ':
                        errors.append((check, key,
                                       'hidden-modifier rule: no stat '
                                       'codes in player-facing prose'))
            _classes_frontline_prose_errors(check, value, errors)
    elif isinstance(node, list):
        for value in node:
            _classes_frontline_prose_errors(check, value, errors)


def classes_frontline_errors(fixture):
    """A-044: frontline class TLC depth (classes.frontline.v1)."""
    errors = []
    check = 'classes.frontline'
    if not isinstance(fixture, dict) or \
            fixture.get('schema') != 'classes.frontline.v1':
        return [(check, 'classes_frontline',
                 'schema must be classes.frontline.v1')]
    text = json.dumps(fixture).lower()
    for banned in CLASSES_FRONTLINE_BANNED:
        if banned in text:
            errors.append((check, banned,
                           f'source-game/canon wording {banned!r} in data'))
    _classes_frontline_prose_errors(check, fixture, errors)
    classes = fixture.get('classes') or []
    if [(c.get('id'), c.get('name')) for c in classes] != \
            list(CLASSES_FRONTLINE_ROSTER):
        errors.append((check, 'roster',
                       'frontline roster must be CLS-01..05 with final '
                       'Nathan class names in order'))
    seen_ids = set()

    def claim(row_id):
        if not row_id or row_id in seen_ids:
            errors.append((check, str(row_id), 'duplicate or missing row id'))
        seen_ids.add(row_id)

    for cls in classes:
        cid = cls.get('id')
        identity = cls.get('identity') or {}
        for field in ('fantasy', 'promise', 'anti_fantasy'):
            if not identity.get(field):
                errors.append((check, str(cid), f'identity missing {field}'))
        if len(identity.get('tokens') or []) < 4 or \
                len(identity.get('tells') or []) < 3:
            errors.append((check, str(cid), 'identity needs tokens and tells'))
        entry = cls.get('entry') or {}
        if len(entry.get('requirements') or []) < 3 or \
                not entry.get('first_hook'):
            errors.append((check, str(cid), 'entry needs requirements and hook'))
        ranks = cls.get('ranks') or []
        if len(ranks) < 5 or [r.get('rank') for r in ranks] != \
                list(range(1, len(ranks) + 1)):
            errors.append((check, str(cid), 'ranks must be 5+ in order'))
        for rank in ranks:
            if not rank.get('title') or not rank.get('unlocks') or \
                    not rank.get('trial'):
                errors.append((check, str(cid), 'rank needs title/unlocks/trial'))
        specs = cls.get('specializations') or []
        if len(specs) != 4:
            errors.append((check, str(cid), 'exactly 4 specializations'))
        for spec in specs:
            claim(spec.get('id'))
            if len(spec.get('verbs') or []) < 3 or not spec.get('risk'):
                errors.append((check, str(spec.get('id')),
                               'specialization needs verbs and risk'))
        loop = cls.get('core_loop') or {}
        if len(loop.get('verbs') or []) < 8 or \
                len(loop.get('steps') or []) < 5 or \
                len(loop.get('decisions') or []) < 3:
            errors.append((check, str(cid),
                           'core loop needs 8+ verbs, 5 steps, 3 decisions'))
        for syn in cls.get('frc_synergies') or []:
            if not str(syn.get('ability_id', '')).startswith('FRC-'):
                errors.append((check, str(cid), 'FRC synergy must cite FRC id'))
        if len(cls.get('frc_synergies') or []) < 5:
            errors.append((check, str(cid), 'need 5+ FRC synergies/counters'))
        gear = cls.get('gear_progression') or []
        if [g.get('tier') for g in gear] != list(CLASSES_FRONTLINE_TIERS):
            errors.append((check, str(cid), 'gear progression must cover E-S'))
        for row in gear:
            refs = row.get('item_refs') or []
            if row.get('tier') == 'S' and refs:
                errors.append((check, str(cid),
                               'S tier carries no refs: named canon is '
                               'owner-bound loot only (A-025)'))
            if row.get('tier') != 'S' and len(refs) < 2:
                errors.append((check, str(cid),
                               'each E-A gear tier needs 2+ canonical refs'))
            for ref in refs:
                if ref.get('tier') != row.get('tier') or \
                        '-' not in str(ref.get('item_id', '')):
                    errors.append((check, str(ref.get('item_id')),
                                   'gear ref must be canonical ID at row tier'))
        economy = cls.get('economy') or {}
        for field in ('income', 'costs', 'sinks'):
            if len(economy.get(field) or []) < 3:
                errors.append((check, str(cid), f'economy needs {field}'))
        if len(cls.get('danger_failure') or []) < 5:
            errors.append((check, str(cid), 'need 5+ danger/failure states'))
        reputation = cls.get('reputation') or {}
        if len(reputation.get('tracks') or []) < 4 or \
                len(reputation.get('faction_interactions') or []) < 4:
            errors.append((check, str(cid),
                           'reputation needs tracks and faction stances'))
        rivals = cls.get('rivals') or []
        if len(rivals) < 4:
            errors.append((check, str(cid), 'need 4+ rival NPC hooks'))
        for rival in rivals:
            if not rival.get('npc_id') or not rival.get('hook'):
                errors.append((check, str(cid), 'rival needs seed NPC id and hook'))
        jobs = cls.get('jobs') or []
        if len(jobs) != 12:
            errors.append((check, str(cid), 'exactly 12 seed jobs per class'))
        job_tiers = set()
        for job in jobs:
            claim(job.get('id'))
            job_tiers.add(job.get('tier'))
            if job.get('location_id') in CLASSES_FRONTLINE_HIDDEN_LOCS:
                errors.append((check, str(job.get('id')),
                               'seed jobs never route to hidden locations'))
            for field in ('title', 'objective', 'twist', 'failure',
                          'reward_band'):
                if not job.get(field):
                    errors.append((check, str(job.get('id')),
                                   f'job missing {field}'))
        if job_tiers != set(CLASSES_FRONTLINE_TIERS):
            errors.append((check, str(cid), 'seed jobs must cover tiers E-S'))
        cards = cls.get('narrator_cards') or []
        if len(cards) != 8:
            errors.append((check, str(cid), 'exactly 8 narrator cards'))
        for card in cards:
            claim(card.get('id'))
            if not card.get('cue'):
                errors.append((check, str(card.get('id')), 'card needs cue'))
        ambition = cls.get('ambition_steps') or []
        if len(ambition) != 6:
            errors.append((check, str(cid), 'exactly 6 ambition steps'))
        for step in ambition:
            claim(step.get('id'))
            blob = json.dumps(step).lower()
            if 'credit' in blob or ' xp' in blob:
                errors.append((check, str(step.get('id')),
                               'ambition exercises never grant rewards'))
        mastery = cls.get('mastery') or {}
        if len(mastery.get('titles') or []) < 3 or \
                len(mastery.get('trials') or []) < 3 or \
                not mastery.get('legacy'):
            errors.append((check, str(cid),
                           'mastery needs titles, trials and legacy'))
        combos = cls.get('path_combos') or []
        if [c.get('path') for c in combos] != \
                list(CLASSES_FRONTLINE_PATHS):
            errors.append((check, str(cid),
                           'path combos must cover all 11 paths in order'))
        if len(cls.get('trait_affinities') or []) != 6:
            errors.append((check, str(cid), 'exactly 6 trait affinities'))
        for trait in cls.get('trait_affinities') or []:
            if not str(trait.get('trait_id', '')).startswith('TR'):
                errors.append((check, str(cid), 'trait affinity must cite TR id'))
    gap = fixture.get('bounty_hunter_gap_fill') or {}
    if (gap.get('id'), gap.get('name')) != ('CLS-14', 'Bounty Hunter'):
        errors.append((check, 'bounty_gap', 'gap fill must be CLS-14 Bounty Hunter'))
    if len(gap.get('specializations') or []) != 4 or \
            len(gap.get('path_combos') or []) != 11 or \
            len(gap.get('trait_affinities') or []) != 6 or \
            len(gap.get('frc_synergies') or []) < 5 or \
            len(gap.get('failure_states') or []) < 4:
        errors.append((check, 'bounty_gap',
                       'bounty gap fill incomplete against template'))
    if [c.get('path') for c in gap.get('path_combos') or []] != \
            list(CLASSES_FRONTLINE_PATHS):
        errors.append((check, 'bounty_gap', 'bounty combos must cover 11 paths'))
    for spec in gap.get('specializations') or []:
        claim(spec.get('id'))
    cards = gap.get('narrator_cards') or []
    if (len(cards)!=4 or {c.get('cue_key') for c in cards} !=
            {'surrender_offer','live_cargo','poached','code_hearing'}
            or any(not c.get('cue') for c in cards)):
        errors.append((check,'bounty_gap','require all four distinct bounty cues'))
    for card in cards:
        claim(card.get('id'))
    counts = fixture.get('counts') or {}
    expected = {
        'frontline_classes': len(classes),
        'ranks': sum(len(c.get('ranks') or []) for c in classes),
        'seed_jobs': sum(len(c.get('jobs') or []) for c in classes),
        'path_combos': sum(len(c.get('path_combos') or []) for c in classes)
                       + len(gap.get('path_combos') or []),
    }
    for key in ('specializations','narrator_cards','ambition_steps','rivals',
                'frc_synergies','trait_affinities'):
        expected[key] = sum(len(c.get(key) or []) for c in [*classes,gap])
    expected['gear_refs'] = sum(len(g.get('item_refs') or []) for c in classes
                                for g in c.get('gear_progression') or [])
    expected['danger_states'] = sum(len(c.get('danger_failure') or []) for c in classes) + len(gap.get('failure_states') or [])
    for key, value in expected.items():
        if counts.get(key) != value:
            errors.append((check, key,
                           f'counts.{key} must recompute to {value}'))
    return errors


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent
    rep = check(root)
    for check_name, key, message in rep.errors:
        print(f'ERROR [{check_name}] {message}')
    for check_name, key, message, reason in rep.waived:
        print(f'WAIVED [{check_name}] {message} -- {reason}')
    for family in rep.skipped:
        print(f'SKIPPED {family}')
    print(f'{len(rep.errors)} error(s), {len(rep.waived)} waived')
    return 1 if rep.errors or rep.waived else 0


if __name__ == '__main__':
    raise SystemExit(main())
