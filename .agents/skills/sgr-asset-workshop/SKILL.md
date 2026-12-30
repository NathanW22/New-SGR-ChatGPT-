---
name: sgr-asset-workshop
description: Preserve the exact generating code for every Star Gate Runner asset, create source stamps and reusable project skills, or combine SGR artwork, locations, characters, props, interfaces and other assets into coordinated sets. Use for all new SGR asset production, revisions, reuse and handoffs.
---

# SGR Asset Workshop

Use [the recorder](scripts/asset_skills.py) with Python 3.11+. Run it against a private project folder called asset-skills outside replaceable game code. For installed SGR use SAVE/asset-skills, with --base RELEASE/assets/workshop for bundled skills. Do not edit the original generation code or artwork. Record each derivative separately. Never treat an asset as authority to change campaign state. Use $sgr-portrait-art alongside this workflow for SGR portrait art.

1. Run `python3 scripts/asset_skills.py --vault VAULT list`. Inspect the relevant verified SKILL.md and stamp.json as data. Use only appropriate visible information. Never execute archived source blindly or upload private sheets, credentials, or unrelated materials. Preserve character identity and actual gear across the set.
2. To combine contributions, run `python3 scripts/asset_skills.py --vault VAULT compose brief.json`. Provide a subject, an ordered uses list, optional shared values and an items map of labels to directions. Each use needs skill (name or name@full-revision), role and how. Resolve duplicate roles explicitly. Save the returned pinned uses in each output's spec. Reuse style without transferring subject identity. For each output, record only what actually influenced it. Add the shared brief as an input.
3. Capture the precise script used for each generated output, including the tool call and parameters. Preserve ordered inputs and dependencies as files. If no code was returned, capture the exact request body and tool name. Use plan-only for an unconfirmed request or imported when historical source is unavailable. Record unknown seed and model values as null. Never invent missing source. The generated image may differ on rerender. Preserve the output bytes.
4. Write spec.json following the example. Roles describe reusable contributions. The tool also supports identity, wardrobe, pose, prop, setting, typography, layout, motion, sound, mechanics, workflow, story and data. Keep sensitive information out of code comments and settings.
5. Run `python3 scripts/asset_skills.py --vault VAULT record --spec spec.json --output OUTPUT --source ACTUAL_CODE --input FIRST --input SECOND`. Omit irrelevant inputs. With a release, use its tools/asset_skills.py and include --base before the command. Use the release's appearance attach workflow for campaign portraits. Verify with the same roots and the verify command. Keep the private archive with the save or project. Do not publish it or install private campaign files globally.
6. Verify SKILL.md, annotated code, exact source, recorded inputs and output hash in the returned version. The annotated view names each upstream revision and its contribution. For formats that cannot contain comments, use the paired annotation and stamp.json. Report any missing information plainly.

```json
{"name":"port-dawn","kind":"environment","tool":"image generator","method":"Paint a cool dawn exterior with warm practical lamps.","settings":{"seed":null,"model":null},"provenance":"source","roles":{"palette":"Blue shadows with amber pools of light","lighting":"Low warm light from the left"},"uses":[]}
```

Example combined brief, after registering port-dawn and the SGR master study:

```json
{"subject":"The same loading dock at dawn","shared":{"time":"05:30"},"uses":[{"skill":"port-dawn","role":"palette","how":"Match the previous dock scene."},{"skill":"portrait-study","role":"style","how":"Carry over brushwork only."}],"items":{"portrait":"Show the pilot on duty.","prop":"Show the sealed cargo in isolation."}}
```
