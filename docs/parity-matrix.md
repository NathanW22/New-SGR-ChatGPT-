# Parity host matrix — 1.17 fixture (Batch 3)

> Stamp: last reviewed against main 1.24.0+47 (57d63e5), 2026-12-31.

ROADMAP 1.17 PARITY: same decisions and mechanical outcomes on both
hosts. Machine-readable matrix: `test/fixtures/parity_matrix.json`
(surfaces × features, measured pubspec/closure/command facts, validator
checked). This doc is the readable summary; the fixture is canonical.

Surfaces: folder host (`SGR.py` in the portable ZIP), Flutter Play on the
shared folder, Flutter sandbox/SQLite, Gate Dispatch HTML.

## Verified folder exchange in 1.18.0

From the extracted root, request one panel or omit its name to inspect all five.

```sh
python3 -B SGR.py views history
python3 -B SGR.py transfer ../campaign-copy.zip
python3 -B SGR.py restore ../campaign-copy.zip ../fresh-campaign
```

Close the writer and finish UI edits first. Keep the exchange private. It contains full campaign facts including secrets, the ledger, interface and artwork. The receiving release verifies a canonical re-export and compares the scene, six choices, layout revision and checkpoint with linked Play before publishing the new folder. Point linked Play at that folder. To export changes back from linked Play, use `python3 -B SGR.py transfer ../from-linked.zip ../fresh-campaign` and restore to another unused folder. If interrupted, leave the source intact and retry into an unused destination. A repeated import to an existing path is refused. The launcher continues to use its original campaign.

For a new chat always use `python3 -B SGR.py pack ../complete-game.zip`. A snapshot exchange omits engine installation and cannot launch on its own. Use trusted saves from the matching release. Integrity checks detect corruption, they do not authenticate authors.

`tools/test_parity.py` exercises 10 cases in both directions, with two export/import cycles per case, a real linked scene commit, repeated decisions and torn archives. It compares the entire committed ledger, UI bytes, resume and five views. The folder hosts share read projections. Linked Play still delegates mechanical decisions to the campaign host. SQLite and standalone browser sessions are outside this transfer contract.

## Other host differences

- **`assets/intel_cases.json` is not in `pubspec.yaml` assets.** Only
  `tools/intel.py` consumes it, so native Play cannot load intel cases.
  Bundle it or port the bank before claiming intel parity.
- **28 of 46 `lib/core` files sit outside the Dispatch closure**,
  including everything from 1.11–1.16. Dispatch divergence is structural,
  not a fingerprint problem: `GearTables.load` is never called there
  (loot falls back to signatures) and seed/intel are not embedded.
- Final scenes support private flags on the portable, linked and sandbox paths. Dispatch has no narrator endpoint.
- **Narrator cards** reach the sandbox generation path and host context,
  but not the folder path or Dispatch.
- **Menu surface**. Folder Play lists every other read command after the saved layout order. Portable views cover five panels.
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

## 1.20.0
The campaign host resolves testimony and transport. Linked play reads the recorded stance and basis in the private actor brief. Unattributed masked reports and raw account rows stay out of this projection. Read-only inspection and the isolated porter exercise spend no campaign time.

## 1.20.1

Portable and native gear commands call the same Python implementation. Compare --options, a three-item seeded draw and a restricted reference search. The gear browser remains separate from the 1.22.1 linked UI. Saved inventory stays unchanged.

## Trait framework · 1.20.2

Portable trait projections read existing records. Native character stats, choices and costs stay unchanged. As of 1.20.3 the file campaign resolver settles eligible intervention minutes. Linked clients must use that same checkpoint and request. Standalone native and offline exercises cannot issue a discounted receipt. See [the 1.21 plan](traits.md).

## Returning contacts

Portable spotlight and the linked director share the engine-verified entry turn. Both withhold travel from public options. Replay coverage lives in tools/test_reunions.py. Dispatch and the standalone sandbox do not resolve campaign travel.
