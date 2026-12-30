# Portrait production · SGR 1.5.1

## The master study

![Three original costume studies](../assets/concept/portrait-direction.png)

The reference image is the original 1536 × 1024 PNG. [The original JavaScript](../tools/preview/original-triptych.js) records the actual image tool call, including the entire prompt and transparent_background set to false. It runs in the originating tool host, which supplies tools, store, generatedImage and yield_control. It is archival code, not a browser script or a standalone Node app. No image seed, model version, sampler or backend code was supplied by the tool. Use the PNG for an exact visual match. A later invocation can produce a different painting.

The [recipe](../assets/concept/style.json) stores the original arguments, file hash and the **sgr.oil.v1** settings for new portraits. Retain the original PNG, invocation and v1 settings. To revise the style, add a version and keep the existing files for older campaigns.

## Start a new adult character

Open [Portrait Studio](SGR-Portrait-Studio.html) offline. Pick the role and demeanor. Choose up to three distinct references for frame, face and hair or keep them random. Use **Keep all 3 sources** to preserve the blend across rolls. The character seed controls procedural traits. It does not seed the image model. Rerolling creates a new sheet. Presets and the studio never modify campaign records.

The studio compiles NPCs with the same Dart compiler as the game. It focuses on human and Nightsister profiles. The game also adapts hair to alien head anatomy. The artwork is a static reference. Copy the prompt, download **Style PNG** and supply both to an image-capable host. The expandable export menu also includes the original code and recipe. Keep any private sheet local.

Reference entries describe artistic choices. Each name indexes one of 88 creative swatches. Names are excluded from image prompts and ordinary public generator output. The compiler draws temperament, goals and personal preferences independently. A captivating presentation implies nothing about an NPC's willingness or relationship choices. A known identity, species, age, established clothing and equipment always take precedence. Use era-appropriate source guidance for existing canon identities. Never reroll them into an original composite.

## Campaign host procedure

See [Asset Workshop](workshop.md). Capture the actual executed script for every new image. The proposed call is a starting point. For a combined result pass --composition with its reviewed plan. For a legacy import with an unconfirmed request use --plan-only.

1. Read the saved NPC and the visible ledger. Use the sheet repair procedure on genuine gaps before requesting art. Supply confirmed changes through appearance_updates in a real committed turn. For previously generated profiles, copy only observed features. A returning character keeps their earlier features unless a committed change explains them.
2. Request the plan below. A cached asset is ready to reuse. Never send raw dossiers, identity IDs, private history, combat plans, hidden notes or an entire save to an artist.
3. For a pending portrait, inspect the reference files in order. In an image-capable environment, pass just the args object to the named tool. Where file paths differ, attach the referenced images in order and send the prompt. The first image is the master art study. The second, when present, is a verified earlier portrait of the same character. Disguises omit prior portraits. With no renderer available, retain the pending request. Never consume gameplay time for artwork.
4. Check that only one subject appears, the face matches the saved identity, the body and age match the established profile and the silhouette and gear fit the current scene. Check the precise side and location of scars or implants. The ritualist's crescent, the broker's coin and the huntress's bow remain unique to those examples unless the new sheet specifies them. Retry off-model results before attaching. Never turn visual embellishments into inventory or new plot facts.
5. Attach the accepted PNG using the **original** fingerprint. Use the same palette if one was explicitly selected. The sidecar records the requested prompt, style and hashes of the reference files. This is provenance for the request. It does not prove how an external artist rendered the file. A stale request is rejected. Keep prior revisions. Return the approved image to its existing UI slot.

```sh
python3 tools/appearance.py --save /path/gamesave render-plan NPC_ID --write-call planned.js
python3 tools/appearance.py --save /path/gamesave attach NPC_ID --png /path/approved.png --fingerprint ORIGINAL_FINGERPRINT --source actual.js
```

Optional --palette values are auto, ritual, city, hunt and neutral. They control lighting. Never change an established location to match a palette. For an armed or masked subject supply the complete observed equipment or visible disguise. Existing artwork takes precedence over palette changes.

## Private compiler inputs

Use `dart tools/generate.dart --portrait-options` for the exact slots, reference names and demeanor options. Use `dart tools/generate.dart --engine` with the ordinary request JSON to pass private source locks. The reference locks are frameRef, faceRef and accentRef. The demeanor lock takes Seductive, Playful, Regal, Guarded, Pragmatic or Serene. Omitted values use deterministic draws. Duplicate names are rejected. Use a new seed for a new NPC. Keep the ID and seed when repairing a returning NPC.
