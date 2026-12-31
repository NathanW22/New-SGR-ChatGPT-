# SGR vocabulary and secrecy surfaces

> Stamp: last reviewed against main 1.22.0+44 (7db4089), 2026-12-31.

Single source for the vocabularies that used to be documented in
three places or none. `tools/cross_reference.py` checks the shipped
tables against this page; when a vocabulary changes, change the
table, this page, and the validator record in the same PR. The
engine calculates every mechanical result; these tables only name
the values it may return. Canon locks apply throughout: the Force,
never magic; no Vader label without in-story proof; never PC
speech; Aegis Accord, not Concord.

## Doc stamp convention

Contributor docs carry one stamp line near the top:

```text
> Stamp: last reviewed against main <version>+<build> (<short-sha>), <YYYY-MM-DD>.
```

The stamp means a person verified the page's counts and claims
against that main. It does not mean the page was introduced in
that version; historical sections keep their own version headings
and are labelled historical where they no longer describe current
state. A count without a stamp is treated as a fossil: verify it
against current main before trusting or quoting it. The validator
requires the stamp on `docs/data-authoring.md`,
`docs/error-messages.md`, `docs/narrator-contract.md`,
`docs/parity-matrix.md`, this page, and `test/fixtures/README.md`,
and the stamped version+build must match `pubspec.yaml`: a release
bump re-stamps these pages in the same PR after re-review, so a
stale stamp fails validation instead of fossilising.

## Tier ladders: E–S and E–EX

Two ladders coexist by design; neither is a typo for the other.

| Ladder | Values | Used by |
| --- | --- | --- |
| E–S | E, D, C, B, A, S | Gate generation ranks (`lib/core/gate.dart` `ranks`), gear registry tiers, named canon items (always S) |
| E–EX | E, D, C, B, A, S, EX | Inhabitant ranks (`lib/core/inhabitants.dart` `ranksOfPower`), gate loot pool ranks, `GATE_XP` (`tools/progression.py`), world-sim gate threads |

EX sits above S only where a generated inhabitant, pool, or XP
award needs a rank past the Gate cap. EX is never a gear tier: no
registry row carries it, and a named item is S, not EX. Corruption
is assigned by provenance, never by tier or faction template.

## Faction codes: doctrine 19 vs catalog 24

The supplied faction master named 19 factions; those 19 retain
their original Dispatch doctrine pools and seeded draws. The
catalog later grew to 24 named factions (MERG, EXIL, SHBR, WAYF,
SHCO joined) plus NONE for the unaffiliated. Today three tables
must agree exactly, and the validator enforces it:

- Doctrine (`lib/core/factions.dart`): 24 rows.
- NPC catalog (`lib/core/npc_catalog.dart`): the same 24 plus NONE.
- Faction names (`tools/faction_names.json`): the same 24.

So "19" in older Dispatch notes is the historical master count,
not the current doctrine size; "24" is the current catalog size.
AEGI is the Aegis Accord in all three.

## Seed ID prefixes (28)

NPC IDs are `<prefix><number>`, except the four `ARC-*`
identities. The prefix is the faction code except the recorded
exceptions. IDs are stable and never reused.

| Prefix | Faction | Prefix | Faction | Prefix | Faction |
| --- | --- | --- | --- | --- | --- |
| AEGI | AEGI | HUNT | HUNT | REPU | REPU |
| ARC | per-row (HUNT/PREC/SITH/SEPA) | HUTT | HUTT | RUNR | RUNR |
| ARCA | ARCA | JEDI | JEDI | SEN | REPU |
| BLAC | BLAC | MAND | MAND | SHBR | SHBR |
| CIV | NONE | MERG | MERG | SHCO | SHCO |
| CLONE | REPU | NIGH | NIGH | SITH | SITH |
| CORP | CORP | NOCT | NOCT | VAGA | VAGA |
| CRIM | CRIM | PREC | PREC | WAYF | WAYF |
| EXIL | EXIL | REDR | REDR | SEPA | SEPA |
| FORB | FORB | | | | |

