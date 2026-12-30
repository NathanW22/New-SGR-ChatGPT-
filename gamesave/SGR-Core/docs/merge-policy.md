# SGR pull request procedure

Run this procedure on every GitHub update and before every merge into main. Muse's established game behavior, approved UI, save continuity and archived source form the baseline. Meta contributes additions. Resolve routine conflicts autonomously, protecting the player's established experience.

For each release follow [engine review](engine-review.md). Reassess the mechanical and storytelling responsibilities, document tests and compare coverage with the reviewed main manifest.

1. Read [the current roadmap](../ROADMAP.md) and use `python3 -B tools/roadmap.py --files` with the proposed source paths to see downstream work. Compare the ID and shared contracts with other branches. Update the plan and verify it before release. List open PRs before starting an update. Read the full diff, latest commits, review threads, comments, check results and target branch. Integrate ready dependencies first. Review drafts and other targets too. Resolve readiness or base issues before merging them. Never silently drop a proposal.
2. Record the current main and PR commit IDs. Combine both branches in a working copy. Inspect overlapping behavior even when Git reports a clean merge. Preserve existing features, custom rules, compatibility fallbacks and user data. Reconcile individual changes in shared functions. Avoid wholesale file replacement. Never run unreviewed PR code with credentials.
3. Add regression tests proving both the prior behavior and the addition. Exercise native, file-host and offline entry points that share dependencies. Rebuild affected generators, templates and source stamps. Archive external imports honestly. Use a new version when release contents change.
4. Run the update on a copy of the current save. Check a dry run, actual migration and repeat installation. Compare old and new snapshots, UI, equipment, progression, relationships, pending decisions and Gate state. Backfill established facts only. Keep backups and the released packages intact.
5. In the staged combined Git tree run the commands below. The first command checks release files and save continuity against the reviewed main commit before Flutter generates local files. Test any intentionally approved gameplay or UI changes separately from maintenance PRs.

```sh
python3 -B tools/check_integration.py --base "$MAIN_SHA"
flutter pub get
flutter test
python3 -m unittest discover -s tools -p 'test_*.py'
```

6. Resolve any failures and rerun checks. Refresh both GitHub heads. If either changed, reassess the combined tree. Merge through GitHub with the reviewed PR head and preserve history. Honor required reviews and protections. Never force a merge. Confirm main contains the combined tree, recheck the PR queue and report any unresolved items.

If preserving both behaviors is impossible, keep Muse's established behavior working and isolate the incompatible addition until it can be adapted. No gameplay decisions or retroactive grants are permitted during integration.


## Completing every update

Main is the delivery branch. A pushed proposal is an intermediate step. Query all open PRs, include late arrivals, preserve the accepted work and process dependencies first. For a conflict or moved base, refresh the branch with the latest main, resolve the combined change and repeat the compatibility run. Keep the exact proposal head and base recorded. Integrate through a two-parent merge with the tested head pinned. Avoid squash, rebase and direct pushes for releases.

The existing CI integration step verifies both merge parents, the checked-out commit and the reviewed tree on PR builds and on pushes to main. Main also verifies the installed game and unchanged campaign against the actual previous main. A change of base or tree calls for a fresh review. These checks report failures. They cannot configure branch protection or merge PRs by themselves.

After each merge confirm GitHub reports it as merged, compare the reviewed branch with the resulting commit, confirm the main workflow succeeded and query the queue again. Resolve any remaining PRs and repeat. If a required review, incompatible proposal or failed test blocks integration, report the exact PR and reason. Never certify a partial release as clean.

With a current checkout of the published merge, its parents and an authenticated GitHub CLI, this final read-only check verifies both workflows, ancestry, file identity, the queue and the current main tip.

```sh
python3 -B tools/release_check.py "$REVIEWED_BASE" "$REVIEWED_HEAD" "$MERGED_COMMIT"
```

A connected host can perform the equivalent comparisons through GitHub. Only deliver the complete archive matching verified main. If more changes land, rebuild from the final integrated version and recheck the archive.
