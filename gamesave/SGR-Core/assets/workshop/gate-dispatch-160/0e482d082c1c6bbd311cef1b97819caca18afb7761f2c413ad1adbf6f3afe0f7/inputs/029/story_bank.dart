/// One case binds locations, physical evidence, pressure and repercussions.
/// Before the first divider: a player-facing attempt. After it: a private cost.
const cases = {
  'port': {
    'title': 'The second boarding',
    'locations': [
      'Nar Shaddaa · Passenger gantry',
      'Corellia · Transfer concourse'
    ],
    'details': [
      'A boarding chime repeats with one note missing.',
      'A warm boarding slip curls against the grille.',
      'A route lamp makes the wet floor look a mile deep.'
    ],
    'beat':
        'The departure board counts one passenger twice. On the second line, the destination has been replaced by a time of death.',
    'object': 'the doubled boarding slip',
    'actor': 'Courier',
    'line':
        'I watched her board. I was holding her bag when the other one asked for it.',
    'goal': 'Learn why two travelers share one departure record.',
    'tests': [
      'Compare the gate punches under a raking light.',
      'Ask each queue which hand carried the bag.'
    ],
    'truths': [
      'A witness borrowed a dead traveler’s credentials to reach a hearing.',
      'A transit clerk records one person twice to move an unnamed prisoner in the empty seat.'
    ],
    'faction': 'Transit control',
    'stages': [
      'The last boarding bell sounds.',
      'The concourse doors close.',
      'The shuttle leaves its clamp.'
    ],
    'fallback':
        'The lost luggage desk still has the bag and a claim ticket with two signatures.',
    'reward': 'A route into the records office through the baggage corridor.',
    'actions': [
      '🔎 Compare the two punches before the ink dries.|The slip may tear at the second punch.',
      '💬 Ask the courier to describe the second traveler without offering a name.|The courier wants a promise of anonymity.',
      '🛡️ Get the bystanders clear of the boarding lane.|The queue will remember who intervened.',
      '🪙 Offer to cover a missed fare in exchange for a fresh witness account.|Check available credits before offering a sum.',
      '⚡ Call for a departure hold over the public channel.|Both travelers will hear the warning.',
      '👁️ Let boarding continue and watch who collects the unattended bag.|The shuttle may leave before anyone answers.'
    ]
  },
  'frontier': {
    'title': 'The price of rain',
    'locations': ['Tatooine · Vapor farm', 'Outer Rim · Reservoir steps'],
    'details': [
      'The air tastes of copper.',
      'Children have tied cups to the fence with wire.',
      'The pump knocks once every nine breaths.'
    ],
    'beat':
        'The last pump is running backwards. Clear water climbs out of the ration trough and vanishes under the clinic wall.',
    'object': 'the brass valve collar',
    'actor': 'Mechanic',
    'line': 'If you stop it, stay here long enough to hear what stops with it.',
    'goal': 'Trace the water before the ration line runs dry.',
    'tests': [
      'Feel which return pipe warms first.',
      'Compare the collar scratches with the clinic shift ledger.'
    ],
    'truths': [
      'The clinic is cooling an unlicensed surgical unit during an emergency.',
      'The relief crew is flushing a contaminated tank before the evening draw.'
    ],
    'faction': 'Water council',
    'stages': [
      'The trough drops below its fill mark.',
      'The last public tap sputters.',
      'A guard chains the pump housing.'
    ],
    'fallback': 'A wet wheel track leads from the clinic to a second cistern.',
    'reward': 'Access to a maintenance tunnel under the settlement.',
    'actions': [
      '🔎 Follow the warmth in the return pipe.|The pipe disappears beneath the clinic.',
      '💬 Ask the mechanic which sound to listen for.|They need a quiet moment away from the crowd.',
      '🛡️ Organize the waiting families around the remaining water.|A place in line becomes politically valuable.',
      '🤝 Offer labor in exchange for a look inside the pump house.|Repairs could consume the next hour.',
      '⚡ Try to slow the return valve one notch.|Watch for a change in the clinic before closing it further.',
      '👁️ Let the pump run while you time its uneven strokes.|The water level keeps dropping.'
    ]
  },
  'court': {
    'title': 'A vote in mourning',
    'locations': ['Coruscant · Treaty gallery', 'Alderaan · Delegates’ hall'],
    'details': [
      'The translation headsets hum out of tune.',
      'Someone has folded a black ribbon into a perfect square.',
      'A glass of water trembles on the vacant desk.'
    ],
    'beat':
        'A black ribbon marks the dead ambassador’s chair. When the vote opens, its lamp lights first.',
    'object': 'the voting lamp',
    'actor': 'Translator',
    'line': 'Everyone heard a yes. I translated a question.',
    'goal': 'Determine who controls the vacant seat before the tally closes.',
    'tests': [
      'Compare the delay between the original feed and the translation.',
      'Check which cable carries a pulse into the desk.'
    ],
    'truths': [
      'A concealed successor is exercising a lawful proxy under threat.',
      'The chair is replaying a vote from an earlier motion.'
    ],
    'faction': 'Council ushers',
    'stages': [
      'The ushers start collecting headsets.',
      'The tally is read aloud.',
      'The chamber seals the transcript.'
    ],
    'fallback':
        'The junior interpreters keep handwritten corrections for their pay claims.',
    'reward': 'An introduction to the dissenting delegation.',
    'actions': [
      '🔎 Watch the lamp through the next call for votes.|The tally moves closer to closure.',
      '💬 Ask the translator to repeat the original words in private.|A rival interpreter notices the exchange.',
      '🛡️ Move beside the translator before the ushers arrive.|A public association may expose a source.',
      '🤝 Trade a future favor for a seat at the interpreter desk.|Record any bargain only if accepted.',
      '⚡ Challenge the count in open session.|A challenge puts the speaker on the record.',
      '👁️ Watch which delegate avoids looking at the empty chair.|A reaction is a lead, never proof.'
    ]
  },
  'ruins': {
    'title': 'Where the bell fell',
    'locations': [
      'Dathomir · Sunken shrine',
      'Forgotten moon · Broken sanctuary'
    ],
    'details': [
      'Pale ash hangs motionless in the doorway.',
      'A red thread pulls tight between two broken stones.',
      'The dust smells faintly of cloves.'
    ],
    'beat':
        'An empty bell frame rings from beneath the floor. A second note answers from inside a sealed memorial.',
    'object': 'the thread around the memorial',
    'actor': 'Researcher',
    'line':
        'There used to be three notes. We buried the last person who could hear the third.',
    'goal': 'Locate the answering sound without destroying the memorial.',
    'tests': [
      'Trace vibrations through dust on the stone.',
      'Compare the memorial thread with the bell frame knots.'
    ],
    'truths': [
      'A living caretaker below the shrine is signaling through a buried bronze conduit.',
      'An old warning system responds to pressure on the burial steps.'
    ],
    'faction': 'Sanctuary keepers',
    'stages': [
      'Ash falls from the bell frame.',
      'A stone door descends to shoulder height.',
      'The main approach closes.'
    ],
    'fallback': 'The echo exposes a narrow ventilation cut in the cliff face.',
    'reward': 'A chance to earn a keeper’s invitation into the archive.',
    'actions': [
      '🔎 Sprinkle loose ash across the stones to trace the vibration.|A footprint might be obscured.',
      '💬 Ask the researcher to hum the missing note.|The answer may carry beyond the shrine.',
      '🛡️ Mark a safe return path for anyone still inside.|The stonework continues moving.',
      '🤝 Offer to leave the memorial intact in exchange for the old burial route.|Someone must be willing to accept the bargain.',
      '⚡ Answer the bell with two taps on the floor.|Listen before applying more pressure.',
      '👁️ Stand clear and wait for the silence between notes.|The main approach may close.'
    ]
  },
  'underworld': {
    'title': 'A debt paid twice',
    'locations': ['Nar Shaddaa · Night market', 'Corellia · Lower exchange'],
    'details': [
      'A vendor turns the same cup over and over.',
      'Blue light catches on a counter slick with rain.',
      'The music cuts out whenever the till opens.'
    ],
    'beat':
        'The broker tears up a debt voucher. Across the aisle, a second stall prints an identical claim in fresh red ink.',
    'object': 'the red voucher',
    'actor': 'Merchant',
    'line': 'Keep the pieces. They are worth more together than the signature.',
    'goal': 'Find out who keeps a paid debt alive.',
    'tests': [
      'Fit the torn edges against the new watermark.',
      'Trace the second printer’s feed beneath the aisle.'
    ],
    'truths': [
      'A syndicate split one debt into two claims without informing the debtor.',
      'The second printer is issuing decoy claims to expose a collector who sells names.'
    ],
    'faction': 'Market collectors',
    'stages': [
      'A runner marks the debtor’s stall.',
      'A shutter comes down over the second printer.',
      'The collectors take the ledger away.'
    ],
    'fallback':
        'One torn corner bears the impression of a stamp from the previous page.',
    'reward': 'A chance to negotiate a debt release in front of witnesses.',
    'actions': [
      '🔎 Fit the scraps together under the counter light.|A runner may spot the reconstruction.',
      '💬 Ask the merchant which signature buyers usually ignore.|They want a reason to risk their stall.',
      '🛡️ Help the debtor find a witness before the shutters fall.|The collectors may notice the gathering.',
      '🪙 Ask what it would cost to buy the disputed paper.|A price is not a purchase.',
      '⚡ Call both stalls out in front of the crowd.|A public challenge could close both stalls.',
      '👁️ Follow the next runner instead of confronting the sellers.|The paper may be gone when you return.'
    ]
  },
  'gate': {
    'title': 'The borrowed echo',
    'locations': ['Gate perimeter · Watch line'],
    'details': [
      'A faint echo follows the scrape of a boot.',
      'The air presses against the ears.',
      'A brief patch of silence swallows every other sound.'
    ],
    'beat':
        'A distress call breaks off mid-word. The same voice begins again, this time asking the listener to stay exactly where they are.',
    'object': 'the repeating distress call',
    'actor': 'Technician',
    'line': 'It pauses when we do. Give it a question we have never asked.',
    'goal': 'Test the distress call without committing to a crossing.',
    'tests': [
      'Compare the gaps between repeats.',
      'Use a fresh challenge phrase without disclosing a name.'
    ],
    'truths': [
      'A delayed reflection overlaps the original call.',
      'Someone on the perimeter is redirecting the emergency channel.'
    ],
    'faction': 'Perimeter watch',
    'stages': [
      'The watch calls for quiet.',
      'The perimeter channel is restricted.',
      'The watch shuts down the relay.'
    ],
    'fallback':
        'The spacing of the last three pauses can still be compared with the first call.',
    'reward': 'A possible lead on the timing of the transmission.',
    'actions': [
      '🔎 Count the pauses between repeated words.|A pattern does not identify its source.',
      '💬 Ask the voice to finish a new sentence.|An answer could disclose that someone is listening.',
      '🛡️ Warn anyone in earshot to hold position.|The warning can be overheard.',
      '🤝 Offer a simple exchange of verifiable details.|Avoid offering a name or a route.',
      '⚡ Interrupt the pattern with a deliberate false start.|The caller may stop responding.',
      '👁️ Stay silent for one full repetition.|A real caller may have little time.'
    ]
  }
};
