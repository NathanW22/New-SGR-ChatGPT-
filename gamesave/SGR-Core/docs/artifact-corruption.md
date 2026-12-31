# Artifact corruption · buffs, portraits, reactions and the 100% aura (A-026)

> Stamp: last reviewed against main 1.20.0+38, 2026-12-30.
> Nathan directive, 2026-12-30: artifacts provide 1–2 buffs and a
> slow corruption effect; portraits show corruption; other NPCs
> notice, point it out and react; at 100% corruption, people nearby
> hear Sith whispers, feel physical cold, and carry a sadness and
> hopelessness aura.

The machine-readable contract is
`test/fixtures/artifact_corruption.v1.json`
(`artifact.corruption.v1`), checked by
`artifact_corruption_errors()` against
`test/fixtures/artifact_provenance.v2.json`. The canonical sheet is
`SGR_Sith_Artifacts` schema v3. No engine verb reads either fixture
yet; corruption tick, portrait rendering and NPC reaction emission
are LENGTH wiring for ChatGPT.

## Buffs: 75 artifacts, 150 tokens, never a third

Schema v3 renames `Effect` to `Buffs` and adds `CorruptionRate`
(20 columns). Every artifact carries **exactly two** distinct
engine-token buffs in the supplied roster, inside Nathan's 1–2 cap:
75/75 rows, 150 tokens. The three S rows that previously carried a
third token keep the two that best express provenance and maker
intent:

- ART-0001 Heart of the Ilum Deep:
  `channel:force:3|sense:kyber:3`
- ART-0071 Mask of Revan:
  `conceal:identity:3|rally:followers:3`
- ART-0074 Ichor Heart of the First Clan Mother:
  `heal:ichor:4d4|ward:clan:3`

The validator fails a third buff, a duplicate buff pair, and any
profile whose buffs drift from the canonical artifact row.

## Corruption is slow, conditional and provenance-gated

Corruption remains provenance-based (A-007). Source, custody chain
and maker intent are required before any corruption effect exists.
Only **32/75** artifacts can corrupt, and only when their named
`drift_if_<condition>` is met as a witnessed, engine-recorded
choice. **43/75 are benign**, including Sith-provenance ART-0011
and ART-0043; 19 conditional rows are non-Sith. Sith provenance is
not automatic corruption.

`CorruptionRate` is `none` on every benign row. Conditional rows
derive their rate class from tier:

| Tier | Rate | Conditional rows | Trigger gain | Sustained gain |
| --- | --- | ---: | ---: | ---: |
| D | `faint` | 5 | 2 | 1/week |
| C | `steady` | 8 | 3 | 2/week |
| B | `hungry` | 9 | 4 | 3/week |
| A | `ravenous` | 6 | 6 | 5/week |
| S | `devouring` | 4 | 8 | 7/week |

Maker intent modifies trigger gain: dominate/weaponize/bind +1;
protect/heal −1 (minimum 1); all other intents +0. Sustained gain
requires attunement and the condition pattern continuing. Unsealed
A/S artifacts add 1/week proximity gain after attunement; sealed
containment always blocks proximity gain. Unattuned possession
gains 0. Multiple conditional artifacts use the highest rate plus
1 per additional artifact, capped at +3.

Resistance is percentage-based and engine-calculated: light anchor
−25%, daily meditation −20%, practiced attunement −10%, mastered
attunement −25%, warded containment −50%, witnessed refusal −100%;
dark lean +15%, dark committed +30%, new attunement +10%.

Decay and removal paths are tabled in the fixture: separation,
meditation plus restitution, guided purification, severance,
Aegis Accord containment, artifact destruction, stage-five
recovery, and scar floors (10 after reaching 75, 25 after reaching
100, until story purification). At 100, decay does not begin until
severance or guided purification brings the bearer below 100.

## Thresholds, portraits and narrator cards

