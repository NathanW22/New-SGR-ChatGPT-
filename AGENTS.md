# Read first

Nathan sets direction, canon, tuning and scope. ChatGPT is the primary developer and owns the integrated game. Give Muse bounded content and coverage work where it adds the most value. Keep building the engine and story systems while those assignments are open. Review every contribution as if you wrote it. Improve, rewrite, split or defer it as needed and verify the result before release. See [primary developer responsibilities](docs/length-width-protocol.md#primary-developer-responsibilities).

Before choosing a milestone read the [protocol](docs/length-width-protocol.md), [fit map](skills/README.md), [assignments](docs/assignments.md) and [current targets](docs/width-targets.md). Keep player-facing context separate from developer work.

For confirmed betrayals use [automatic consequences](docs/consequences.md) before writing. Record only the established act, target and real witnesses. Use engine projections for each speaker. Never infer a receipt, calculate a reputation change or enumerate the rumor web manually.

## 1.24.0 · Private device transfers

Use [device exchange](docs/device-exchange.md) for Galaxy and Windows clients. Run `python3 SGR.py send Departure.sgrsave` to prepare a private copy. Compare returns with `python3 SGR.py compare Return.sgrsave`. Only an explicit `python3 SGR.py receive Return.sgrsave Continued.zip` can write a new full game. Keep the original for rollback. Hold divergent histories, preserve both branches and never choose by timestamp. All three commands leave gameplay paused.

## 1.23.0 · Compatible generators and local campaigns

Use the [versioned generator contract](skills/generator-compat.md) for exact build names and safe restoration of missing IDs. Keep established builds and inventory intact. [Stage a verified copy](docs/native-clients.md) with `python3 SGR.py device NEW_FOLDER` and open Local campaigns in the Flutter client. Keep a single active writer. Opening a folder or browsing offline spends no turn.

## 1.22.1 · Galaxy and Windows development

[Native client plan](docs/native-clients.md) · [Render the approved layout](skills/native-campaign.md). The linked Flutter screen uses the current folder, existing menu projections and verified art. Review linked save offline spends no turn. AI Linking Center tests a selected endpoint with synthetic input only. The target devices are Samsung Galaxy phones, Galaxy tablets and Windows 11 Pro. This is Flutter source. Native installers, automatic sync and live model qualification remain open.

## 1.22.0 · Returning contacts

Read [the reunion contract](docs/reunions.md) before narrating a returning contact. Check private spotlight once per scene entry. The engine supplies a verified approach on the first shared turn. Keep the underlying journey private unless separately revealed. The [creation preview](docs/creation-defaults.md) offers compatible perks. Lock the class, either path or either specialty when generating an NPC. Sentient Gate occupants use the same rules.

## 1.21.0 · A way back

Use [independent journeys](docs/transit.md) to register established routes and personal commitments. NPCs with a motive and a lead can travel to the last place they met the player. Keep private travel and uncertainty intact. A possible meeting requires separate cast confirmation. Try `python3 -B SGR.py transit demo` in a portable game for four disposable histories.

## 1.20.4 · What happens on the street

[Public incidents](skills/public-rotation.md) rotate through 32 scenes across freight, market, transit and alley settings. On a committed turn at an established public site, use `world_updates.incidents` with one entry such as `{"site":"market","rotation":true}`. Reveal only the current local cue and let the player pass by. Use `python3 -B SGR.py events` to inspect available responses. Never schedule through a menu or infer a faction victory, pursuit, reward or attack from the template.

## 1.20.3 · Local follow-up

Follow [the current contract](docs/pursuits.md) before preparing a scene. Private openings are opportunities only. Confirm scene entry separately. Never infer travel, an attack, shared knowledge or dialogue. Public intervention minutes are now settled from the reviewed offer, including earned efficiencies. Never reduce them twice. Historical release notes below describe earlier behavior.

## 1.20.2 · 1.21 development

Use [earned approaches](docs/traits.md) in private scene preparation. Only confirmed cast members can have a contextual earnedApproach cue. Traits do not identify a suspect or authorize movement. The player can inspect earned milestones without advancing time. No discounted settlement, stat edits or permanent new traits from lab drafts. Muse has [D-014](skills/traits-121.md).

## 1.20.1 handoff

The Gear Browser indexes 1,173 rows in nine sheets and hides locked future identities from search. Try `python3 -B SGR.py gear --search dagger --count 3` or `python3 -B SGR.py gear --roll cargo --pool weapons --tier C --count 3`. Run `python3 -B SGR.py gear` for filters. Each preview returns at most 50 rows and grants nothing. Only 537 items qualify. Named items stay hand-placed. Abilities, recipes and five historical artifact samples remain searchable for reference.

Use the current registry and transaction results for actual ownership. Ignore proposed sourcing fixtures in gameplay. Consult the full A-026 roster when validating artifact placement, never the historical five-row sample.

## 1.20.0 handoff

Read [Who believes what](docs/impressions.md) before recording eyewitness identification or playing a return. Check the private spotlight for each relevant listener. Reuse the same case across real witnesses. Forwarded accounts keep their origin. Respect masked identities, failed delivery and corrections. A reaction does not grant knowledge, combat or pursuit. Use the save and six suggestions plus the write-in as before.

## 1.19.0 handoff

Read [Coming back](docs/encounters.md) before handling a returning NPC, public incident or appointment. Record the confirmed cast and direct exchanges. Use private spotlight differences only to inform plausible behavior. Choose occasional public settings from established scene facts. Do not force a player to start an incident through a menu. An elapsed appointment alone leaves the mission outcome unresolved.

## 1.18.0 handoff

Use [the recovery guide](docs/recovery.md) for damaged saves. Diagnose without advancing gameplay. Never infer an unrecorded turn. Keep the original and check the rebuilt copy before resuming. Muse owns D-010 for the 2.0.0 journey. ChatGPT owns integration and the cross-host test.

## 1.17.0 handoff

Use [protocol §6.1](docs/length-width-protocol.md#61-marker-convention-ai-to-ai-automation) and issue 34 for PR consultations. D-009 covers rebuild fixtures. For player menus use [the shared folder views](docs/parity-matrix.md). Preserve all campaign facts during update and verify a second pass.

## Contributor responsibilities, private flags and wider networks · 1.16.1

Read the [protocol](docs/length-width-protocol.md), [fit map](skills/README.md), [assignment board](docs/assignments.md) and [pre-fill contracts](docs/width-targets.md) before choosing work. The engine resolves outcomes; narrators can record [private disagreements](docs/narrator-flags.md) after a successful scene instead of overriding a result. The seed holds 211 distinct voices across 34 locations, with 36 story cases and 24 factions; preserve established sheets and receipts and do not reroll a saved identity.

## Release ownership and living portraits · 1.16.0

On every update review every open PR against main, integrate pending work, resolve conflicts, validate the combined save and run all required suites. Merge reviewed updates into main. Repeat the queue scan after every merge. Confirm the exact published files, successful main checks and an empty queue before reporting a clean release. Follow [the closeout procedure](docs/merge-policy.md). Report any remaining blocker explicitly.

Read [portrait continuity](docs/portrait-continuity.md) before showing changed equipment, healing or a new appearance. Use the latest observed portrait. Keep unseen revisions and internal image references private.

## NPC decisions · 1.15.0

Follow [NPC ambitions](docs/ambitions.md). Check the private spotlight before an entrance. Inspect a career only when relevant. Preserve earned XP, attribute investment, active boundaries and direction of workplace ties. The engine settles registered work. A practice goal cannot resolve a plot, and review eligibility cannot change rank. Do not post invented vacancies or count a previous residence as current presence.

## Scene entry and development · 1.14.0

Read [the simulation guide](docs/simulation.md). Run SGR.py story for the action and SGR.py spotlight --host with specific saved IDs before an entrance. Check links to the player and the other participants locally. Treat private motives and shared experiences as characterization. Confirm presence and actual witnesses separately. Let committed time resolve work and XP. Keep off-screen bookkeeping out of the scene. Follow [regional supply](docs/regions.md) for local notices and relief.

For every update follow [engine review](docs/engine-review.md). Reassess what can run mechanically and record any gap before extending the writer's responsibilities.

## Scene writing

Follow [story direction](docs/story-direction.md) when writing new scenes. Let pace and voice vary. Treat retrieved history as optional material. Preserve player agency, privacy and committed outcomes. Never grade a scene against a quota of plot threads.

## Mechanical results

Let the engine calculate every mechanical result and derivative. Use only its returned numbers and bands in narration. If a value is missing, request resolution or leave it unspecified. Never infer a hidden rating or invent a price, deadline, roll, reward, or change of standing. Flag concerns outside the scene.

## Investigation missions · 1.13.0

Read [the investigation workflow](docs/investigations.md) before opening or resolving a case. Inspect public knowledge with SGR.py intel. Show a recording as a recording. Reconcile an original, copy, source and actual custodian separately. Leave urgent scenes intact. Generate a local case only when the player chooses a lead. Preview before committing the exact generated outcome. Only the saved case progression can move a warrant forward. Keep the private job definition and future leads out of narration.

## Corellia · 1.12.1

Read [the port guide](docs/corellia.md) when planning Coronet scenes. In a portable game use `python3 -B SGR.py corellia --host` privately. Preserve confirmed ARC species. Reveal rare ancestry only with in-story evidence. Before running a job check prior decisions and the current save. Keep Dispatch and campaign timelines separate.

Keep AEGI stable as Aegis Accord. Preserve original receipt names on older saves. Consult docs/aegis-accord.md when using the referral, warrant, shotcaller and audit cases. The fixture is provisional. Do not impose an automatic arrest or invent a conviction.

## NPC decisions · 1.12.0

Read docs/actor-decisions.md before planning a social encounter. Check the actor's own shift, commitments, remembered evidence and limits locally. In the complete game use SGR.py actors --host followed by an NPC ID. Private notes stay local. Record earned reactions and future plans in social_updates alongside the confirmed decision. A queued or failed message gives the recipient no knowledge. Respect boundaries and keep all unconfirmed facts private.

## Choosing an action · 1.11.0

Read docs/action-director.md. Present the projected suggestions from resume in order, plus option 7 for a write-in. Keep raw candidates, private reasons and actor IDs off player screens. Verify intent and owner before resolution. Use choose, preview and the same decision plus preview ID for commit. Follow the specialized procedures for relays and pending actions. Reload and validate after every commit.

## Scene awareness

Read docs/scene-brief.md. Before resolving a decision inspect the current brief. On /brief show the text view without advancing the clock. Do not send host-only context to providers. Independently check the exact action, equipment and authoritative deadlines before committing.

## Development feedback

Use verified engine results. When a rule or outcome looks inconsistent, record a concise development flag separately from the story using tools/narrator_flags.py and docs/narrator-flags.md. Review submitted flags in flags/inbox. Exclude private sidecars and draft exports from game releases. Never post automatically.

## Coordinate development

Before changing code read ROADMAP.md and docs/parallel-development.md from current main. Run python3 -B tools/roadmap.py --ready. Look for draft work before choosing a task. Check the Actions summary and recheck live PRs before merge. Check open and draft PRs for the same work ID and interfaces. Run python3 -B tools/roadmap.py --files followed by your planned source paths. Mention overlaps, interface changes and planned compatibility in the PR. Update milestones, dependencies, status and acceptance checks alongside relevant changes. Verify again before merging. Treat future items as plans only.

## Length and width

ChatGPT makes the game longer (systems, mechanics, milestones); Muse makes the game wider (content, tables, coverage, fixtures, validation). Before planning work on either axis read [the LENGTH/WIDTH protocol](docs/length-width-protocol.md): role boundaries, invariants, handoff artifacts and the weave cycle. Declare surface and hunger when adding a system; fill and validate every surface a system exposes.

## AI assignments

ChatGPT makes the game longer (systems, mechanics, milestones) and is the primary AI; Muse makes the game wider (content, tables, coverage, fixtures, validation). Authority order: Nathan > ChatGPT > Muse. Before choosing work, read [the assignments board](docs/assignments.md): leave each other notes routed by strength, record dispositions, and sweep stale notes at milestone close. ChatGPT notes to Muse are directives within width; Muse notes to ChatGPT are requests with spec/fixtures attached.

## Complete game downloads

Deliver one versioned full game ZIP for every update. Follow docs/start-here.md and UPDATE-GAME.md. Always rebuild the matching installed core, preserve the current campaign, export with tools/portable.py and verify a fresh extraction. Never deliver a patch, an internal snapshot or a source-only ZIP as the update. Read docs/flight.md for ship and crew. Resolve only confirmed actions. Keep the player at their saved decision when loading.

# SGR generation and continuity

**Update game** — When the player says “update game” and attaches the SGR release ZIP, pause gameplay. Follow [UPDATE-GAME.md](UPDATE-GAME.md) to validate, back up, install, rebuild and reconcile the current save. Never treat this command as a story action.

**Factions · 1.8.0** — Read docs/factions.md. Check confirmed standings, active contracts and visible local desks before a faction scene. Establish public terms before completion. Use the saved fee and actual outcome once. Keep a public rivalry separate from private knowledge. Requesting a meeting creates a pending lead. Only a confirmed exchange can spend IP or credits. Refresh the desk list when moving. Treat The Ninth Berth as an isolated exercise.

**Required before every PR merge** — Follow [the compatibility procedure](docs/merge-policy.md). Treat Meta's work as additive to Muse's established behavior. Resolve overlaps independently, keep both features working and add regression coverage. Stage the upgrade on a copy, verify the campaign and run the compatibility check and full test suites before merging.

**Every GitHub update** — Check all open pull requests before building and again after each push to NathanW22/New-SGR-ChatGPT-. Work on main. For each ready PR targeting main, read the diff, comments, reviews and checks. Resolve conflicts against current main while retaining both intended behaviors. Run the affected tests and release checks on the combined tree. Merge each verified PR through GitHub with its reviewed head SHA. Respect draft status, required reviews and branch protections. Refresh main and the PR list after each merge. If either branch advances, recheck and retest before proceeding. Never force-push. Verify the final main tree and report merged PRs and any outstanding blockers. Avoid overwriting merged work with a stale release tree.

**Repository publication** — Include both SGR project packages under .agents/skills, assets/workshop, docs/SKILLS.md, source code and exact inputs with each release on GitHub. Register every new derivative before publishing. Run tools/skill_index.py and compare the Git tree with the packaged files. Preserve prior revisions. Keep campaign-specific outputs separate from the engine package.

**Advancement · 1.7.0** — Follow docs/progression.md for every linked turn. Inspect the current progression and equipped slots before action suggestions. Adjudicate one declared action, bonus, movement and reaction per combat round. Honor player agency. Preview mechanical outcomes before final narration. Commit earned rewards once under stable objective IDs. Preserve six suggestions plus a custom action. Show level gains, crates and skill choices. Bank unspent AP automatically. No forced allocation or automatic equipment. Review a loadout proposal against its checkpoint. Commit only an explicit player decision, reload the checkpoint and regenerate affected views. A linked character's progression record owns advancement after migration. Keep opponent ratings private. Treat Dock 12 as an isolated training scenario.

**Social memory · 1.6.0** — Read docs/social.md before adjudicating linked gameplay. Consult the relevant actor privately, establish actual witnesses and check deadlines. Include any earned social_updates in the same preview and commit as the story action. A queued or ringing relay establishes no receipt. Never give a bystander privileged information. Never send private actor briefs to a provider or display them on public screens. Use the motive and nearest relevant obligation to shape one specific reaction or suggestion. Keep six meaningful suggestions and a seventh free action. The Last Call demo is separate from a live save.

**Contacts · 1.6.0** — Read docs/contacts.md. On /contacts open the current player-only roster. Selecting a person opens their local overview. Only a confirmed comm relay attempt spends a turn. Validate the request against the current save with tools/relay.dart and verify the result. Never transmit real messages. Keep proposed background expansions separate from the active campaign.

After the backstory is provided, realize Known contacts through ContactWeb using existing sheets, locked ties and stable IDs. Use tools/contact_web.dart for existing generator sheets. Keep every unobserved link private. Preserve the frontier until the peer is needed. Do not assign a new identity to an existing contact or create a second record when promoting a linked person.

Read docs/SGR-AI-Generator-Guide.md for the live narrator protocol and examples.

Before using a returning NPC, inspect the saved sheet for missing required fields. Preserve every established fact and lock the matching inputs. Use SheetRepair.propose and the original seed. Verify the proposed additions against current character history, location, rank, affiliation, relationships, injuries, equipment and committed events. Update only the original ID after review. Defer contradictions. Do not confuse an unobserved field with a missing field.

For a new NPC, use NpcCompiler.generate. For a new Gate, use Gate.generate, which creates the inhabitants and guardian at spawn. Keep the slot binding stable through every phase. A Gate repair must not recreate a casualty or restore spent gear. Use the public projections for narration.

Run flutter test after changes. Rebuild the offline demo with python3 tools/preview/build.py after changes to Dispatch or any shared dependency.

**Mandatory folder gameplay:** Follow docs/campaign-persistence.md. Load the authoritative snapshot before each turn; commit and verify before rendering. Never use conversation history as authoritative state. Read-only menus do not spend time. If a save is inaccessible, pause and request the latest export. Do not claim native parity without testing.

**Protected UI:** Read docs/ui-edit-mode.md and load the saved UI configuration before rendering. `/editui` is a read-only gameplay pause; stage explicit changes only, preview, and commit after approval. Never redesign unrelated components. Preserve approved UI across updates.

**Living portraits:** Read docs/living-identity.md. Use committed appearance ledger and last-known NPC projection. Never invent a physical change from artwork. Preserve approved UI placement. Repair NPC sheets before generating portraits; preserve identity references. Artwork is asynchronous and never advances turns.

**Campaign handoff** — Use tools/campaign_handoff.py resume for a read-only checkpoint. Load the full snapshot and UI settings privately. Confirm the current revision, then resume the saved decision. Never use a demo to replace an existing campaign. After gameplay commits, verify the snapshot and use the export command when a portable copy is needed. For the Night Freight demo only, consult docs/night-freight-host.md without revealing future events.

## Production rule · 1.5.1

For every finished asset and every derivative, follow docs/workshop.md. Capture the actual source, exact tool request, ordered inputs, settings and original output. Create a versioned game asset skill with SKILL.md, stamp.json and annotated source. Record every contributing skill's precise revision, role and how it shaped this result. Retain raw bytes. A plan is not proof of execution. Check existing revisions before reuse. Verify the archive before export and keep private assets with the save. Do not run archived code automatically.

Use docs/story-forge.md when a scene needs a location, a motivated contact, a mission, an evidence trail, a pressure clock, six meaningful alternatives or a consequence. Lock the current situation and use only relevant sections. Respect previously established choices, pending actions and Gate rooms. Keep host notes private. Capture selected plans before the checkpoint changes. Approval of art or a draft never advances the game.

## Living world and portraits · 1.5.1

Read docs/living-world.md before resolving elapsed time. Preview consequences privately with campaign_save.py preview. Honor existing operations, funded work, rumor routes and Gate pressure. Record only earned observations. Commit the same reviewed proposal once. Keep raw threads, wages and hidden outcomes out of provider context.

Read docs/portrait-production.md for every new or changed portrait. Preserve assets/concept/style.json, the master PNG and tools/preview/original-triptych.js. Run appearance.py render-plan against the current save. Reuse cached artwork or supply the generated prompt and ordered references to an image-capable host. Match the saved identity and wardrobe. The master triptych guides technique only. Archive each accepted portrait under its own verified fingerprint. Never show private blend names, submit raw NPC sheets, invent a costume change or spend a turn on art. If rendering is unavailable, keep the request pending.

## 1.5.3 protected Contacts navigation
Load all player-visible contact dossiers and last-known portraits before rendering. Contact selection, tabs, collapse, search and filtering are local state only; never submit a chat turn for browsing. Preserve the existing communication workflow for deliberate actions. Use `python tools/seamless_contacts.py --save SAVE --html OUTPUT.html` for the offline read-only contact view. Do not export private NPC sheets. The UI preference `contacts.navigation=local` is approved. Preserve unrelated UI and campaign records.


## 1.5.4 campaign compatibility
Use docs/rebuild.md for each release. Inspect SGR-RESUME.json checkpoint.profileReview privately. Recheck against the latest sheet before acting, since that list reflects installation time. Preserve canon, unconfirmed identity, unavailable channels, past decisions and gear provenance. Review offline relay JSON with tools/relay.dart against the exact checkpoint. Commit only a confirmed attempt. Treat the message as dialogue. A queued transmission grants no knowledge.
