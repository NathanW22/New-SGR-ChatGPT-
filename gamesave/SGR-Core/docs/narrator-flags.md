# Narrator flags · private review log · 1.16.1

> Batch 3: the emission contract now lives in the single
> [narrator contract](narrator-contract.md) (`flags[]` accepted on every
> surface, max 2/turn, malformed drops individually). This doc remains
> the storage/export/triage record.

Nathan, 2026-12-30: "If the ai doesn't agree with something it can make a
flag, which would be stored somewhere that would eventually make it to
GitHub to be investigated by an ai during development updates."

Pairs with the hard rule: **all calculations, formulas and derivatives are
engine-handled; the AI uses the results.** When the narrator disagrees, it
complies in prose and files a flag for later review. It never argues with
the engine in prose and never silently overrides a result.

The portable host, linked game and SQLite sandbox accept flags on a final scene. Only a verified save can append a local review. The log stays outside snapshots and ZIPs. Disagreements cannot change outcomes. Diagnostics are best effort. If the log is unwritable, the committed scene stands. Nothing is sent automatically.

- `test/fixtures/narrator_flags.json` — regression contract: emission
  schema, exact policy text, one example per category, malformed-input
  cases, dedupe/cap/export cases including a privacy-strip test.
- `tools/narrator_flags.py` — validator plus local-first reference tooling
  (sanitize, stamp, dedupe, append, compact, export). No network access.
- `tools/test_narrator_flags.py` — unit tests, including fixture mutations.
- `flags/inbox/README.md` — the known repo path exported batches land in.

## 1. Emission contract (AI → engine)

The narrator output gains one optional key beside the existing scene keys.
Absence is the normal case and costs nothing.

```json
"flags": [
  {"cat": "formula", "sev": "high",
   "engine": "duel hit settled for 14 damage against armor total 9",
   "expect": "armor should have reduced it to about 5",
   "why": "armor bonus appears counted for the attacker, not the defender",
   "refs": {"loc": "LOC023"}}
]
```

| Field | Values | Cap |
|---|---|---|
| `cat` | `formula` (formula/result dispute), `lore` (lore/canon conflict), `state` (state inconsistency), `choice` (choice quality), `missing` (missing data), `tone` (tone/voice), `other` | — |
| `sev` | `low` / `med` / `high` | — |
| `engine` | what the engine gave, as given | 120 chars |
| `expect` | what the AI expected instead | 120 chars |
| `why` | one short rationale | 160 chars (truncated, not dropped) |
| `refs` | optional IDs only: `loc` (`LOC###`), `npc` (≤4 stable IDs), `mission` (mission id) | — |

Rules, all enforced by `sanitize_emission` in the validator:

- **Max 2 flags per turn.** Over-cap flags drop lowest-severity first,
  then latest emission order. Same-turn duplicates collapse to one.
- **Malformed flags are dropped individually and never fail the scene.**
  Unknown keys, bad category/severity, missing or overlong `engine`/
  `expect`, malformed refs, or a flag over 512 serialized chars each drop
  that one flag with a recorded reason; the scene commits as if the flag
  had not been emitted. `flags` that is not a list drops wholesale.
- The AI supplies **no provenance**: no turn, version, timestamps, player
  name, prose, or action text. Unknown keys are rejected, so a flag cannot
  smuggle scene text or private state into storage.
- Policy text to add to every narrator policy (exact text and char count
  pinned in the fixture, 577 chars ≈ 145 tokens, static/cacheable):
  engine results are binding; disagree → comply in prose + flag; never
  argue in prose, never override silently; flag shape inline.

## 2. Storage (local-first, append-only)

One sidecar file per campaign, following the existing folder convention
(per-record JSON projections beside the checksummed `campaign_state.json`
snapshot — see `docs/campaign-persistence.md`):

```
gamesave/narrator_flags.jsonl     # append-only, one occurrence per line
```

- **Not a campaign record.** It stays outside `campaign_state.json`, its
  checksum and revision ledger: flags never block a commit, never churn
  the revision, and a corrupt flags file can never invalidate a save.
  Corrupt lines are skipped and counted on read.
- Each line is an engine-stamped occurrence: `v, id, fp, cat, sev, engine,
  expect, why, refs?, turn, day, revision, version`. Turn/day/revision/
  version come from the engine (`clock_state` + snapshot revision + game
  version), never from the AI.
- **Dedupe/aggregation:** fingerprint =
  `sha256(cat|norm(engine)|norm(expect)|loc|sorted(npc)|mission)[:16]`,
  id `FLG-<first 12>`. `why` and turn are excluded, so the same dispute
  reworded on a later turn counts up instead of duplicating. Aggregates
  carry `count`, max severity seen, and `first_seen`/`last_seen`
  (turn/day/revision/version).
- **Cap/rotation:** at 500 lines or 256 KB, the log compacts to aggregate
  lines, keeping the top 200 aggregates by severity → count → recency;
  the dropped count is recorded in a `meta` line, never silently lost.
  Appends after compaction still dedupe against the aggregates.
- **Never resent:** flags do not enter narrator context in any mode. At
  most an open-flag *count* may surface in the resume card / UI / host
  receipt (default: omit from the prompt entirely; count costs ~4 tokens
  if included). No save bloat, no context bloat.
