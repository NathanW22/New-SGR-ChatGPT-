# Narrator flag inbox

Exported narrator-flag batches land here as JSON, one file per export
(`sgr-flags-<version>-<n>.json`), added by a player-triggered PR or
attached to an issue. Nothing is uploaded automatically; see
`docs/narrator-flags.md` for the privacy rules and triage workflow.

Dev AI triage during development updates: work `status: "new"` flags
oldest-first, severity/count ordered. Confirmed flags become a validator
check or regression fixture naming the flag ID; `wontfix` needs a recorded
`resolution`; `fixed` is stamped with `linked_version`. Never delete a
flag to close it.
