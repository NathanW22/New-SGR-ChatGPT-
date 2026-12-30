# Working on SGR in parallel

[Roadmap](../ROADMAP.md) · [Active and draft PRs](https://github.com/NathanW22/New-SGR-ChatGPT-/pulls) · [Compatibility checks](merge-policy.md)

## Before writing code

Start from current main. Use the work queue in ROADMAP.md for dependencies and acceptance tests. Open and draft PRs show which work someone is actually doing. A ready item has its prerequisites in place. It may already have a contributor.

```sh
python3 -B tools/roadmap.py --ready
python3 -B tools/roadmap.py --task SGR-CONTEXT --json
python3 -B tools/roadmap.py --files lib/core/gate.dart tools/world_sim.py --summary
```

For a live comparison in a checkout with GitHub CLI access, run these commands from the repository root. The snapshot contains only PR numbers, draft flags and changed paths. Discard it after use.

```sh
snapshot=$(mktemp)
gh pr list --state open --limit 100 --json number,isDraft,changedFiles,files > "$snapshot" &&
python3 -B tools/roadmap.py --task SGR-CONTEXT --prs "$snapshot" --summary
rm -f "$snapshot"
```

Use `--exclude-pr 12` to omit your own PR when its number is 12. Use `--base FULL_SHA` to compare a prepared merge result to its first parent. This compares committed files. Use `--files` for local plans and uncommitted edits. Paths in the installed copy resolve to their source equivalents. JSON output includes the matching filenames and uncovered paths.

The GitHub Actions summary for a PR reports changed work, later milestones and other open PRs with shared files or a shared work ID. A direct match deserves review before editing. Two branches can affect one interface without sharing a file. A downstream dependency alone does not mean two branches conflict. The report is advisory. It does not reserve work, close PRs or grant merge permission. A missing or incomplete snapshot is marked explicitly. Check live PRs again before merging.

## How the director fits the release plan

| Work | Reuse | Extend here | Regression to prevent |
| --- | --- | --- | --- |
| Scene brief | Saved event IDs, current scene, public actor projection and location cards | Read-only projection in narrative context and campaign handoff | A masked contact becomes identified through narrator guidance |
| Pressure | Promises, faction contracts, world clocks and flight interruptions | Sort evidence in the director and reference its owning record | Copying a deadline and allowing the two clocks to disagree |
| Choices | Story Forge templates and the current resolver quotes | Filter unavailable actions before rendering six choices and a write-in | A suggestion spends fuel or creates a duplicate actor |
| Resolution | Campaign writer, action IDs and existing system receipts | Submit one confirmed proposal with a checkpoint | Paying a second reward after retry or reconnect |
| Transfer | Portable exporter, native campaign reader and locked UI | Compare player-visible decisions on both hosts | Reload selects a fresh scene or advances the clock |

The [actor ledger](actor-decisions.md) and [pressure cases](../test/fixtures/pressure_cases.json) are available. SGR-INTEL should reuse delivery receipts and witness references before generating new leads. See [data authoring](data-authoring.md) for pool and fixture checks. Agree on example inputs and outputs in the PR. Keep provisional data in a test fixture until the receiving code exists. For a new persisted field, record the owner, the old-save default, the migration test and the last consumer of the previous field. Retire the old field only once both hosts can read the migration.

## Handoff for an unfinished branch

Put the work ID, base SHA, files touched, existing behavior to preserve, proposed interface, related PRs, tests run and next unresolved decision in the PR description. Keep private save contents out of PR examples. If the plan changes, edit the existing queue row and its acceptance check. Keep completed IDs for dependency history. Only claim something shipped once the integrated changes and migration have been verified.