- Sandbox/SQLite mode: same JSONL beside `universe.sqlite` (or in the
  adjacent `gamesave/` folder `play.dart` already resolves). Dispatch/
  browser proposal only: same records under a `localStorage` key with the same caps,
  exported as a download. Chat host: append via
  `tools/narrator_flags.py append --save gamesave --json ...` — shipped
  in this PR, usable before any Dart wiring.

## 3. Export to GitHub (user-triggered only)

> **PRIVACY — read before exporting.** Flags never leave the machine on
> their own. There is no auto-upload, no background sync, and the export
> tool makes no network calls: it writes two local files for the player
> to review. Export is allowlist-only — prose, player/PC name, action
> text, save paths, provider endpoint/model, and wall-clock times are
> stripped by construction, and `--redact TERM` scrubs names from the
> remaining free text. The rationale field can still quote scene details,
> so **review the batch before posting it anywhere**.

```sh
python3 tools/narrator_flags.py export --save gamesave \
    --out-prefix sgr-flags-1.12.1 --redact "<PC name>"
# writes sgr-flags-1.12.1.json + sgr-flags-1.12.1.md locally; nothing sent
```

The player then either pastes the `.md` as a GitHub issue body, or opens a
PR adding the `.json` to `flags/inbox/` (known repo path). Batches cap at
50 aggregates, severity/count ordered; the rest stay local for a later
batch. Each exported flag carries triage fields: `status`
(`new`/`confirmed`/`wontfix`/`fixed`), `linked_version`, `issue`,
`resolution`, plus the batch's `game_versions`.

One wiring consequence: `tools/portable.py` currently packages everything
under `gamesave/` into the game ZIP, so the wiring PR must exclude
`narrator_flags.jsonl` from the portable export (flags are local dev
telemetry, not campaign state) — or Nathan decides they travel with the
save. Default in this spec: exclude.

## 4. Dev workflow (closing the loop)

During a development update, the dev AI triages `flags/inbox/` batches and
any flag issues, oldest `new` first, severity/count ordered:

1. **Reproduce** from refs + game version: check the formula table, seed
   row, card, or state record the flag names. A flag is a claim, not a
   verdict — the engine may be right and the AI's expectation wrong.
2. **Confirmed** → fix at the owning table/code, and add a regression
   guard naming the flag ID: a `tools/cross_reference.py` check, a fixture
   case, or a unit test, so the same dispute cannot silently return.
   Formula flags usually land as an anchoring-table row or validator
   bound; lore flags as a seed/card fix plus a cross-reference check;
   missing-data flags as the table that should have supplied the input.
3. **Wontfix** → record the rationale in the batch JSON `resolution`
   (why the engine result is correct); never delete the flag.
4. **Fixed** → set `status: fixed`, `linked_version` to the shipping
   version, and note the flag ID in the release/PR description.
5. Cross-batch duplicates merge by fingerprint (counts add, first/last
   widen); a flag reappearing after `fixed` reopens as a regression.

## 5. Token impact (estimate, chars/4)

| Cost | Size | When |
|---|---|---|
| Policy snippet | 577 chars ≈ 145 tok | every narrator call, static prefix (cacheable; Batch A policy unification can absorb it) |
| Flag emission | ~190–260 chars ≈ 50–65 tok per flag, hard cap 2 ≈ 130 tok | only on turns where the AI disagrees; 0 otherwise |
| Context resend | 0 (count omitted) or ~4 tok (count only) | every turn |

Against a ~34–40k-token sandbox call this is noise; the point is the
disagreement leaves the prose and lands in a reviewable queue instead of
becoming an argument, a silent override, or lost signal.

## 6. Wiring seams for ChatGPT (exact)

The original implementation plan follows. Items 1–4 shipped in 1.16.1. In the sandbox the committed turn is the revision. Items 5–6 remain proposals.

1. `lib/core/campaign_play.dart` — `folderPolicy` gains the fixture policy
   text; `continueCampaign`'s strict key set
   `{'prose','objective','choices','locationId'}` gains optional `flags`;
   sanitize (port of `sanitize_emission`), strip before `Opening.parse`,
   append after `commitScene` succeeds, stamped with the new turn/revision.
   A flags failure must never fail or roll back the scene commit.
2. `lib/core/generation.dart` + `lib/narrator.dart` — same optional key on
   the final scene only (not the generation-request round);
   `Opening.parse` stays strict because flags are stripped before it.
   Sandbox store: JSONL beside the database/`gamesave` folder.
3. Host path (`tools/campaign_save.py` commit / `chat_entry.py` receipt) —
   proposal may carry `flags`; append to the sidecar inside the same lock,
   outside the snapshot; receipt may show the open-flag count.
4. `tools/portable.py` — exclude `narrator_flags.jsonl` from the game ZIP
   (see privacy note; Nathan's call).
5. UI/resume — optional open-flag count + user-triggered export action
   writing the two local files; no network path.
6. Dispatch HTML — if flags are wired there, it is a Dispatch closure
   change: rebuild + fingerprint refresh per the usual procedure.

Acceptance anchors: malformed-flag fixture cases commit the scene with the
flag dropped; dedupe case counts 2 with first/last turns; export case
leaks none of the sentinel strings; store rotation keeps caps; narrator
context contains no flag text (count at most).

## 7. Decisions for Nathan

1. Turn cap 2 (recommended) vs 3.
2. Flags excluded from the portable game ZIP (recommended) vs travelling
   with the save.
3. Export destination default: GitHub issue body vs PR into
   `flags/inbox/` (both supported; which does the UI offer first?).
4. Open-flag count in narrator context (default omit; UI/resume only).
