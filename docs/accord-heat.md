# Accord heat · wanted, witnesses and response

Design record for `test/fixtures/accord_heat.v1.json` (`accord.heat.v1`,
board A-028). Provisional data until the receiving code exists; the
engine calculates every number and the narrator receives band,
responders and search state as results.

## Why this exists

Heat values were scattered with no scale: a black-market heat floor
of 4, a consumed-corruption aura at heat +5, a vendor gate named
`introduction_or_heat`. All three read as indices on an implicit
0–5 band scale. This fixture defines the scale and reconciles them
by a ×10 rescale: black-market floor **40** (wanted band), aura
**+50 with floor 70** (sealed hunt), open vendors close at wanted
(25+), black market opens at noted (1+) with an introduction.

## Three tracks

- **Immediate heat** 0–100: how hard the Accord is looking *right
  now*, here. Decays only with line of sight broken and outside the
  search radius; leaving the jurisdiction stands local response down
  and converts half the heat to notoriety.
- **Notoriety** 0–100: how known the face is. Drives poster level,
  witness recognition and hunter interest. Decays slowly, never
  while a serious bounty is unpaid.
- **Bounty credits**: persistent until paid, served, or sealed.
  Bounty hunters work the poster independently of the Accord, under
  the same alive contract, paid on live remand and docked for
  injuries.

## Bands

| Band | Heat | Response | Search | Decay/hr unseen |
| --- | ---: | --- | ---: | ---: |
| clear | 0 | none | — | — |
| noted | 1–9 | observe | 150 m | 6 |
| inquiry | 10–24 | patrol inquiry | 400 m | 4 |
| wanted | 25–44 | Accord field agents | 1.2 km | 3 |
| hunted | 45–69 | strike team | 4 km | 2 |
| sealed_hunt | 70–89 | named hunters | 12 km | 1 |
| aurek_manhunt | 90–100 | hunters + Republic liaison | 40 km | 1 |

Decay never accelerates as the band rises — the hotter it is, the
longer it stays hot. Surrender is offered on record at every band;
alive is the contract.

## Witnesses make heat

Unwitnessed crime creates **zero** immediate heat. Evidence left
behind creates a cold case that can surface later at half heat.
Witnessed crime computes:

```
heat = round(base_heat × witness_reliability × jurisdiction_multiplier
             × (1 − disguise))  [×1.25 if evidence left]
       + min(repeat_offender × 5, 20), clamped 0–100, offense floor applies
```

Seven witness types run from civilian (reliability 0.6, 25-minute
report delay, interceptable) through droid and sensor recordings to
the corruption aura itself: a passive witness that cannot be
intercepted, bribed or outrun, which is why 100% corruption floors
at sealed hunt. Heat locks in when a report is delivered; before
that, intercepting the witness — by persuasion, payment, or worse —
is a real option with its own offenses attached (witness
intimidation, witness harm, the hardest answer in the table).

## Jurisdiction is geography

The same murder is a different problem in Republic core space
(×1.2, five-minute response, automatic extradition) than in Hutt
space (×0.5, ninety minutes, extradition refused unless paid, bribe
susceptibility 0.9). Mandalorian space honors surrender terms and
contracts; the unclaimed frontier barely answers at all, which cuts
both ways when the poster travels further than the patrol does.

## Getting clear

Break line of sight and the search radius shrinks; hide and decay
doubles until discovery; change disguise and identification drops a
step until close inspection or Force sense; leave the jurisdiction
and local heat converts to notoriety; surrender and heat zeroes
into custody evaluation with cooperation credit; pay the bounty and
notoriety halves; bribe only through the six named corruption hooks,
each success arming its audit trigger, each failure adding a bribery
offense. Repeat offenders accumulate: +5 heat per prior, poster
levels climb, and the evaluation scores remember what the heat
forgot.

## Wiring (ChatGPT, LENGTH)

Heat/notoriety/bounty state, witness report timers, responder
spawning by band, poster generation from `wanted_poster_fields`,
bribe/bounty verbs, and adoption of floors 40/70 in the A-025
black-market and A-026 aura fixtures at integration. Golden cases
GH001–GH012 pin the formula; the validator recomputes them.

## Version boundary

A-025 through A-027 retain the original five-step units. The validator maps those values once to the A-028 scale. An ordinary protected resale has a floor of 40, a priceless resale requires 50 and the aura adds 50 with an exposure floor of 70. Do not multiply native A-028 values a second time. These checks apply to proposals only. No saved bounty, status or custody changes during installation.
