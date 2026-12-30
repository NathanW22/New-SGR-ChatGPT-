# 1.9.0 integration record

The seed roster came from PR 5, built on PR 2, at b00e48442c7c668a754d67903b9a28a8519a73f8. The supplied JSON is the source of the roster changes. The archived baseline remains available.

PR 3 contributes 96 additional faction items. Keep the 342 registry entries and Gate loot rules from 1.8.1. PR 4 adds 18 scenarios. Resolve named characters by roster ID, retaining the original six scenarios and class-based generation for new characters. Run the cross-reference validator and inspect any waivers before adding new records.

The roster includes 165 NPCs and 33 places. BLAC004 is Xara Trell. FORB006 retains Sable Quinn. Keep the Low Choir house separate from the public cell and the Ear’s Temple. Story Forge keeps stable actor IDs alongside class, name and faction locks. Apply those locks only to reviewed gaps in a returning sheet. Shared authored sites respect an explicit case choice.

Run tools/cross_reference.py for catalog and story checks. Run tools/drift_check.py on the staged source with the installed core to verify the release manifest, preserved workshop and Dispatch fingerprints. Each waiver lives beside its reason in the validator.

PR 5 completes doctrine and registered supply pools for all 24 catalog factions. Preserve personal ritual supplies and Gate field gear alongside the new faction equipment. The update leaves existing NPC inventories and committed encounters alone.
