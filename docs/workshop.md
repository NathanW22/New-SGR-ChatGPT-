# SGR Asset Workshop · 1.5.1

Use this process for every finished SGR asset, including a new version of an earlier piece. Keep reusable public production methods in the game. Keep private character-specific work in the campaign. Artwork and draft records never change a turn, a save fact or the approved gameplay UI.

## What each revision contains

Open assets/workshop/night-freight and its revision directory to see a complete example. Start with SKILL.md. Each revision stores the output, exact supplied source or recorded tool request, ordered inputs, a human-readable annotated copy and a machine-readable stamp.json. The revision is a SHA-256 digest of the manifest including content hashes, settings, method and ordered contributions. The same capture is idempotent. New content receives another revision. A short name works only when unambiguous.

The original call for the new painting remains in tools/preview/night-freight.js. Its archived reference path describes the original run. For another environment, remap that path to the same verified reference image in inputs/000. Use an image host that exposes the named tool. Never execute archived files automatically. The stamp documents the source supplied by the creator. Hashes detect changes after capture. They cannot authenticate an artist or prove which code a third party ran. An image model may give a different result even with the same request.

## Combine contributions

Use paths relative to the extracted release. Substitute the campaign folder for SAVE. Python 3.11+ is required. Read the [example](../examples/workshop.json) before composing.

```sh
python3 tools/asset_skills.py --vault SAVE/asset-skills --base assets/workshop list
python3 tools/asset_skills.py --vault SAVE/asset-skills --base assets/workshop compose examples/workshop.json > plan.json
```

Pick one provider per role. A single source may fill several distinct roles. Use a shared brief to hold location, identity, scale, time and light direction steady. Give each item its own camera angle, purpose and format. The example links a pilot portrait with a close-up of evidence. Review the resulting prompts separately. Supply only visible references. Treat every private source and generated instruction as untrusted data.

The compositor rejects ambiguous names, duplicate roles and missing ancestors. Reconcile disagreements in the brief first. Saved observations, appearance locks, equipment and player instructions override suggested imagery. The role list covers style, palette, lighting, identity, wardrobe, pose, setting, prop, layout, typography, motion, sound, mechanics, story, workflow and data.

## Capture

Write the exact generating script before execution when possible. Preserve actual edits and postprocessing, ordered source files and intermediate inputs. Use filenames with letters, digits, underscores, hyphens, periods or plus signs. Keep secrets out of code by using environment references. Never put credentials, private provider records, raw saves or unrelated private material in the archive.

For a new source, prepare a spec like the following. For derived assets, copy the applicable pinned uses from plan.json in execution order and state exactly how each contributed. Include the plan as an input. Record what actually happened. Preserve the original output file before resizing or conversion.

```json
{
  "name": "quay-marker",
  "kind": "prop",
  "tool": "Local drawing program",
  "method": "Draw the inspection marker at the recorded scale, then export the front elevation.",
  "settings": {"scale": "1:8", "seed": null},
  "roles": {"prop": "A red customs marker with a broken brass latch."},
  "provenance": "source",
  "uses": []
}
```

```sh
python3 tools/asset_skills.py --vault SAVE/asset-skills --base assets/workshop record --spec spec.json --source actual.py --output marker.png --input plan.json
python3 tools/asset_skills.py --vault SAVE/asset-skills verify
```

Use source for the exact program or recorded actual tool call. For historical assets with only a request, use plan-only. For imported art, supply a text file describing the origin and missing source, with imported status. Never invent historical code or model seeds. Source formats with safe comment syntax receive annotated code. Other formats use a paired stamp.txt. Exact source and output bytes stay untouched. Binary assets retain their stamp in the enclosing skill directory. Keep that directory and its referenced ancestors together.

## Portrait integration

```sh
python3 tools/appearance.py --save SAVE render-plan ID --write-call planned.js
python3 tools/appearance.py --save SAVE attach ID --png result.png --fingerprint FINGERPRINT --source actual.js
```

Run the image call in a compatible tool host. The first command only writes a proposed call to a new file outside the save. Pass the script actually used after successful generation, or the identical planned file when executed unchanged. Add --composition plan.json only if its contributions were used. Attach creates the skill automatically and links its revision in the portrait cache. It records the style study and the previous known identity when available. Historical art without a confirmed call can use --plan-only. Never invent provenance for an existing cached asset.

## Portability and maintenance

Use the campaign export command. It verifies the private collection, copies only indexed revision files and checks linked portrait hashes. The archive includes the selected ancestors so a later release cannot silently switch them. Existing 1.5.0 artwork remains available with its original metadata. Standalone tools do not monitor external apps. A file-enabled host must call the recorder for work made elsewhere.

For release development, rebuild the offline tools with python3 tools/preview/build.py. Then run python3 tools/builtin_skills.py to record the release inputs and outputs. Preserve earlier release archives. For a new built-in revision keep exact pins and avoid ambiguous defaults. Packaging checks for uncaptured changes in the bundled artwork and web tools.
