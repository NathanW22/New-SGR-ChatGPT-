# Galaxy and Windows campaign clients

[Roadmap](../ROADMAP.md) · [Replay and transfer](parity-matrix.md) · [Render a layout](../skills/native-campaign.md)

## Private transfers in 1.24.0

Use [device exchange](device-exchange.md) for the app import and export controls, comparison rules and recovery. Both clients have platform picker source and a shared Dart validator. The file picker bridge is covered with simulated responses. Installation and platform qualification remain open.

## Local folders since 1.23.0

1. Close writers, finish UI edits, verify the portable save and keep a rollback archive. Create the parent directory first. From the extracted game run `python3 SGR.py device C:/SGR/campaigns/First` using a fresh destination. The command verifies a canonical data exchange, including any observed portrait assets. It leaves the source and its engine in place.
2. For Windows run `flutter run -d windows --dart-define=SGR_CAMPAIGN_LIBRARY=C:/SGR/campaigns`. For Android copy the staged folder into a writable app-local campaigns directory on the device using development tooling. Use that parent as SGR_CAMPAIGN_LIBRARY or the campaigns directory beside universe.sqlite shown in Local campaigns. Avoid linked paths. No executable core or credentials belong there.
3. In Local campaigns compare folder, name, clock, location and checkpoint with `python3 SGR.py resume`. Refresh after a transfer. Each open verifies the full checkpoint and UI digest. Review offline keeps the AI disconnected. Link a narrator separately to enable Play with linked AI. Back returns to the list and refreshes it. The selection never replaces the default campaign.
4. Keep the source paused during native play. To bring the full staged data back, copy the folder off the device, run `python3 SGR.py transfer Return.zip RETURNED_FOLDER` and `python3 SGR.py restore Return.zip FRESH_FOLDER`. Compare checkpoints and lineage before adopting either copy. Retain both branches on divergence. Never merge by modification time.

Manual staging remains available alongside the new picker flow. Conflicts require review. Automatic sync and signed builds remain future work. The 18 device fixtures exercise logical viewport sizes including reduced keyboard space. Hardware, IME events and deployment need separate qualification.

## Direct campaign route

This is a source milestone. Use a writable local copy of an unpacked, verified folder campaign. Run Flutter from the project root on a configured development host. Use an absolute gamesave directory visible **on the target device**. A desktop path is meaningful only to the desktop build.

```sh
flutter pub get
flutter run -d windows --dart-define=SGR_CAMPAIGN_DIR=C:/SGR/gamesave
flutter run -d DEVICE_ID --dart-define=SGR_CAMPAIGN_DIR=DEVICE_LOCAL_GAMESAVE_DIRECTORY
```

The default linked path is gamesave beside the application's universe.sqlite. Provision the device-local folder before launch. No system file picker or automatic account sync ships here. Back up a campaign before testing. Review linked save offline opens the folder without a narrator. Choose AI Linking & Configuration for play. A missing folder can lead to the separate SQLite sandbox in Play. Do not assume a sandbox contains the linked campaign.

The folder engine owns the save. Linked narrative turns still use the existing guarded writer. Mechanical actions, rewards, combat and travel requiring resolution stay with the campaign host. Use the in-game Save panel to inspect the checkpoint. Opening it never creates a new one. Read-only review also disables comm relay submission. The SQLite lab and browser Dispatch remain separate timelines.

## Target matrix

Use logical window dimensions and the system text scaler. Resizing the window must never select a suggestion, issue a provider request, spend time or discard the write-in. Fit the current pane before selecting columns.

| Target | Layout and input | Acceptance before distribution |
| --- | --- | --- |
| Samsung Galaxy phones | Portrait-first scrolling, compact portrait, whole shortcut labels, local sheets, six decisions and a seventh write-in | 320, 360, 390 and 412 widths, landscape, 200% text, software keyboard, Android back, TalkBack, gesture insets |
| Samsung Galaxy tablets | Centered portrait layout, independent dossier and scene in landscape, dialogs, touch and keyboard | 600 and 800 widths, 1280×800, split screen, rotate mid-draft, S Pen and DeX |
| Windows 11 Pro PC | Resizable desktop, bounded reading width, side-by-side status and scene, mouse, keyboard focus and local dialogs | Snap, 1280×720, 1440×900, high DPI across monitors, keyboard-only navigation and Narrator |

