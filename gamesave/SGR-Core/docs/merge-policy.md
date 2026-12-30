# SGR pull request procedure

Run this procedure on every GitHub update and before every merge into main. Muse's established game behavior, approved UI, save continuity and archived source form the baseline. Meta contributes additions. Resolve routine conflicts autonomously, protecting the player's established experience.

For each release follow [engine review](engine-review.md). Reassess the mechanical and storytelling responsibilities, document tests and compare coverage with the reviewed main manifest.

1. Read [the current roadmap](../ROADMAP.md) and use `python3 -B tools/roadmap.py --files` with the proposed source paths to see downstream work. Compare the ID and shared contracts with other branches. Update the plan and verify it before release. List open PRs before starting an update. Read the full diff, latest commits, review threads, comments, check results and target branch. Integrate ready dependencies first. Keep drafts and unrelated branches separate.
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
