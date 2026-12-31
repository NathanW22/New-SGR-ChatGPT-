# Device exchange · version 1

Workshop device-exchange-1240 stores the exact authoring script, fixture, engine, adapters, native source and checks. Use synthetic saves only for reproduction. Never archive a private device file or provider credential.

## Contract

lib/core/device_exchange.dart owns SGR-SAVE/1. The ASCII magic and each frame header end with LF. A header carries an allowlisted name, one space and a canonical positive decimal byte length. The next bytes are the payload. A 32-byte SHA-256 trailer covers the preceding bytes. Export sorts paths. Reject unknown entries, repeats, truncated frames, oversize data or mismatched seals. Materialize into a private empty staging directory only. Validate receipts against the exact character ID, checked layout, artwork and history. Compare again after confirmation. No executable entry is allowed.

The exchange host returns status and checkpoint summaries only. The narrator sees no transfer envelope. The local screen uses a temporary comparison receipt. Example: a turn committed from a matching departure snapshot is accepted, two different moves from that departure produce hold, and replaying a snapshot already present produces unchanged. Read the [player guide](../docs/device-exchange.md) for recovery. Retain staging compatibility with manual folders and use a separate format version for breaking changes.

## Reproduce from source

```sh
flutter pub get
python3 skills/exchange_cases_124.py --verify
python3 tools/build_host.py
flutter test test/device_exchange_test.dart test/exchange_picker_test.dart
python3 -m unittest discover -s tools -p test_device_exchange.py
python3 tools/cross_reference.py
```

Build the portable executable on Linux x64 with the pinned SDK. Generate the 12 D-020 cases with the same authoring script without --verify. The fixture never controls play. Test the Android and Windows dialogs on their own build hosts before claiming device support. Preserve the current checkpoint, protected layout, art and all previous game records across review, dismissal, retry and failure.
