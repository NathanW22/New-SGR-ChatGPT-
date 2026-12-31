# SGR 1.18.0 · Campaign continuity

Use these steps on a trusted extracted game with writers closed. Maintenance never spends a turn. Keep a separate copy of the source until the recovered game has reopened at the correct decision.

## Inspect the current campaign

```sh
python3 -B SGR.py doctor
```

The report names the checkpoint, revision, turn, UI revision and any missing, unreadable or stale projection. It never prints a contact sheet. A healthy campaign also passes the linked scene comparison. A repairable campaign has a validated authoritative snapshot and at least one damaged secondary record. The doctor leaves those files alone. Use `verify` on a fresh extraction to compare every packaged byte, and `doctor` after play when the campaign has legitimately changed.

## Rebuild into a new complete game

```sh
python3 -B SGR.py recover ../SGR-recovered.zip
```

The engine reads the verified ledger, reconstructs derived JSON in a temporary folder, checks both hosts, re-exports the campaign views and verifies the archive before publishing it to an unused path. The complete game includes the installed engine, UI, generation archive and personal exports. Keep it private. Extract the result into a new directory. Run `python3 -B SGR.py verify`, then `python3 -B SGR.py resume`. Confirm that the checkpoint matches the doctor report. Continue from one copy.

Stop on a failed snapshot checksum, an active writer, pending flush or UI edit. Finish pending work in its originating session. Never remove an unexplained lock or silently revert to a previous turn. For a missing or invalid snapshot, use a verified backup and disclose its checkpoint before resuming. Chat recollections, loose JSON, old exports and the previous snapshot cannot prove a later action committed.

## Interrupted update or rollback

The external updater writes an exclusive recovery receipt beside the save before either directory moves. It stores a bounded backup name and fingerprints of the old and intended trees. Keep it with its original folders. Close all game and update processes first. A recovery command must run from the trusted external release, outside the affected save.

```sh
python3 -B tools/update_game.py --save /path/to/gamesave --recover-switch --check
python3 -B tools/update_game.py --save /path/to/gamesave --recover-switch
```

Preview checks the exact paths and hashes without writing. If the original folder is missing, restore only the recorded, unchanged backup. If either complete tree is already present, confirm its fingerprint and clear the receipt. Divergent files, invalid paths, pending writes or missing proofs stop recovery. Never choose by modification time. Rerun normal update checks after restoring the original. The receipt covers a process interruption around the rename. Keep independent backups for media loss and filesystem failure.

## Developer evidence

- Run `python3 -B tools/continuity_trial.py --seed 118 --actors 500 --days 365`. Two synthetic runs use the same seed, a locked operation, 13 committed actions and the same NPC schedules. The second performs three canonical transfers, compares full snapshots and UI, and repeats the submitted action after reopening. Compare final checkpoint hashes. This simulates elapsed days in intervals, not one player decision per day.
- Run `python3 -B -m unittest discover -s tools -p test_recovery.py`. RF001–RF012 exercise all fault and boundary pairs. Missing or stale projections are repairable through staging. A writer or corrupt snapshot always blocks publication. Any final change aborts. Other cases include interrupted directory moves, a ship encounter with paid crew and an investigation with custody already established.
- Run `flutter test test/rebuild_test.dart` for paired seeds across all story cases, merchant effects, contact availability, nomination and joining. The test respects working hours. Offline nomination promotes a background actor into a recurring contact. It grants no faction rank.
- Run `dart tools/soak.dart` for the separate offline economy. SQLite, the browser timeline and folder campaigns retain their existing boundaries. A binary archive can reproduce committed state and seeded draws. Improvised prose and external artwork can vary.
