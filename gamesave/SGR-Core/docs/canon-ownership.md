# Canon item ownership and attunement (A-025)

Nathan hard rules (2026-12-30): canon items belong to their NPC.
All prequel canon characters' lightsabers and iconic gear are
automatically S tier. A canon item can be purchased only if its
owner sold it (rare, story/disposition-gated) or it was taken after
the owner's death and resold on the black market with recorded
provenance. Canon items never appear as vendor stock, loot-pool
entries, crafting results, starting kits, quest rewards, enemy
drops, faction loadouts or Aegis issue.

## Roster and sets

`test/fixtures/canon_ownership.v1.json` (`canon.ownership.v1`) is
the ownership record: 29 canon/Legends NPCs in the seed, 61
seed-owned items (minimum two current iconic items per NPC), and
40 historical/offscreen/future canon-owner items whose owners are
not invented as seed NPCs. Every one of the 101 items is S tier and
carries exactly three owner enhancements — temperament, mastery,
signature — as engine tokens. Gear/mod sheet `Buff_Effect_Engine`
fields carry the same three tokens.

Each seed canon NPC has an owner set: every current owner-bound
item for that NPC. Equipping/carrying the full set grants the
owner's attunement bonus token and unlocks an attunement track
(0–100, engine-calculated from equipped time, meditation and
owner-aligned choices; thresholds 25/50/75/100). Future-form items
(Ahsoka's white shotos and Rebel wrap) are owner-linked but
`locked_unavailable` in the seed era; her Padawan shoto pair and
wrap are the current set. The Darksaber is contested/offscreen
custody (Pre Vizsla), not assigned to Bo-Katan or Maul without a
custody event. The sealed future-identity hilt has no owner NPC
link and sealed display/lore.

## Acquisition

- `owner_sale`: owner alive, consent event, disposition gate; rare.
- `owner_death_loot`: owner death event plus loot receipt.
- `black_market_resale`: only downstream of a recorded
  `owner_death_loot`, `owner_sale` or `theft` provenance event,
  with seller custody record, heat at least 4 and Aegis flag.
  Price is engine-calculated from a price band; the narrator never
  invents credits. No provenance event means no listing.
- `theft`: transfer with witness/evidence record; heat and Aegis
  attention follow.
- `gift_bequest`: story-gated owner consent.
- `hand_placed_discovery`: historical relics only, at hand-placed
  sites with custody records; never random pools.

## Attunement, meditation and Force ghost contact

Full-set attunement can produce owner impressions. Meditation with
intent to reach the owner uses the fixture event table: deceased
Force-user owners may produce a vision or, at high attunement, a
possible visit; living owners produce echo/impression only;
non-Force owners produce memory echo only. Dark-side owners
produce whisper/temptation outcomes. Corruption itself — artifact
corruption scale, portrait changes, NPC reactions, and the 100%
whisper/cold/hopelessness aura — is defined by the parallel
artifact-corruption work and referenced here, not duplicated;
attunement may feed that scale by engine result.

## Sheet state and integration

Sheets live (verified read-back): Weapons 249, Armor 104,
Accessories 90, Crafting 467. Forty-four owner-bound rows were
created; Padmé Amidala's Naboo Royal Gown was re-tiered A→S and
assigned to SEN001; the named-crystal crafting recipe is absent
from the live crafting sheet. Registry/pool regeneration, the
pinned sheet export, death/sale/market wiring, attunement state
and ghost-event resolution are ChatGPT LENGTH work (A-025).

## Release review for 1.20.1

This is provisional data. BM005 correctly rejects resale while the contested item remains locked. Both legion signatures use the same letter-prefixed token as their set. The reviewed gear revision applies the explicit S-tier change for CLO-6034 and deletes the two retired crafting routes. The 44 additional proposed equipment rows still need a complete sheet export and comparison before import. No owner transfer, aura, attunement or live equipment grant occurs here.
