# Error-message catalogue (Batch 3)

> Stamp: last reviewed against main 1.23.0+46 (9fa5cbe), 2026-12-31.

Host-AI workflow treats error strings as recovery instructions, so a bare
`Invalid X` is a dead end: it names neither the fix nor whether a turn was
spent. Measured on current main: **755 require/throw sites, 711 unique
messages, 308 under 25 characters** (the 1.14 scan counted 449 / 241 / 36
actionable by its method; growth is 1.15/1.16 host code).

Machine-readable catalogue: `test/fixtures/error_catalogue.json` — every
unique message, its sites, a category (`save_integrity`, `concurrency`,
`resources`, `input`, `validation`, `state`), and an actionable rewrite
that names what failed and the next step. The validator extracts every
`require(...)`/`throw` literal from `tools/*.py` and `lib/**/*.dart` and
fails if a message has no catalogue row or a row lacks an action, so new
errors must arrive with their recovery text.

## Rules for new messages

1. Name the record/field/value that failed, not just the subsystem.
2. Name the next action: supply, reload, restore, resolve, choose cheaper.
3. Say whether a turn was spent when the player could wonder.
4. Never instruct hand-editing `campaign_state.json`; recovery goes
   through restore, `repair-projections`, or a reviewed proposal.
5. Keep the original short string as the catalogue key when applying a
   rewrite in code, so logs stay searchable across versions.

## Applied vs mapped

Muse-owned tooling messages were already actionable or are rewritten in
place in this batch. Game-code strings (Dart surfaces and host mechanics)
are **mapped, not rewritten**: applying 665 rewrites inside ChatGPT-owned
code is a wiring pass for the game side, and several strings are matched
by tests/receipts. Curated rewrites for the highest-traffic failures
(`Unknown menu`, `Invalid opening`, `Unknown record`, checksum, stale
revision, lock, insufficient credits, flight ledger) are in the fixture
and quoted in `docs/narrator-contract.md` / QoL spec where they surface
to the player.
