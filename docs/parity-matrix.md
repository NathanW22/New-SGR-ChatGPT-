# Parity host matrix — 1.17 fixture (Batch 3)

> Stamp: last reviewed against main 1.16.0+33 (17b72f8), 2026-12-30.

ROADMAP 1.17 PARITY: same decisions and mechanical outcomes on both
hosts. Machine-readable matrix: `test/fixtures/parity_matrix.json`
(surfaces × features, measured pubspec/closure/command facts, validator
checked). This doc is the readable summary; the fixture is canonical.

Surfaces: folder host (`SGR.py` in the portable ZIP), Flutter Play on the
shared folder, Flutter sandbox/SQLite, Gate Dispatch HTML.

## Gaps flagged (recorded, not fixed here)

- **`assets/intel_cases.json` is not in `pubspec.yaml` assets.** Only
  `tools/intel.py` consumes it, so native Play cannot load intel cases.
  Bundle it or port the bank before claiming intel parity.
- **24 of 39 `lib/core` files sit outside the Dispatch closure**,
  including everything from 1.11–1.16. Dispatch divergence is structural,
  not a fingerprint problem: `GearTables.load` is never called there
  (loot falls back to signatures) and seed/intel are not embedded.
- **flags[] emission is absent on every surface**, and the folder surface
  actively rejects the key. Contract: `docs/narrator-contract.md`.
- **Narrator cards** reach the sandbox generation path and host context,
  but not the folder path or Dispatch.
- **Menu surface**: 13 `readCommands` exist in folder Play; `/menu`
  lists 8. QoL spec rows in `test/fixtures/polish_pack.json`.
- **Save projection**: unknown records are dropped from projections and
  `schema != 1` is hard-rejected on both folder hosts; the
  accept-and-preserve fixture is a 1.17/1.18 item. Record/ledger list:
  `docs/campaign-persistence.md`.
- Barks/dressing/minor actors (72/68/24 in `state_engine.json`) remain
  staged with zero live references on every surface.

## What parity means per feature

A matrix cell is `yes` only where the surface ships the feature today;
`partial`/`staged`/`spec` cells name the fixture carrying the contract so
the wiring PR has acceptance anchors. Batch 3 pool lifts (life goals,
contact pools, catalog paths, duties) touch Dispatch closure files
(`life.dart`, `contact_web.dart`, `npc_catalog.dart`, `routes.dart`), so
the Dispatch fingerprint must be refreshed by the game side at merge —
that rebuild is also the moment to decide how much of the closure gap
1.17 closes.
