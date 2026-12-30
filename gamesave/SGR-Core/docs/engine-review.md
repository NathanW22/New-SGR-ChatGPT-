# Engine review for every update

Use the current [roadmap](../ROADMAP.md) and the [1.14.0 review](engine/1.14.0.json) as the first baseline. The current version of tools/update_game.py selects the active review. Earlier reviews describe the versions in which they shipped.

The [1.15.0 review](engine/1.15.0.json) adds private advancement and competition for overlapping work. The portable-host archive preserves the resolver and the population trial.

The [1.16.0 review](engine/1.16.0.json) covers observation, image reuse and merge verification. Keep the existing public layout stable when introducing new data.

## Before implementation

1. Read the saved campaign, the relevant generators, simulation and projection code, and related tests. Inspect open branches. Record the baseline manifest outside the project before editing. Revisit affected upstream and downstream systems as the scope changes.
2. Ask who owns each decision. Can the engine already calculate it? Can a small extension reuse an existing ledger, clock or resolver? What confirmed inputs are missing? What can remain an expressive choice? Identify the supported hosts individually.
3. Choose reuse, extend, add, defer or narrative. An unknown mechanical result is never a writing assignment. If a new solver needs evidence that does not exist, preserve uncertainty. Keep voices, dramatic emphasis, interpretation and surprise with the writer.
4. Define triggers, timing, state owner, exactly-once behavior, fallback for older saves, visibility, interruption, test evidence and what the writer actually receives. For expanding populations, compare a fixed scene at two scales. Plan how to expose only relevant information.

## During development

Run these from the project root. In a complete ZIP that directory is gamesave/SGR-Core. A contributor with Git can use `git show <reviewed-main-sha>:sgr-update.json > /tmp/prior-sgr.json` to get the base.

```sh
python3 -B tools/capabilities.py --plan /tmp/prior-sgr.json
python3 -B tools/roadmap.py --ready
```

For the next release create a new docs/engine/VERSION.json. Carry forward the capability inventory, update the version and base, clear old changes and reassess limits. Assign every added, changed or removed tracked path to the relevant systems. Owners point to live code. Tests reference actual Python or Dart test files, with a specific outcome under proof. The next field describes an actionable extension or a concrete reason to keep an existing boundary. Keep stable past reports intact.

The inventory covers Dart, Python, JS, HTML and JSON under lib, tools and skills, top-level asset JSON and the two pubspec files. Generated contact/loadout pins are checked through the recipe catalog. The manifest separately verifies binaries, tests, documentation, art and archives. For a rules-only or data-only change, review its effect even when the source delta is empty.

## Before shipping

After the assessment and generation work, record the reviewed bytes. This step checks coverage and records hashes. It does not write the judgment for you. Update the host archive input path in tools/register_release.py for the current report.

```sh
python3 -B tools/capabilities.py --seal /tmp/prior-sgr.json
python3 -B tools/capabilities.py --area journeys
python3 -B tools/register_release.py
python3 -B tools/skill_index.py --write
```

Follow [merge policy](merge-policy.md). Packaging rejects a stale assessment. Integration compares against the actual base, rejects missing coverage and protects earlier reports. These checks establish coverage and reproducibility. Review the actual design, run the tests and separately verify the campaign copy. Never make a disposable test part of a live save.

In a portable chat, use `python3 -B SGR.py capabilities supply` for one area. Omit the area for an overview when developing. Keep this technical inventory out of normal scene prompts.
