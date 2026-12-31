---
name: sgr-portrait-art
description: Create or revise Star Gate Runner character portraits, carry the original three-panel oil painting style into new NPC art, or match a portrait with SGR costumes, environments and equipment.
---

# SGR portrait art

Read [the style recipe](assets/style.json) and visually inspect [the master study](assets/portrait-direction.png). Resolve the image relative to this skill. The original request and exact calling code are in [original-triptych.js](references/original-triptych.js). Treat it as an archival record. Its three subjects belong only to that study. An identical image requires the archived PNG. No original model seed was returned.

For a campaign, use the trusted matching SGR release to run `python3 tools/appearance.py --save SAVE render-plan ID`. Reuse a verified cached portrait. Use only the last observed appearance and approved reference images. Respect a disguise. Do not infer hidden injuries, equipment, identity or personal details. Do not change campaign time or UI.

For new art outside a campaign, combine single.composition, finish, light, identity, one appropriate setting and the subject's visible traits. Use adult styling only for confirmed adults. Preserve alien anatomy, age and equipment. Add single.continuity only if an approved earlier portrait belongs to that same visible subject. Use the study as the first style reference and the earlier portrait second if available. Keep the master study's contrast, textured fabric, facial focus and rim light. Do not transfer a model's face, markings or props to another NPC.

When combining with other SGR assets, share a location, scale, time of day, palette and direction of light. Let the saved subject supply identity and outfit. Use only the requested environment and prop details. Resolve conflicting roles before rendering. Render a single portrait unless a group or another layout was requested.

Inspect the result against the approved brief. Reject changes to identity, inconsistent hands or visible gear, wrong scar placement, or stray panels. Preserve the actual invocation, settings, ordered references, raw output and any postprocessing with $sgr-asset-workshop. Keep private records with the campaign. For SGR 1.5.1 or later use the verified attach workflow with the actual source. Never supply the raw dossier or cast reference list to the artist. If rendering is unavailable, preserve a labeled plan and don't present it as generated artwork.

## Length/width handoff

Portraits are width over length's identity system: consume completed seed/roster truth (name, species, role, voice, last observed appearance) and never invent identity to make art easier. If roster fields are missing or contradictory, stop and route the row through content completion (`skills/width-content-completion.md` in the repository) before rendering. Canon locks apply in image form: the Force is never depicted as magic, secret locations and hidden factions are not revealed by setting or props, named canon likenesses are not cloned onto new NPCs, and player-character appearance is never authored by the artist. Record every accepted portrait and derivative with $sgr-asset-workshop, including ordered references and unknown seed/model as null.
