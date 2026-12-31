# Gate Dispatch • implementation notes

## Source decisions

The design uses the supplied 03 Factions & World History master, including the public gates rules following the end marker. The 19 IDs retain separate interests, competing wings, methods, publicity and risk tolerances. NOCT uses The Hollow Veil. A crew can carry a different operational objective from its briefing. For example, late compromised Aegis missions can install an anchor under a containment order. Motive weights, payouts, local institutions and numerical balancing are prototype choices. The old masters and existing character saves remain unchanged.

06 Locations provides homes, enemy families and control tactics. The 27 settings cover all 21 planets, three moons, one station and two regions. Etti IV and Raxus Prime use added civic themes and existing droid families. Named sub-sites, hidden houses and the Signature Gate are intentionally outside the public landing list. The dispatch exercise lets you choose rank and bleed. It uses E through S from 04, with night beginning at 18:00 and ending at 06:00. Travel to a new port takes a test day. Ranks, terrain counters, guard strength, crew size, focus, study and charged relic use affect attrition. The original opposed-roll combat lab is separate. Relics currently share a defensive effect and corruption cost. Boss names and terrains vary, while trait-specific combat remains unfinished.

## How the simulation works

Each market has its own supplier, input inventory, local output, capacity, wage, prices and treasury. Daily processing reserves freight from yesterday’s stock before updating markets. Low stocks trigger substitute production. Local taxes and transaction fees fund services, with skimming, political patronage, repair capacity and faction budgets. Galactic inventory pressure affects prices and service costs. An audit requires prior evidence against the same commissioner. The commissioner is an invented local official. Political corruption and personal Force corruption are distinct. Other leaders, elections, full firm balance sheets and household simulation are outside this version.

Every second day a remote crew can act at another site. Standing aside at a gate also lets a rival act. These jobs affect route damage, stock, reserves, research capacity, public funds or the Wound. A baseline soak runs markets alone. Travel in the game includes the remote jobs.

Reports carry immutable source, origin, day, path and credibility. A freight report cannot reach a second world until another day passes. Dispatch, broker, smuggler and archive routes have different delays and losses. High corruption can suppress official audit dispatches. A signed copy can restore credibility. A faction reacts once per verified account after it reaches a listener. Reports age off the board while the source remains in the history. Low-confidence copies are marked unconfirmed. There is no generated false testimony yet.

The 211 roster entries have a daily activity function. Generic outpost contacts acquire eight visible stats, hidden attributes, derived pools, gear, bonds, history, a personal objective and a schedule on promotion. A recruited worker can travel with you. An inquiry witness can stay home. The integrated narrator nomination is optional and validates the existing contact ID. Persistent commands are replayed on load. This is version 1 of the demo save. Future rules changes require a migration or frozen replay semantics.

## Timeline and verification

The timeline lab exposes spoilers for 28 named roster entries, including continuity variants and four prior losses. It is a developer inspection screen. No source gives hour-by-hour schedules for the whole cast. Duties, travel estimates, the Day 96–99 staging, a Day 100 midnight signal, and unconfirmed placements are SGR modeling choices. Unverified entries are identified separately. Prior losses take precedence over older conflicting active roster entries. Utapau and the transport are schedule locations only. Original SGR gate material and published continuity still diverge elsewhere.

The six scripted interventions require a previous clear and appropriate place and time. An intervention creates a dated route change. The prisoner transport affects three occupants together. The wider causal consequences of saving a character, alternate political histories, unscripted narrator intervention and post-purge campaigns remain unfinished. The social narrator estimates shifts at six turns per hour. Its text is not a validated state transition.

Primary continuity references include the [film story gallery](https://www.starwars.com/films/star-wars-episode-3-revenge-of-the-sith-story-gallery), [Shattered](https://www.starwars.com/series/clone-wars/shattered-episode-guide), [Maul](https://www.starwars.com/databank/Maul), [Kashyyyk](https://www.starwars.com/databank/kashyyyk), [Felucia](https://www.starwars.com/databank/Felucia), [the Jedi Temple](https://www.starwars.com/databank/jedi-temple) and [the Invisible Hand](https://www.starwars.com/databank/invisible-hand).

Flutter tests cover 648 combinations of place, rank, bleed and light, roster routines, delayed reports, censorship, evidence, continuity, alternate routes, desktop SQLite through a phone-sized test surface, and the older mechanics. Browser testing exercised an offline run at 390 and 1280 pixels, save and reload, and a Day 100 record. Native device builds and live provider calls were not tested. There is no cloud sync or cross-player import.

See [Corellia](corellia.md) for the Coronet shift board and its replay rules.
