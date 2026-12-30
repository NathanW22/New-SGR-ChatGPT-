# Rebuilding a campaign

Use the updater from a separate, matching release. Close the game first. Point it to the active save and retain its sibling backup. Run the check and installation commands in UPDATE-GAME.md. Each run verifies the release index and builds a temporary copy. A second migration must reach exactly the same checkpoint without further changes. Only then can the copy replace the old directory.

## What can be recovered

For folder campaigns the verified campaign_state.json owns the records. Rebuild missing or stale JSON projections from it. Restore absent private identity, progression, employment and membership fields only when the character already has the equivalent fact. Existing fields, including nulls and empty lists, stay intact. The updater checks that all old keys, list order and typed values survive. A missing appearance record can be initialized from the profile. Existing portrait revisions and observed fingerprints stay fixed. A missing world ledger begins at the saved minute with no retrospective jobs, rumors, rewards or schedule changes. SQLite campaigns continue to use native scene, Gate and Dispatch checks.

## What needs review

Read the installation receipt privately. Its checkpoint includes profileReview, a list of missing sections and handling guidance. Recheck against the current sheet before use. Lock established facts, backstory, role and scene context. Use the NPC compiler to propose missing fiction for eligible original characters. Compare it with existing possessions, previous events and the current location before accepting additions. Keep canon and masked identities protected. Use only established channels. Never infer completed missions, player knowledge, relationships, equipment transfers or a character's fate from a generator roll.

An invalid authoritative checksum, duplicate ID, active writer or inconsistent clock stops installation. Recover the correct branch from a verified backup. Do not merge competing turns. A portable archive contains a single checkpoint. Rollback on another machine also requires its original sibling backup.

## Contacts after installation

Run python3 tools/seamless_contacts.py --save gamesave --html contacts.html outside the save. Selecting people, following connections, browsing tabs and preparing a relay are local. Validate the saved request using dart tools/relay.dart --save gamesave --request SGR-relay.json. Review the recipient, message and one-turn cost before adding --commit. Reload the campaign and regenerate the export after an accepted action. Older requests are bound to the old checkpoint and must be recreated.

## Reproduction

Use Python 3.11 or later and Flutter with Dart on PATH. After changing contact art mappings, run dart tools/preview/contact_index.dart and replace tools/preview/contact-index.json with its output. Rebuild interfaces with tools/preview/build.py and tools/preview/build_contacts.py. Rebuild the training exercise with python3 tools/field_trial.py. Run tools/register_release.py before packaging. The source archive retains prior revisions and recipes. The generated Contacts snapshot embeds the layout revision and portrait references. Verify current snapshots with SGR_TEST_SAVE set to the expanded campaign and Playwright with Chromium installed. SGR_CHROME optionally points to an existing Chromium executable.
