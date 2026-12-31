# Shared campaign folders · SGR 1.17.0

Use [faction contracts](factions.md) for public sponsorship, fees, influence and desk transactions.

Use [advancement](progression.md) for mechanical resolutions and separate no-turn management proposals.

Use [social memory](social.md) to include witnessed events, promises, reports and goals in the same gameplay transaction.

See [living world](living-world.md) for timed changes, the read-only preview command and the private world_sim record.


Use the same extracted campaign directory for a file-enabled chat and Flutter Play. Only one host should write at a time. No cloud account or background synchronization is provided.

## Start or resume

A player who supplies an existing campaign should resume the saved decision. Keep every campaign in its own directory. Load the complete game ZIP using [the startup guide](start-here.md).

From a trusted extracted SGR release, use Python 3.11 or later. These commands run from the release root, or from the installed SGR-Core directory.

```sh
python3 tools/campaign_handoff.py --save /path/gamesave resume
python3 tools/campaign_save.py --save /path/gamesave load
python3 tools/ui_edit.py --save /path/gamesave status
```

Resume reads a compact card. Load the full, private snapshot before adjudication. Read the saved UI layout before rendering. Do not show private records. Resume uses committed scene prose, then the latest visible recorded event, then the saved location. It presents up to six existing suggestions. A legacy surplus stays on disk. Preserve a seventh custom action when enabled. If the current save is unavailable, request that save. Never initialize a missing campaign from chat history.

For an isolated adventure run `python3 tools/demo_campaign.py /new/path/gamesave`. The destination must be new. Use [the Night Freight host notes](night-freight-host.md) only with this demo.

## Flutter Play

After `flutter pub get`, point the build at the extracted directory on the device running the app.

```sh
flutter run --dart-define=SGR_CAMPAIGN_DIR=/absolute/path/gamesave
```

Alternatively place a folder named `gamesave` next to the app's `universe.sqlite`. Use AI Linking & Configuration, then Play / Continue. A selected folder with an invalid snapshot stops Play until repaired. When neither folder is selected the existing SQLite flow remains available. Gate Dispatch and browser storage keep their own timelines.

The folder route supports same-location narrative decisions. It writes the new prose, objective, six suggestions, exact player action and next turn to the shared snapshot. It leaves elapsed world time and mechanics unchanged. It respects saved header and status field selection, numbering and write-in visibility. It does not reproduce all chat artwork or charts. Use `/menu`, `/character`, `/inventory`, `/missions`, `/contacts`, `/intel`, `/galaxy`, `/history` or `/save` as read-only input. `/editui` and `update game` remain file-host operations. Active Gates, pending actions, moves requiring mechanical resolution, new NPCs and travel require the file-enabled host. Reopen Play after another host commits. No automatic conversion into the native SQLite database takes place.

The linked narrator receives scene text, time, basic PC status, selected visible information, recent public events and the player action. Use a trusted endpoint. It cannot directly overwrite campaign fields. Verify narrative claims against the saved record.

## What is in a save (10 RECORDS + 6 ledgers)

The checksummed `campaign_state.json` snapshot (`schema: 1`, revision,
action ledger, sha256) is authoritative. Its `records` map carries ten
campaign records plus six engine ledgers; the same names project to
`<name>.json` files beside the snapshot. Projections are copies — the
snapshot wins any disagreement.

| Kind | Names |
|---|---|
| RECORDS (proposal-editable) | `character`, `inventory`, `npcs`, `missions`, `intelligence`, `history`, `clock_state`, `context_pack`, `gate_run`, `save_metadata` |
| Ledgers (engine-rebuilt, not proposal-editable) | `appearance`, `world_sim`, `social`, `progression`, `factions`, `flight` |

Semantics that look contradictory until stated once:

- **Unknown fields inside a record are preserved** across commits, so
  newer state survives older hosts. **Unknown records are rejected**
  (`Unknown record`): a proposal may only replace the ten RECORDS;
  ledger changes go through their management/decision/flight proposals.
- **Unknown records in a snapshot are dropped from projections** (only
  the 10+6 names project). They remain in the snapshot until a commit
  rebuilds it — accept-and-preserve is a 1.17/1.18 parity item, recorded
  in `test/fixtures/parity_matrix.json`.
- **`schema != 1` is hard-rejected** by both folder hosts. There is no
  second delta-proposal format: proposals are complete replacement
  objects for changed records, exactly as below.
- `campaign_previous.json` retains the prior snapshot; a checksum failure
  means restore, never hand-edit.

## Commit from chat

For a legacy folder containing ten complete campaign records and no snapshot, run `python3 tools/campaign_save.py --save PATH init` once. The checksummed `campaign_state.json` is authoritative. The JSON records outside it are projections. Preserve unknown fields. A checksum catches corruption but cannot authenticate the writer.

Resolve the chosen action with installed rules and generators. Write a proposal with a stable unique `action_id`, loaded `expected_revision`, and `records` containing complete replacement objects for changed records. Advance both clocks exactly one turn. Append the action and outcome to `history.events` under the same action ID. Save the new `context_pack.prose`, objective, six distinct choices, pending actions and consequential facts. Mark nonpublic events with `private: true` or `visibility: "hidden"`. Use [the appearance ledger](living-identity.md) for confirmed physical changes. Never advance a turn for a menu or maintenance request.

```sh
python3 tools/campaign_save.py --save /path/gamesave commit --proposal /path/turn.json
python3 tools/campaign_handoff.py --save /path/gamesave resume
```

Verify the committed revision before presenting results. Exact retries do not spend another turn. A different payload for a reused action ID is rejected. Stop on a checksum error or stale revision. The atomic snapshot replacement is the commit point. If projection writes fail, inspect the snapshot first. Use `repair-projections` with the campaign_save tool after resolving pending writes. A leftover `.campaign-write.lock` is a directory for Python or a file for Dart. Never remove a live lock. The prior snapshot is retained as `campaign_previous.json`.

## Hand off to a new chat or device

```sh
python3 tools/campaign_handoff.py --save /path/gamesave export --output /path/new-save.zip
dart tools/campaign_check.dart /path/gamesave
```

The export command uses the matching installed core and builds a single game ZIP with the current campaign, UI, regenerated exports and archived assets. Resolve pending UI edits before exporting. Internal snapshots are temporary. Keep independent backups of unrelated files. Verify the finished ZIP in a new folder using SGR.py verify and SGR.py resume.


