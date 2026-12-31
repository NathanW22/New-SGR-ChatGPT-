# Public incident rotation · 1.20.4

Run a campaign commit only after player authorization. Where the story establishes a public setting, pass one site in the existing world update. Example for a station platform

    {"world_updates":{"incidents":[{"site":"transit","rotation":true}]}}

Use freight, alley, market or transit. Never pass an incident ID or time. The engine draws from unseen incidents by site type and revisits the least recently seen once all eight have appeared. Ignored events count. A legacy string preserves the original first encounter in each setting. An active incident or another incident at that location today prevents reseeding. Combat, Gate runs and pending decisions block scheduling. The AI identifies the location type. A setting alone does not establish who is present.

A checkpoint dispute, a damaged crane or an archivist copying an inscription can draw attention. Narrate only the sign, live action or aftermath returned by the engine. Responses use the returned handle and pinned cost. Equipment checks use working items. At PE017 the medic supplies the patch. No PC item is consumed. Proposed ambush outcomes, faction changes and remote pursuit travel remain separate.

## Reproduce

Review PE005 through PE032 in test/fixtures/public_event.templates.v1.json. Keep each ID stable. Original definitions live in skills/public_events_121.py. Map each response to one action and pipe-delimited context in skills/trait_cards_121.json. Run both compilers at the source root. Inspect the diff and run release registration and drift checks. The public-rotation and trait-bank workshop records carry the exact generator, data, version and method.

    python3 -B skills/public_events_121.py
    python3 -B skills/public_events_121.py --verify
    python3 -B skills/trait_bank_121.py
    python3 -B skills/trait_bank_121.py --verify
    PYTHONPATH=tools python3 -B -m unittest test_rotation test_encounters test_trigger_automation test_trait_lab
    python3 -B tools/cross_reference.py

The file-backed campaign and linked host use the live bank. Existing incidents keep their original snapshot.
