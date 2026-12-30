# Narrative integration milestone 0.5.1
Base: recoverable 0.5.0 archive. No old campaign migration. The later in-progress unified campaign and Lantern Run were not available in the recovered source.

Implemented: provider-neutral narrative policy, bounded chronological projection of committed scene history for the active PC, location continuity check, normalized distinct choices, multiline custom input. These are changes to Flutter AI play, not the offline browser demo. History is evidence, not an authoritative NPC knowledge graph. Prose is not mechanically validated. No claim of full intent parsing, combat integration or shared simulation.

Acceptance targets for the next integration:
- Preserve exact dialogue and distinguish parenthetical GM direction; numbered choices may be modified or combined.
- Resolve action and reaction using authoritative engine; never silently spend rare resources or skip a consequential decision.
- NPC who reported a gate remembers the report; confirmed dead enemies never return without legitimate prior facts. Store witness-scoped facts and entity IDs, not just prose.
- Use precise elapsed time, schedule events, faction objectives, local economy, planetary gate identity and trade rumors from one transactional campaign state.
- Save/reload and provider changes preserve exact scene; retry cannot duplicate outcomes.
- Six distinct suggestions plus unrestricted custom input; plain speech and compact HUD; Datapad for details.
- Permanent death keeps the universe and equipment provenance, new PC has only legitimate knowledge.
- New campaign first; rebuild historical saves after rules stabilize.

Tests added but not executed: Flutter/Dart SDK unavailable in current environment. Kanter review remains outstanding.
