# Star Gate Runner {SGR_VERSION}

Upload this one complete ZIP in a new file-enabled chat and say **Load SGR and resume my campaign.** The archive contains private campaign details and narrator-only material. Share it only where you want those details accessible.

Before development read `gamesave/SGR-Core/docs/length-width-protocol.md`, `gamesave/SGR-Core/skills/README.md` and `gamesave/SGR-Core/docs/assignments.md`. During play use only engine results. Omit absent numbers or request resolution. Never supply the player's speech. If a result seems wrong, honor it and use optional top-level `flags` on the confirmed scene proposal. Keep the local review log out of story and exports. See `gamesave/SGR-Core/docs/narrator-flags.md`.

## 1.24.0 · Private device transfers

Use [device exchange](device-exchange.md) for Galaxy and Windows clients. Run `python3 SGR.py send Departure.sgrsave` to prepare a private copy. Compare returns with `python3 SGR.py compare Return.sgrsave`. Only an explicit `python3 SGR.py receive Return.sgrsave Continued.zip` can write a new full game. Keep the original for rollback. Hold divergent histories, preserve both branches and never choose by timestamp. All three commands leave gameplay paused.

## 1.23.0 · Compatible generators and local campaigns

Use the [versioned generator contract](../skills/generator-compat.md) for exact build names and safe restoration of missing IDs. Keep established builds and inventory intact. [Stage a verified copy](native-clients.md) with `python3 SGR.py device NEW_FOLDER` and open Local campaigns in the Flutter client. Keep a single active writer. Opening a folder or browsing offline spends no turn.

## 1.22.0 · Returning contacts

Read [the reunion contract](gamesave/SGR-Core/docs/reunions.md) before narrating a returning contact. Check private spotlight once per scene entry. The engine supplies a verified approach on the first shared turn. Keep the underlying journey private unless separately revealed. The [creation preview](gamesave/SGR-Core/docs/creation-defaults.md) offers compatible perks. Lock the class, either path or either specialty when generating an NPC. Sentient Gate occupants use the same rules.

## 1.21.0 · A way back

Use [independent journeys](gamesave/SGR-Core/docs/transit.md) to register established routes and personal commitments. NPCs with a motive and a lead can travel to the last place they met the player. Keep private travel and uncertainty intact. A possible meeting requires separate cast confirmation. Try `python3 -B SGR.py transit demo` in a portable game for four disposable histories.

Use `python3 -B SGR.py pursuits --host` privately before a reunion. For incidents at confirmed public settings use [rotation](gamesave/SGR-Core/skills/public-rotation.md). Keep six distinct suggestions and the write-in. Read the private brief only for people relevant to this scene.

## Returning contacts and public scenes

Run `python3 -B SGR.py verify` on a fresh writable extraction to restore duplicate workshop paths. Read `gamesave/SGR-Core/docs/encounters.md` for confirmed cast and the four public settings. Use private spotlight on return. Seed public opportunities only where supported during a normal action. Read `python3 -B SGR.py events` for local responses, including costs, without advancing play. Keep the PC’s objective and allow passing by.

## Save health and recovery

For a health check run `python3 -B SGR.py doctor`. If the report identifies damaged projections, use `python3 -B SGR.py recover ../SGR-recovered.zip`. Extract separately and verify before resuming. A failed snapshot or pending writer stops recovery. Never commit inferred turns. See `gamesave/SGR-Core/docs/recovery.md`.

## Menus and campaign copies

For /intel, /galaxy, /missions, /ship or /history use `python3 -B SGR.py views NAME` with the requested name. Show only that view. No action, time or save change. Use `pack` for complete ChatGPT game copies. For an existing linked installation see `gamesave/SGR-Core/docs/parity-matrix.md` before using transfer or restore.

## Which route am I on?

- **Resuming** (you have a campaign ZIP or `gamesave/` folder): extract to a
  fresh directory, run `python3 -B SGR.py verify` then
  `python3 -B SGR.py resume` from the extracted root, and continue at the
  saved decision. Never silently start a new game over a save.
- **Fresh start** (no campaign yet): there is no campaign to resume, so do
  not invent one from chat history. Start from the complete game ZIP (or a
  release extraction), create the character through the game's opening
  flow, and let the first commit create the `gamesave/` snapshot; from
  then on the resume route above applies. For an isolated practice run,
  `python3 tools/demo_campaign.py /new/path/gamesave` creates a demo save
  in a new destination — it is not your campaign and must never replace
  one.
- **`SGR.py` truth:** `SGR.py` exists only inside the portable game ZIP
  (it is `tools/chat_entry.py` packaged at the ZIP root by
  `tools/portable.py`). In a source checkout there is no `SGR.py`; use the
  `tools/*.py` commands directly (see
  [campaign persistence](gamesave/SGR-Core/docs/campaign-persistence.md)).
  Docs that invoke `SGR.py` assume the extracted ZIP root.

## Living portraits

Consult [portrait continuity](gamesave/SGR-Core/docs/portrait-continuity.md) for equipment, visible injury, recovery or disguise changes. Run `python3 -B SGR.py portrait` for the player or add the known subject ID. Reuse verified art and keep pending requests private. On development updates follow [main verification](gamesave/SGR-Core/docs/merge-policy.md).

## NPC ambitions

Read [the career guide](gamesave/SGR-Core/docs/ambitions.md) for a returning NPC or an actual work opportunity. Use `python3 -B SGR.py ambitions demo` for a separate test. Skip this during a normal load.

## When a character enters

Read [NPC journeys and scene entry](gamesave/SGR-Core/docs/simulation.md). Use `python3 -B SGR.py spotlight --host "player action" actor_id` locally with real NPC IDs. A name in conversation does not establish that someone is present. Let the engine settle off-screen work and [regional supply](gamesave/SGR-Core/docs/regions.md) at commit. Keep private notes and unrelated people out of the story.

