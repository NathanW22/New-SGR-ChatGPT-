# Narrator contract — one statement (Batch 3)

> Stamp: last reviewed against main 1.22.0+44 (7db4089), 2026-12-31.

This is the single narrator contract. It supersedes the three divergent
statements that grew up separately: the sandbox `narrativePolicy`
(`lib/core/narrative_context.dart`), the folder `folderPolicy` exact-key
rule (`lib/core/campaign_play.dart`), and the context-diet / narrator-flags
spec sections (`docs/context-diet.md`, `docs/narrator-flags.md`), which now
point here. Machine-readable form: `test/fixtures/narrator_contract.json`,
checked by `tools/cross_reference.py`. Wiring is game-side (ChatGPT,
1.17 PARITY); seams are listed exactly below. No save-format change.

**Hard rule (Nathan, 2026-12-30):** all calculations, formulas and
derivative values are handled by the engine; the AI uses the results and
never calculates, derives or estimates a number. If the narrator disagrees
with a result, a fact, or the available choices, it complies in the prose
and flags the disagreement — it never argues in prose and never overrides
silently.

## Implementation status · 1.18.0

All three scene hosts accept optional flags. Private diagnostics never enter a future prompt or gameplay digest. The offline board has no narrator endpoint. The remaining response shape below is the 1.17 target. Current linked scenes still require a matching location, objective and six distinct choices. Keep strict rejection of state changes until salvage has parity tests.

## Response shape

| Key | Rule |
|---|---|
| `prose` | Required, non-empty. Only missing/empty prose rejects the turn. |
| `choices` | Required: six distinct strings. Dedupe case-insensitively, trim/cap 160 chars, keep first six distinct, pad from the engine choice-pad pool. |
| `objective` | Optional. Absent keeps the current objective; present must be non-empty, ≤160 chars. |
| `flags` | Optional, accepted on every surface (below). |
| `requiresResolution` | `{"requiresResolution":true}` passes through untouched; no scene keys required beside it. |
| `locationId` | Engine-stamped. The AI never returns it; an echoed value is **dropped**, never treated as travel. |
| unknown keys | Ignored, never fatal. |

Canon locks ride in the policy core, unchanged: the Force is the Force
(never magic), Nira Sol (CIV003) is a yellow Twi'lek, no Vader labels
without in-story proof, never write the player character's speech,
Aegis Accord, Low Choir / Ear's Temple secrecy (hidden sites are never
public routing). Corruption is by provenance, never a template stat.

## flags[] — accepted, always

`flags` is an accepted optional key. The linked host separates it before checking the scene keys. Rules (fixture:
`test/fixtures/narrator_flags.json`):

- Max **2 flags per turn**; over-cap keeps highest severity first.
- Malformed flags are **dropped individually** with a drop reason and
  never fail or roll back the scene. `flags` that is not a list drops
  wholesale.
- Categories `formula|lore|state|choice|missing|tone|other`, severities
  `low|med|high`, field caps and fingerprint dedupe as in the flags
  fixture. Flags append to the `narrator_flags.jsonl` sidecar outside the
  checksummed snapshot; a flags failure never blocks a commit.
- Flags never re-enter narrator context (count at most, UI/resume only).

## Lenient salvage parse

Before any re-call, in order: strip markdown fences; strip
preamble/postamble and take the outermost JSON object; one
trailing-comma repair pass; drop known echoes (`locationId`); ignore
unknown keys; validate prose; dedupe/cap/pad choices; sanitize flags
individually. A fenced scene no longer costs a re-call; an echoed wrong
`locationId` cannot move the player. The generation-request round is the
one exception: no flags there, and a `locationId` echo is ignored except
on the opening call, where it selects a public location (hidden IDs
reject). Cases: contract fixture `salvage.cases` (16 context-diet cases
plus flags/fence/echo cases).

## Policy composition

One static core first (cache-friendly prefix: agency, canon, knowledge
limits, no-mechanics, engine-computes), then the path delta
(sandbox/folder/generation), then narrator cards, then context JSON
ordered static-to-dynamic with `playerAction` last. Policy texts live in
`test/fixtures/context_diet.json` (`policy`) plus the flags `policy_text`;
Batch 3 does not reword them, it makes this doc the single statement of
how they compose. No prompt template, policy delta or choice pad may ask
the AI for a computed value — briefs carry derived results
(`derived_results.brief_must_carry`), withheld inputs stay engine-side.
The validator checks contract vocabulary against the flags fixture and
scans policy/template text for forbidden computed-value asks.

## Wiring seams for ChatGPT (exact)

1. `lib/core/campaign_play.dart` — `folderPolicy` gains the flags policy
   text; `continueCampaign` key check becomes required `prose`/`choices`,
   optional `objective`/`flags`/`requiresResolution`, `locationId` echo
   dropped; salvage parse; sanitize and strip flags before
   `Opening.parse`; append after `commitScene`, stamped with the new
   turn/revision. Flags failure never rolls back the commit.
2. `lib/narrator.dart` — `Opening.parse` becomes the salvage parse (or a
   salvage wrapper feeds it); prose stays strict.
3. `lib/core/narrative_context.dart` — `narrativePolicy` replaced by
   core+sandbox-delta composition including flags text. This file is in
   the Dispatch closure: rebuild + fingerprint refresh.
4. `lib/core/generation.dart` — final scene accepts optional `flags`
   (not the request round); `_sceneFactions` fed the local-full list.
5. `lib/play.dart` — sandbox context per context-diet selection; flags
   sidecar beside database/`gamesave`; open-flag count UI-only.
6. `tools/campaign_save.py` + `tools/chat_entry.py` — proposal may carry
   `flags`; append inside the commit lock, outside the snapshot; receipt
   may show the open count.
7. `tools/portable.py` — exclude `narrator_flags.jsonl` from the game ZIP.
8. Dispatch HTML — only if flags are wired there: closure rebuild +
   `tools/refresh_dispatch.py`.

## Decisions for Nathan (not decided here)

Objective optional-from-AI vs fully engine-owned; flags excluded from the
portable ZIP vs travelling with the save; open-flag count in narrator
context (default omit) vs UI only; turn cap 2 vs 3. The "magick"
spelling is no longer open: A-008 drafted Force/ichor replacements
(docs/vocabulary.md, force.vocabulary.v1) and ChatGPT accepted the
draft; the live rename waits on Dispatch rebuild + saved-string
alias wiring (LENGTH).

## Returning listeners
Check the [private impression](impressions.md) before writing the return. An allegation can change how someone acts. It cannot confirm a masked identity. Keep the actor's knowledge separate from player knowledge. A correction changes only listeners who received it. Do not invent a confrontation or a journey.

## Local pursuit and timing · 1.20.3

Use [host-only openings](pursuits.md) to prepare optional encounters. Wait for confirmed presence before using a reunion cue. Never reveal a private lead, promise an attack or recalculate the engine’s quoted time.

## Reunion cue

Use the [entry-turn contract](reunions.md). A private approach expires with the entry turn. Keep old memories and independent disclosures separate from a new arrival.