| Stage | Corruption | Name | Portrait change | Social pressure |
| ---: | ---: | --- | --- | --- |
| 0 | 0 | untouched | identity portrait unchanged | ordinary |
| 1 | 1–24 | touched | tired focus, slight warmth loss, guarded hand, darker artifact side | intimates notice |
| 2 | 25–49 | marked | iris-rim change, pallor/veining, possessive posture, held shadow | acquaintances comment |
| 3 | 50–74 | shadowed | unmistakable eye colour, ashen/ichor discoloration, territorial bearing, pooled shadow | public alarm |
| 4 | 75–99 | hollowed | burning/hollow eyes, severe pallor, predatory stillness, breath fog | intervention, exploitation or report |
| 5 | 100 | consumed | transformed gaze, corpse/ichor pallor, sovereign stillness, reaching shadow | flight, intervention or worship |

Every stage carries four portrait channels — **eyes, skin,
posture, shadow** — for 24 descriptors total. Species adaptation
preserves anatomy, markings, scars and cultural marks; pallor and
eye change translate through fur, scales, chitin, native eye
structure, or the species' own stress signs. Masked and helmeted
subjects show posture, shadow and breath only. Hidden corruption
updates the portrait on observation, not on the hidden tick,
matching portrait continuity.

Each stage also carries a narrator card (voice, cues, never
rules). Six event cards cover attunement, corruption trigger,
threshold crossing, NPC notice, the 100% aura and recovery.
Corruption never writes player-character speech or choices; it is
scene pressure with engine-supplied numbers.

## NPC notice and reaction matrix

The fixture resolves **1,440 combinations**: 24 factions × 5
visible stages (1–5) × 4 relationships (intimate, ally, neutral,
hostile) × 3 Force-sensitivity bands (none, untrained sensitive,
trained). It stores 120 faction-stage cells plus relationship and
sensitivity modifiers; the validator proves exact coverage.

Examples of the intended spread:

- Jedi confront with compassion and offer Temple aid; Sith test
  and tempt; Nightsisters read the ichor and offer a binding rite.
- Mandalorians judge by conduct and demand oath or separation;
  Hutt Cartel prices leverage; Black Sun catalogs weakness;
  Merchants' Guild refuses close trade.
- Aegis Accord evaluates and documents from stage 1, opens a
  provenance case as visibility rises, and detains for evaluation
  at high stages. Every faction's stage 4–5 cell reports to the
  Accord, even when its first move is exploitation or flight.
- Intimates plead privately and intervene personally; allies
  comment directly; neutrals distance or report; hostiles accuse,
  exploit, attack or report. Trained sensitives identify source
  and stage band; untrained sensitives feel dreams, cold and dread;
  non-sensitives read physical and social signs.

## The 100% aura

At exactly 100 corruption, the bearer emits
`aura:sith_whispers`, `aura:physical_cold`, `aura:sadness` and
`aura:hopelessness` in three radius bands:

| Band | Radius | Witness experience |
| --- | ---: | --- |
| intimate | 0–3 m | whispers clear, severe cold, strong sadness/hopelessness |
| near | 3–12 m | whispers audible, clear cold and despair |
| room | 12–30 m | whispers at hearing's edge, faint cold and despair |

Witness effects include morale and concentration penalties, dream
echo, a Force-sense cold spot, animals fleeing or cowering, and
practical lights dimming or flickering. Whispers stop outside the
radius; cold lingers one scene, dreams one night for intimate-band
witnesses, hopelessness until rest or a support scene.

Aegis Accord response: trained-witness or sensor confirmation
opens automatic case review, heat +5, custody floor Aurek, sealed
custody when the artifact is Aurek-Sealed or there is witness harm,
refused separation, public panic or death. Doctrine remains
**separate bearer and artifact, alive first**.

## Golden cases and wiring request

24 golden cases (AC001–AC024) pin benign Sith rows, non-Sith
conditional drift, sealed containment, threshold crossings at
25/50/75/100, resistance and susceptibility, decay, severance,
aura witnesses, Accord confirmation, reaction examples, and the
distinction between an in-world witness and an engine-recorded
choice.

ChatGPT wiring (A-026): (1) persisted corruption track and tick
order; (2) artifact attunement/buff application capped at two;
(3) portrait stage selection on observation; (4) NPC notice checks
and reaction emission from the matrix; (5) 100% aura radius,
witness effects and Accord heat/custody escalation; (6) decay,
severance and scar-floor state. Amend or override freely; Nathan
retains canon, tuning and scope.