## Intelligence

Read the current casebook with `python3 -B SGR.py intel`. Open the Casebook HTML in exports for the saved snapshot. The separate SGR-Casebook.html under gamesave/SGR-Core/docs is a practice file. For new missions follow gamesave/SGR-Core/docs/investigations.md. Do not open a case or spend a turn during load.

## Development

For development read ROADMAP.md in this ZIP and check the [live roadmap](https://github.com/NathanW22/New-SGR-ChatGPT-/blob/main/ROADMAP.md) and open PRs for later changes. Run the planning command from gamesave/SGR-Core. Gameplay requires no network access.

## First load

Use a fresh directory. Inspect the archive and run only trusted code. A Linux x86-64 file workspace with Python 3.11+ and permission to execute the bundled host supports the included generators offline. No GitHub login, earlier chat or second download is needed. From the extracted root run

```
python3 -B SGR.py verify
python3 -B SGR.py resume
```

Read `gamesave/SGR-Core/AGENTS.md` and `gamesave/SGR-Core/docs/campaign-persistence.md`. The current `gamesave/campaign_state.json` and committed `gamesave/ui/ui_state.json` govern play. CONTENTS.json and RESUME.json describe the exported instant. Verify these once on fresh extraction. After valid changes use resume against the living save. Stop on missing or contradictory state. Never silently start a new game or advance time to catch up. If file execution is unavailable, the resume card supports inspection only. Explain the limitation before taking an action.

Show the saved scene at the current decision in the approved layout. Preserve its header, stats, known images, collapsible menus and six projected suggestions in order. Offer **7. Write your own action**. Keep secrets and unobserved relationships out of public views. Open Contacts and Loadout from exports for this checkpoint. Their buttons draft requests. Review and resolve only the player's confirmed choices through the live folder. Menu inspection and /editui do not spend turns.

## Consequences before prose

Read [the engine workflow](gamesave/SGR-Core/docs/consequences.md). For a confirmed PC betrayal use the betrayal draft with the harmed party and actual witnesses only. Request effects for the relevant actor before writing. The engine handles the web, penalties and subsequent deliveries. Never calculate them yourself or expose private reactions.

## Before writing a new scene

Use the [writing guide](gamesave/SGR-Core/docs/story-direction.md). Run `python3 -B SGR.py story "player action"` privately for optional memories. Let dialogue, pace and local detail grow from the player's move. Use only relevant systems. Keep all mechanics and visibility checks. No callback is required. Resume existing scenes verbatim.

## Scene awareness

Resume includes a read-only decision brief. On /brief run `python3 -B SGR.py brief --text`. Read gamesave/SGR-Core/docs/scene-brief.md before resolving actions. Keep host-only data private. Treat the original departure window as an estimate. Verify unconfirmed equipment before use. Never change saved suggestions merely by loading.

## NPC decisions

Read gamesave/SGR-Core/docs/actor-decisions.md. Privately review `python3 -B SGR.py actors --host` with the specific NPC ID before using someone's schedule or contacts. Keep internal actor IDs and all private plans off player screens. Only the campaign clock advances a recorded plan. Treat delivery and witnessed reactions as separate events.

## Play and transfer

Use `python3 -B SGR.py ship` to inspect the freighter. See the installed docs/flight.md. For play follow the installed proposal protocol. Read gamesave/SGR-Core/docs/action-director.md. Run `python3 -B SGR.py choices` and `python3 -B SGR.py choose 5` for a numbered selection or `python3 -B SGR.py choose 7 "your action"` for a write-in. Use the player’s actual selection. Add the reviewed outcome to the decision and include its preview ID after the proposal filename on commit. For older record proposals omit PREVIEW_ID. Use one unique action ID and the current revision. Run the following with the same reviewed proposal, committing only once for an authorized action.

```
python3 -B SGR.py preview action.json
python3 -B SGR.py commit action.json PREVIEW_ID
python3 -B SGR.py resume
python3 -B SGR.py campaign_check
```

Make a new complete download after play or updates. Choose an unused path outside gamesave. Extract it to a separate location, verify it and check that resume returns the latest checkpoint before handing it over.

```
python3 -B SGR.py pack SGR-{SGR_VERSION}-turn-006.zip
```

Always deliver one full game archive. Keep engine-only staging files and internal snapshots out of player downloads. If the player explicitly says **update game** with another save active, follow the new core's UPDATE-GAME.md in a separate directory. Preserve the active campaign and import only the incoming engine.

## Tools and reproducibility

The core includes source, tests, references, linked mechanics, generator catalogs, historical recipes, art, portable host and offline HTML tools. Try `python3 -B SGR.py generate --engine < gamesave/SGR-Core/examples/dathomir.json` for a standalone example. Beside that NPC/Gate generator, the Gear Browser generator (`tools/gear_browser_export.py` in the core, example `examples/gear_browser.json`) regenerates the gear dataset and loot pools from the pinned sheet export and rolls seeded loot previews (`--options`, `--roll SEED [--tier T] [--pool all|SHEET]`, `--check`); a roll is read-only and grants nothing. The launcher also supports contacts, relay, contact_web, contact_network and story_forge. Use the same arguments and JSON inputs as the corresponding Dart tools. The launcher supplies the save for contacts, relay and story_forge. Keep host output private. Use docs/SGR-Flight-Deck.html inside the core for a disposable exercise.

Replay saved images and stored prose directly. The same checkpoint, seed and inputs reproduce mechanical results. New model narration, new art and chat rendering may vary. Image synthesis and rebuilding native Flutter applications require their own tools. No provider credentials or chat history are bundled.
