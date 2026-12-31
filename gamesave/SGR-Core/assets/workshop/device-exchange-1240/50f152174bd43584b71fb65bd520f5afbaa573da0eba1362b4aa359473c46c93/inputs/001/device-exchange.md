# SGR 1.24.0 · Take a campaign to another device

Use **Local campaigns → Import campaign** in the Flutter client. The native integrations are source builds pending physical qualification. A .sgrsave contains private story records and any verified portrait cache. It has no encryption. Use a private location and only exchange files you trust. Keep the complete game ZIP as your rollback copy.

## Start on the portable host

Finish pending layout edits. Close other writers. From the extracted campaign directory run the following commands.

```sh
python3 SGR.py doctor
python3 SGR.py resume
python3 SGR.py send Departure.sgrsave
```

Keep this folder paused. Transfer Departure.sgrsave privately to the device. Never select the game ZIP in the device picker. Select Import campaign and compare the name, day, turn, time, location and checkpoint with the departure save. Cancel if they differ. **Add campaign** rechecks the file and local saves before publishing a separate folder. No campaign is selected automatically. Use **Review offline** to browse without spending a turn or contacting an AI. Link a narrator separately for supported narrative actions.

## Continue on another device or bring the game back

Return to Local campaigns after a committed turn. Choose **Export copy** on the correct campaign. Give the file a fresh name. On another device, review and add it the same way. To continue in chat, use the original paused game to create a complete updated archive.

```sh
python3 SGR.py compare Return.sgrsave
python3 SGR.py receive Return.sgrsave Continued.zip
```

Only an accepted return creates Continued.zip. Extract it into a new directory, run `python3 SGR.py verify` before playing and compare `python3 SGR.py resume` with the returning checkpoint. Retain the departure game until satisfied. Roll back by reopening the retained folder or ZIP. Branches remain independent. No menu click, comparison, cancellation or import advances play.

| Result | Action |
|---|---|
| accept | Confirm the incoming checkpoint. On the portable host, receive builds a new full archive using the installed engine. |
| unchanged | Use the local checkpoint. No duplicate or replacement is created. |
| hold | A history, identity, layout, portrait set or common checkpoint differs. Keep both copies. Locate the exact shared departure save and compare there. Never splice the two action ledgers. |
| rejected | Finish pending edits, close writers, check available space and file access, then export again. A partial copy cannot become a playable import. |

If a picker loses access, cancel it and choose a new file. Interrupted exports can leave an incomplete document at the chosen destination. Import validates the complete document before publishing. A failed operation never deletes an original. Use the existing device, transfer and restore commands for manual folder workflows. An older folder with no transfer receipt can establish its current checkpoint or a verified direct parent. Start a new exchange before extended play.

## Boundaries

A device file is limited to 96 MiB and 512 frames. The two folder hosts share the Dart codec and the existing campaign validator. The portable host also runs Python validation and package verification. Only canonical state, the prior checkpoint if available, sealed layout, transfer ancestry and paired portrait files travel. Derived projections are rematerialized. Art-generation code stays with the original game and is reattached from the trusted source on return. The existing full game ZIP continues to carry the workshop. If a portrait or layout changes independently the transfer pauses for review.

Each receipt retains the original base plus up to 31 recent points. A point binds the revision, full checkpoint and action ledger. An accepted continuation must contain every prior action fingerprint and identify the local checkpoint in its ancestry. Matching names or later timestamps are insufficient. Integrity checks detect incomplete or inconsistent data. They cannot establish who created a file. There is no account login, cloud sync, automatic upload or network fallback.

## Qualification

Run tests in [the reproduction guide](../skills/device-exchange.md). The phone, tablet and Windows sequence uses real staged data and simulated hosts. Before distributing signed builds test native document dialogs, Android process death, low storage, revoked access, Windows Unicode paths, cancellation, rollback and DPI changes on hardware. Packaging and native service qualification remain separate from this source release.