That is 28 prefixes and 13 prefix≠faction rows: SEN001, CLONE001,
CIV001–CIV007 (including Nira Sol, CIV003, yellow Twi'lek), and
ARC-SV / ARC-ZV / ARC-DV / ARC-GG. Locations are `LOC001`–`LOC034`
today; Corellia is LOC034, the 27th Gate site.

## Location types (10 free-text values)

Seed location `type` is free text, not an enum. The 10 values in
use at the stamp above are: Planet, Moon, Region, Station,
Facility, Site, Gate Site, Site (unlisted), City (Tatooine),
Site (Nar Shaddaa, under LOC007). Adding a value is a vocabulary
change: record it here and in the validator in the same PR, or
the agreement check fails. 27 of the 34 locations are Gate sites
with civic/commerce rows; the rest are housed or hidden locations
without a public site.

## Secrecy surfaces: Low Choir and Ear's Temple

LOC032 The Low Choir and LOC033 The Ear's Temple are member-only,
narrator-only places (with LOC027 and LOC028 in the hidden set).
Name and door are learned only through FORB trust in that save.
This table states where the secrecy must hold; the validator
enforces the machine-readable rows.

| Surface | May it print the name? | Rule |
| --- | --- | --- |
| `assets/seed.json` | Host only | Seed lore is the record of truth, including door secrets. It is host data, never a player handout. |
| `lib/core/narrative_context.dart` | Narrator guidance only | Location cards guide voice and taboo ("never route, reveal or teleport"); cards never carry passwords or routing. |
| `lib/core/sandbox_context.dart` | No | `hiddenSites` = {LOC027, LOC028, LOC032, LOC033} are excluded from sandbox indexes and opening destinations unless the scene is already there. |
| `lib/core/story_bank.dart` | One recorded case place | The choir case authors "The Low Choir · Antechamber" as a case place. That is the only story-bank mention; adding another requires reviewing this table first. |
| `tools/prose_lint.py` | Lint pattern only | The lint flags routing/revealing prose naming the Low Choir or Ear's Temple outside earned trust. |
| player-facing choices | No | Choices, menus, briefs and public projections never route to, name, or offer travel to a hidden site. |
| narrator guidance | Earned trust only | The narrator may use the name only after the save establishes membership/trust; before that, neither name nor door exists for the PC. |
| `docs/vocabulary.md` | This table only | Contributor docs may name the places to state the rule; they must not print door secrets or routing detail. |

The same discipline covers LOC027 (Precursor Vault) and LOC028
(Bleeding Cathedral): narrator-only, never public routing.

## Force and ichor wording (A-008, drafted, not yet renamed)

Canon lock: the Force, never magic. At 1.18.0+36 the shipped
catalog/site strings still carry four pre-lock values. ChatGPT
accepted the draft for 1.17 with the condition: preserve legacy
IDs and test aliases before renaming. The replacements below are
therefore pinned in `test/fixtures/force_vocabulary.json`
(force.vocabulary.v1) and checked by the validator, but the live
strings change only with the LENGTH wiring: the values sit in the
Dispatch closure (rebuild + fingerprint) and in saved
class/path/foe-family strings, which need exact alias resolution
on load. No ID changes in any row; faction codes, list positions
and LOC005 stay put, only display values move.

| Old value | New value | Kind | Owner | Preserved |
| --- | --- | --- | --- | --- |
| Sorcerer | Dark Ritualist | class | SITH | SITH code, class position 3 of 8 |
| Sith Sorcerer | Sith Ritualist | class | SITH | SITH code, class position 5 of 8 |
| Dathomiri Magick | Dathomiri Ichor | path | NIGH | NIGH code, path position 1 of 3 |
| magick-twisted sentries | ichor-twisted sentries | foe family | LOC005 | LOC005, Body.altered binding |

Wording choices: Nightsister ichor is the established in-universe
term (site pool "Ichor pool", `ichor_synergy` gear tag, story-bank
ichor bow), so the path and the Dathomir foe family take ichor.
Sith classes take Ritualist, already live vocabulary (NIGH and
FORB Ritualist, seed ritualist roles); the bare legacy class
becomes Dark Ritualist rather than Ritualist so a class lock for
Ritualist does not silently gain SITH eligibility. Sith Alchemist
stays: Sith alchemy is in-universe vocabulary, not a magic term.
Witch/Witches stay for the same reason (Witches of Dathomir).

Alias contract for saved strings (fixture FV101–FV111): an exact,
case-sensitive old value in its owning field resolves to the new value; the new value
and every unrelated value resolve to themselves, so lowercase
free-text mentions are never rewritten. The validator also pins
the exact shipped magick/sorcerer occurrence counts per surface
(lib 3/2, Dispatch 3/2, NPC Compiler 2/4, Portrait Studio 1/2,
npc-original 1/2; 10 magick + 12 sorcerer total): a new occurrence
fails, and a drop fails as a stale record once the rename lands.
Historical docs, the gamesave mirror and workshop archives keep
the old spelling as provenance and are never edited. Sorcery,
witchcraft, mage, wizard and enchant* occur zero times in shipped
text; shipped magic/spell occurrences are negations and lint
patterns ("never magic"), not Force terminology.

## Recorded exceptions the validator checks (not waivers)

- Intel officers: `cornered`, `taken`, and `tracked` carry the
  placeholder `assigned hunter` in `assets/intel_cases.json`
  because the hunter is assigned per case (AEGI013/AEGI014), not
  fixed canon. Any other placeholder fails.
- Crate themes: the 15 `THEMES` item names in
  `tools/progression.py` resolve in no gear table today. The
  exact set is recorded in the validator; a new unresolved name
  fails, and a name that starts resolving makes its record stale.
  Whether crates should grant registered gear is a later decision.
- `tools/arc_roster.json` duplicates four seed rows for
  `tools/import_seed.py`; it must equal seed exactly, blanks
  included, or re-import reintroduces stale fields.

## Attribution
Use the [impression contract](impressions.md) for witnessed, reported, suspected, corroborated, challenged, conflicting, distrusted and withdrawn accounts. A report retains its status even when it influences behavior.
