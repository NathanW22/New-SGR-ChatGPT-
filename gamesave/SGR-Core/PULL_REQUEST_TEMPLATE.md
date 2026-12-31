## Coordination handoff

- Axis, assignment IDs, owner and milestone
- Exact interface names, owning paths, example results and compatibility fallback
- Counts before and after, provisional rows, remaining gaps and next owner
- Validation totals, mutation tests, regeneration diff and Dispatch fingerprint
- Narrator size change, flags triaged, recurrence fixture IDs and decisions for Nathan

## Primary developer review

- Player-facing benefit and one representative example checked in context
- Consumer paths exercised, independent regressions and privacy checks
- What changed during review, useful intent retained and anything deferred
- Next work for Muse and why that assignment saves development time

## Roadmap and coordination

- Work ID from [ROADMAP.md](ROADMAP.md) or reason for an independent fix
- Base commit, shared files and related open PRs
- Downstream milestones from `python3 -B tools/roadmap.py --files <paths>`
- Existing interface reused, migration strategy and acceptance check
- Overlaps from the [parallel development guide](docs/parallel-development.md) and Actions summary
- Owner of each changed field, compatibility fallback and last consumer of the old format
- Remaining work another contributor can safely take on
- [ ] Refreshed the roadmap and checked for overlapping branches.

- [ ] Updated the [engine review](docs/engine-review.md) against the base manifest, including limits, host coverage, player visibility and tests.

- [ ] Compared the current base and PR head with the tested merge tree.
- [ ] After merge, verified main checks and rescanned every open PR. Record unresolved items if any.

## SGR compatibility

Describe the addition, the existing behavior it touches and how conflicts were resolved.

- [ ] Combined with current main and preserved Muse's established mechanics and UI.
- [ ] Checked Meta additions against existing IDs, file formats and generator fallbacks.
- [ ] Updated applicable [generation instructions](skills/README.md), exact source, inputs, stamps and reproducible example.
- [ ] Verified the combined package and upgraded a copy of the save twice without gameplay drift.
- [ ] Ran the [compatibility procedure](docs/merge-policy.md), including Flutter, Python, relevant offline checks and `python3 -B skills/gear_variant.py --verify`.

## Verification

Record the tested main and PR commit IDs, results, unresolved limitations and any missing original sources.