The two-pane boundary is 960 logical pixels wide with at least 420 available vertically. The status card moves above the story in a narrow window. Standard shortcut tiles use four columns with room, two when narrow, then one. Saved visibility preferences take precedence. The level, paths, detection and resource figures come directly from the snapshot. A missing or unverified portrait uses a neutral fallback. Never infer detection from a line of dialogue or use another person's portrait. The visibility and portrait rules apply equally to every character.

## Narrator contract

One selected model per session. OpenAI, Gemini's compatibility route, DeepSeek, OpenRouter, Ollama and LM Studio have editable Chat Completions endpoints. Anthropic uses Messages. Supply a compatible full endpoint for xAI, llama.cpp, vLLM or a custom deployment. An entry is a transport choice, not certification of a model or subscription. Choose the exact model ID and verify the destination. Session keys are cleared from the form on a destination change. Disconnect on Home. No automatic provider failover or account scraping.

Test connection explicitly sends a fixed readiness prompt and an operation marker. This can cost tokens. A successful reply verifies basic exchange only. It does not prove the model follows story rules. Consent to send an actual turn is separate. Keep narrator credentials out of saves, logs, screenshots and GitHub. Use HTTPS for all remote servers. Keyless loopback is only for same-device development where the platform permits it. A Galaxy device's loopback does not reach the PC. Do not open local model ports to the internet.

Engine → narrator uses the existing selected context in lib/core/campaign_play.dart. The provider can see relevant private scene guidance. The public UI receives filtered views. Narrator → engine returns prose, objective, unchanged location, six distinct choices and optional private flags, or requiresResolution. Never transmit the archive. Require an exact checkpoint before committing. Reject an invalid reply, stale snapshot or changed location. Preserve the write-in on failure. A provider switch never imports a provider's chat history.

## Next build gates

1. **Hardware qualification of import and portability.** Android document picker and Windows file picker stage a verified data-only transfer in application storage. Reject archive traversal, links, size overruns, unexpected executables and incompatible schemas. Verify with trusted installed code, show character, day, turn, location and digest, retain rollback, then activate. Never execute code from a save on a device. Round-trip folder → phone → tablet → Windows → folder with all six choices, portrait revisions, UI and ledger equal.
2. **Engine parity.** Complete the shared resolver or a paired host for mechanical actions. Tie every proposal to a checkpoint and action ID. Verify retries, cancellation, interruptions, recovery and two rapid taps produce at most one commit. Add one cross-device test each for equipment, NPC memory, a Gate, public events, and a returning contact. Replay the 1.23.0 generator fixtures after each migration.
3. **Local-first continuation.** Validate and persist every local turn first. Opt-in GitHub backup uses a separate private save destination, separate scoped authorization and an outbox of validated snapshots. Sync only after checking campaign ID, last shared ancestor, schema, digest and remote revision. Fast-forward only from a known parent. Preserve diverging branches and show a checkpoint comparison. Never merge narrative ledgers line by line or select a winner by timestamp. Fail offline without blocking play. Rehearse revoked access, interrupted uploads, stale devices and restore from backup. No automatic uploads in this patch.
4. **Provider qualification.** Pair a PC narrator over an authenticated channel. Add optional discovery with explicit confirmation, device credential storage, cost controls and redacted diagnostics. Test each adapter with a valid scene, invalid choices, a refusal, flags, a timeout, an interrupted connection and a stale receipt. A failed request cannot commit. No live service qualification is claimed by the local transport tests.
5. **Distribution.** Provision Android signing and a Windows build runner, finalize package identities and minimum versions, build a signed APK/AAB and a Windows x64 package. Test install, upgrade, uninstall recovery and rollback on real Samsung hardware and Windows 11 Pro. Publish device, OS, build digest and results before claiming support. Debug signing is unsuitable for distribution.

## Reproducible checks

Run `flutter test test/native_deck_test.dart test/narrator_transport_test.dart test/campaign_folder_test.dart`. The first group exercises synthetic logical sizes and local navigation. The transport checks run against loopback with artificial replies. The final group reopens a committed scene. These checks cannot establish hardware compatibility or a successful live API login.
