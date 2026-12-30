# NPC ambitions and independent hiring

SGR 1.15.0 · [Scene entry](simulation.md) · [Engine review](engine/1.15.0.json) · [Roadmap](../ROADMAP.md)

## What to do during play

Use the existing NPC compiler. Preserve a locked objective, occupation, stage, traits, relationships, attributes and schedule. On a clocked turn, eligible people automatically receive personal plans in their private career records. A returning actor's history takes priority over generic characterization.

In the extracted game, run these on the local host.

| Command | Purpose |
|---|---|
| `python3 -B SGR.py spotlight --host "Speak to the pilot" actor_id other_id` | Check today's cast, relevant memories, career plans and professional connections. |
| `python3 -B SGR.py ambitions --host actor_id` | Inspect one person's next step, previous milestone, objective, status, accomplishments and point allocation. Substitute the saved ID. |
| `python3 -B SGR.py ambitions demo` | Run the four-person negotiation below in an isolated temporary campaign. |
| `python3 -B SGR.py ambitions --offer < terms.json` | Validate an established commission and draft a world update for a reviewed outcome. |

The demo and inspections do not spend a turn. Use the current checkpoint. Never copy hostOnly into public prose, a remote prompt or a player-facing export. A reference in the scene does not establish attendance. Ground an observable change in what the player can see or learn.

### A return to the hiring hall

Two applicants compete twice for the same desk. One wins both jobs. On the third shift a second employer opens a lower-paying vacancy. The runner-up looks there first. The ledger now has a repeat partnership and a directional rivalry. The 400 credits the four participants started with still total 400.

If the player saw none of it, the returning worker might say *“You can keep my place in that line. I'm going upstairs.”* A glance at the other applicant may be enough. Their feelings and the decision to talk about them belong to the scene. The clock never discloses a secret or starts a confrontation.

## Personal development

All twelve objectives in the NPC compiler have three distinct exercises each. For example, someone planning a retirement can review recurring costs, price a reduced workload and draft a handover checklist. A custom goal stays intact and receives general practice. Each completed three-window training project advances one step. Each full set records a completed portfolio. A change to the saved objective replaces the current sequence without deleting XP, levels or attributes. Practice pauses during ineligible periods. Older careers retain pre-update accomplishments and points, with a new baseline for the current sequence.

The engine tracks preparatory work separately from the story resolution. Finding a person, exposing corruption, clearing a real debt or buying a house still requires evidence in the appropriate records. A completed exercise cannot manufacture a discovery or a transfer of money.

On level-up, newly earned NPC points rotate among the profession's supported attributes, up to 100. Pilots favor agility, perception and stamina. Technical roles favor intelligence, agility and stamina. The resolver accepts short and long names. Missing, ambiguous or capped attributes never receive a guessed value. The unspent balance remains banked. The engine leaves Force, corruption, player attributes, equipment and all historical points alone.

## Commission terms

A commission requires an actual NPC employer with funds, a confirmed current location and an opportunity established in the world. Do not post work to make a scene busier. Example for a separately established training job in a test campaign follows.

```json
{
  "id": "yard-calibration-01",
  "payer": "contact-0",
  "interval": 543,
  "pay": 20,
  "activity": "training",
  "trait": "Patient",
  "outcome": "The simulator was calibrated."
}
```

Replace the example values with verified terms. The interval counts game minutes from registration. The output contains a candidate world_updates.register list. Merge that list with other intended entries inside a compatible story outcome. Preview, commit and verify the whole turn. Registration creates a vacancy. Resolution rechecks affordability, eligibility, location and the shift at the due minute. A dossier residence cannot establish a current location. The job may go unfilled. An existing social contact limit blocks a match in either direction.

The engine groups openings by due minute and compares applicants before transferring credits. Workers choose one opening per round. Confidence in the payer, mutual support, fit, wage and trust influence the decision. Income goals favor pay over trait fit. Employers favor the requested trait, proven cooperation, trust, confidence and completed work. A repeated runner-up deprioritizes that desk until winning there. Unmatched applicants can try another vacancy. Stable IDs break ties. One person can win once per instant. An employer cannot use income that has yet to settle in that batch.

Only the highest unsuccessful finalist left without work is recorded per opening, at most once per applicant per instant. Two recorded losses to the same person produce a private professional rivalry. Two paid assignments between a payer and a worker establish a repeat partnership. Reciprocal recorded backing and repeated work can qualify a working alliance. A worker with three verified commissions while both parties are full members of the same faction can become eligible for a service review. This grants no clearance or rank. Do not infer personal friendship or promotion without supporting events.

## Verification and limits

The portable campaign owns these time-based decisions. Linked play reads the resulting saved state. Jobs need registration. The simulator does not seed a galaxy of invented employers or bind the player to a contract. No new story content is required on a quiet turn.

From gamesave/SGR-Core use `python3 -B -m unittest discover -s tools -p test_ambitions.py` and `python3 -B tools/population_trial.py`. The 1.15 test with 20 and 500 synthetic people produced the same two-person scene size of 2,609 bytes, including private notes. The larger run completed 5,000 exercises over 30 game days. The run does not measure a densely contested market. Separate tests compare split and long turns, orders of payment, boundaries, private links, career replacement, attribute caps, retained points and unchanged player progression.

The portable-host release record includes the exact career, schedule, social and trial sources. [Generation catalog](SKILLS.md) and [source instructions](engine-review.md) cover reuse.
