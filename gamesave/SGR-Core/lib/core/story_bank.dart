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
  },
  'choir': {
    'title': 'The third repetition',
    'locations': [
      'The Low Choir · Antechamber',
      'Nar Shaddaa · Service lift'
    ],
    'details': [
      'Candle smoke bends toward a door with no draft behind it.',
      'A warden chain rests across the threshold, warm at every link.',
      'Three soft notes repeat from inside the wall, then stop.'
    ],
    'beat':
        'The antechamber door opens for a sentence no one has spoken aloud. Mira Kael insists the door-sentence is taught only after three completed quests.',
    'object': 'the keeper cord of silence',
    'actor': 'Nim Tahl',
    'actorClass': 'Ritualist',
    'actorFaction': 'FORB',
    'line': 'Do not answer the third note. It is learning which of us will.',
    'goal': 'Learn who taught the door a sentence it should not know.',
    'tests': [
      'Compare the knots in the keeper cord against Jora Venn’s register.',
      'Ask Sable Quinn which quest each recent guest had completed.'
    ],
    'truths': [
      'A rejected candidate memorized the sentence from a careless sponsor.',
      'The house itself repeats fragments overheard through the service lift shaft.'
    ],
    'faction': 'Keepers of the Forbidden',
    'stages': [
      'The second note sounds from behind the door.',
      'The warden chain tightens without a hand upon it.',
      'A voice inside begins the sentence in your cadence.'
    ],
    'fallback':
        'Jora Venn will meet in the service lift and name the last three guests admitted.',
    'reward': 'An introduction to Mira Kael under the house’s own terms.',
    'actions': [
      '🔎 Study the cord knots before the chain is moved.|The antechamber may mark the scrutiny as a refusal.',
      '💬 Ask Nim Tahl who last crossed the threshold alone.|Nim will require silence about the answer.',
      '🛡️ Place yourself between the guests and the opening door.|Whatever listens will learn your voice first.',
      '🤝 Offer Mira Kael a completed errand in exchange for the guest register.|The house may choose the errand.',
      '⚡ Break the repetition by sounding the lift alarm.|Every member inside will know the house was disturbed.',
      '👁️ Wait through all three notes and watch who flinches.|The door may finish learning the sentence.'
    ]
  },
  'till': {
    'title': 'The condemned annex',
    'locations': [
      'The Sooted Till · Fuel annex',
      'Nar Shaddaa · Undercity stair'
    ],
    'details': [
      'Fresh boot prints cross soot that civic maps call ten years old.',
      'A fuel line ticks as it cools behind the shuttered till.',
      'Rainwater drips upward from a cracked condenser coil.'
    ],
    'beat':
        'The abandoned fuel-and-parts annex drew power three minutes ago. Its meter is counting down, not up.',
    'object': 'the scorched salvager harness',
    'actor': 'Luna “Spark” Spears',
    'actorClass': 'Mechanic',
    'actorFaction': 'VAGA',
    'line':
        'That harness was cut from the inside. Whoever wore it wanted out fast.',
    'goal': 'Find who reopened a condemned annex and what they removed.',
    'tests': [
      'Trace the warm fuel line to its hidden junction.',
      'Match the harness scorch pattern to the annex vents.'
    ],
    'truths': [
      'Kara “Ghost” Korr staged a theft to draw guild rivals into the open.',
      'A squatter crew tapped the annex to keep an unregistered clinic running.'
    ],
    'faction': 'Vagabond Guild',
    'stages': [
      'The meter reaches its final hundred units.',
      'Boots sound on the undercity stair.',
      'The fuel line begins to hiss at the junction.'
    ],
    'fallback':
        'Luna can pull the meter’s last surge record from the till housing.',
    'reward': 'A guild-marked route through the undercity service cuts.',
    'actions': [
      '🔎 Read the boot prints before the soot settles.|The trail may lead into a vent too narrow to follow.',
      '💬 Ask Luna what part would be worth reopening this place.|She will want first claim on anything recovered.',
      '🛡️ Seal the annex door against whoever is coming down the stair.|You may trap the evidence inside with you.',
      '🪙 Offer the guild a cut of any salvage for the annex access log.|Check available credits before naming a share.',
      '⚡ Vent the fuel line before the meter reaches zero.|The flare will announce you to the whole stair.',
      '👁️ Kill the lights and watch who returns for the harness.|The countdown will not wait with you.'
    ]
  },
  'prison': {
    'title': 'The empty intake',
    'locations': [
      'Aegis Accord Prison (Kaelor Moon) · Intake gallery',
      'Kaelor · Transfer dock'
    ],
    'details': [
      'A restraint cuff clicks shut on empty air, then opens.',
      'Intake lights sweep a gallery with no prisoner in it.',
      'A transfer manifest flutters though the dock doors are sealed.'
    ],
    'beat':
        'Intake has processed a prisoner who never arrived. The record carries Harlan Davis’s seal and a release time already past.',
    'object': 'the unmarked restraint cuffs',
    'actor': 'Riley Malkova',
    'actorClass': 'Intelligence Officer',
    'actorFaction': 'AEGI',
    'line':
        'Wex says the gallery was empty. The cuffs disagree, and cuffs do not improvise.',
    'goal': 'Learn whose transfer was erased between the dock and intake.',
    'tests': [
      'Compare the cuff wear against the intake gallery rail.',
      'Ask the dock crew which shuttle clamp released first.'
    ],
    'truths': [
      'Brett Wex moved a black-site prisoner off the manifest before the judge could see the name.',
      'A clerk forged the seal to sell a clean transfer slot to an outside buyer.'
    ],
    'faction': 'Aegis Accord',
    'stages': [
      'The intake record begins its automatic purge.',
      'A transfer shuttle requests immediate departure clearance.',
      'The gallery doors lock for a prisoner count.'
    ],
    'fallback':
        'The dock clamp log still holds the shuttle’s true departure mass.',
    'reward': 'A private audience with Riley Malkova beyond the intake gallery.',
    'actions': [
      '🔎 Examine the cuff locks for fresh tool marks.|Handling them may contaminate the only physical record.',
      '💬 Ask Riley which name she expected on the manifest.|She will ask what you are willing to put on record.',
      '🛡️ Keep the gallery crew clear of the purging terminal.|Accord security may treat it as obstruction.',
      '🤝 Offer Harlan Davis a sealed account in exchange for the original warrant.|The judge may demand the source as well.',
      '⚡ Halt the shuttle at the transfer dock.|An innocent crew may be caught in a prison lockdown.',
      '👁️ Let the count proceed and watch which cell answers empty.|The purge may finish before the count does.'
    ]
  },
  'vault': {
    'title': 'The archive throat',
    'locations': [
      'Precursor Vault (Unknown) · Archive throat',
      'Lehon (Rakata Prime) · Kwa ruin steps'
    ],
    'details': [
      'Stone ribs narrow overhead like a held breath.',
      'Dust falls in a spiral against the still air.',
      'A resonance key hums a note the ruin steps answer.'
    ],
    'beat':
        'The archive throat has opened for a key that was never cut. Sera Veylan recognizes the hum from a chamber she was extracted from, sealed.',
    'object': 'the vault resonance key',
    'actor': 'Thal Veyron',
    'actorClass': 'Ancient Guardian',
    'actorFaction': 'PREC',
    'line':
        'Thou bearest a question shaped as a key. The vault shall decide whether it is also an answer.',
    'goal': 'Learn what the resonance key was made to open, and by whom.',
    'tests': [
      'Sound the key at each rib and map where the echo changes.',
      'Compare Sera’s extraction sketch against the throat carvings.'
    ],
    'truths': [
      'The Remnant cut the key from a guardian’s memory without Thal’s consent.',
      'The vault grew the key itself when Sera was taken through the sealed chamber.'
    ],
    'faction': 'Precursor Remnant',
    'stages': [
      'The throat ribs begin to close, one by one.',
      'The key’s hum rises toward the ruin steps’ answering note.',
      'A sealed archive door starts to breathe dust.'
    ],
    'fallback':
        'Sera’s extraction sketch marks a side passage the throat has not yet closed.',
    'reward': 'Passage to the vault’s outer archive under Thal’s witness.',
    'actions': [
      '🔎 Map the echo changes before the ribs close further.|The key may answer a rib you did not sound.',
      '💬 Ask Sera what she heard inside the sealed chamber.|Recalling it may draw the vault’s attention to her.',
      '🛡️ Shield Sera from the falling dust and shifting stone.|The throat may read the gesture as a claim.',
      '🤝 Offer Thal the key’s return in exchange for one archive answer.|He may accept the key and choose the question.',
      '⚡ Strike the key against the nearest rib to force the note.|The archive door may open onto the wrong chamber.',
      '👁️ Hold the key silent and listen for what hums without it.|The ribs will keep closing while you wait.'
    ]
  },
  'cathedral': {
    'title': 'The frozen nave',
    'locations': [
      'Bleeding Cathedral Site (Ilum or hidden Sith world) · Frozen nave',
      'Ilum · Kyber throat'
    ],
    'details': [
      'Frost feathers across the nave floor in the shape of a gate.',
      'Kyber in the walls dims whenever the mantle stirs.',
      'A held note hangs in the cold, neither sung nor ended.'
    ],
    'beat':
        'An A-rank signature gate is manifesting through the frozen nave. At its center, a dark lord war mantle stands upright with no one wearing it.',
    'object': 'the dark lord war mantle',
    'actor': 'Lirael Host',
    'actorClass': 'Beacon',
    'actorFaction': 'PREC',
    'line':
        'He is not calling through it. He built it to call whether he is here or not.',
    'goal': 'Learn how Darth Noctis anchored the gate and what it answers to.',
    'tests': [
      'Read the frost pattern where the gate first touched the floor.',
      'Ask Lirael which words are hers and which arrive already spoken.'
    ],
    'truths': [
      'Noctis anchored the gate to the mantle’s previous wearer, whose intent still carries through it.',
      'The kyber throat itself is amplifying a dormant anchor buried under the nave.'
    ],
    'faction': 'Sith Collective',
    'stages': [
      'The frost gate gains its second arch.',
      'The mantle turns toward the kyber throat.',
      'The held note resolves into a name not yet spoken.'
    ],
    'fallback':
        'The kyber throat keeps an echo of the anchor’s first sounding.',
    'reward': 'A route beneath the nave that the gate cannot see.',
    'actions': [
      '🔎 Trace the frost arch before it completes.|The pattern may record the observer as part of the anchor.',
      '💬 Ask Lirael to repeat only the words she chose herself.|The other voice may answer in her place.',
      '🛡️ Put the nave pillars between Lirael and the mantle.|The gate may shift its center toward you.',
      '🤝 Offer the Collective a witnessed withdrawal in exchange for the anchor rite.|Noctis may accept on terms you have not heard.',
      '⚡ Shatter the frost arch at its keystone point.|A broken A-rank gate may discharge through the kyber.',
      '👁️ Let the manifestation finish and watch what it reaches for.|What answers may arrive before you can withdraw.'
    ]
  },
  'cantina': {
    'title': 'The reserved booth',
    'locations': [
      'Mos Eisley · Cantina booth',
      'Tatooine · Docking bay 94'
    ],
    'details': [
      'A booth drink sweats beside a seat no one will take.',
      'Cartel enforcer knuckles rest on the table, still warm.',
      'Docking bay dust tracks across the cantina floor in two sizes.'
    ],
    'beat':
        'The booth is reserved under a name buried last season. Cad Bane and Hondo Ohnaka have both come to collect the same debt from it.',
    'object': 'the cartel enforcer knuckles',
    'actor': 'Salla Venn',
    'actorClass': 'Investigator',
    'actorFaction': 'NONE',
    'line':
        'Two hunters, one booth, no debtor. Someone is selling the same chair twice, and I intend to know who.',
    'goal': 'Learn who sold the same cartel debt to two collectors.',
    'tests': [
      'Compare the dust tracks against the docking bay 94 ramp.',
      'Ask Nira Sol who left the booth before the drink was poured.'
    ],
    'truths': [
      'A cartel clerk doubled the debt to skim the second payment.',
      'Hondo staged the second claim to draw Bane away from a real cargo.'
    ],
    'faction': 'Hutt Cartel',
    'stages': [
      'Bane takes the seat facing the door.',
      'Hondo’s crew drifts toward docking bay 94.',
      'The cantina band stops mid-song.'
    ],
    'fallback':
        'Nira Sol saw the clerk who reserved the booth and will name the hour.',
    'reward': 'An introduction through Salla Venn to the cartel’s debt ledger.',
    'actions': [
      '🔎 Study the knuckles for fresh scoring before they are claimed.|Touching cartel property draws every eye in the booth row.',
      '💬 Ask Salla who profits if the collectors fight.|She will price the answer in future favors.',
      '🛡️ Move Nira Sol and the nearby patrons clear of the booth.|Bane will note who cleared his line of fire.',
      '🪙 Offer to buy out the smaller claim in exchange for its contract copy.|Check available credits before the cartel hears the offer.',
      '⚡ Name the doubled debt aloud to the whole cantina.|Both collectors may decide you are the debtor.',
      '👁️ Let the collectors settle it and watch who leaves for the docking bay.|The real cargo may lift while you watch.'
    ]
  },
  'desk': {
    'title': 'Collected before it was filed',
    'locations': ['Nar Shaddaa · Faction desk row', 'Nar Shaddaa · Vertical city lift'],
    'details': [
      'Stamp pads dry in rows beneath a flickering sign.',
      'Lift cables hum through the floor plates.',
      'Every clerk keeps one hand near a drawer.'
    ],
    'beat':
        'A quartermaster files a fresh requisition, but the syndicate master ledger already marks it collected under Vex Renn’s seal.',
    'object': 'the collected requisition chit',
    'actor': 'Vex Renn',
    'actorClass': 'Broker',
    'actorFaction': 'CRIM',
    'line': 'I sell information, not signatures. Someone is borrowing mine.',
    'goal': 'Find who collected the requisition before it existed.',
    'tests': [
      'Compare the ledger entry against the lift manifest.',
      'Ask Sylara “Silk” Veyne who fences unclaimed syndicate stores.'
    ],
    'truths': [
      'A clerk backdated the entry to cover goods already stolen from the desk.',
      'The Crimson Syndicate issued the claim early to test which broker would notice.'
    ],
    'faction': 'Crimson Syndicate',
    'stages': [
      'A runner removes the duplicate chit from the tray.',
      'The lift stops answering calls from the desk row.',
      'Sylara closes her stall and takes the ledger page with her.'
    ],
    'fallback': 'The chit’s carbon copy carries a lift number pressed into its edge.',
    'reward': 'An introduction to a broker who can open faction desks without a seal.',
    'actions': [
      '🔎 Read the ledger entry before the page turns.|The clerk may mark your interest.',
      '💬 Ask Vex Renn whose seal his buyers trust most.|He will want a name in return.',
      '🛡️ Keep the quartermaster in sight until the shift changes.|The desk row dislikes witnesses.',
      '🪙 Offer to buy the disputed claim outright.|Ownership may make you the target.',
      '⚡ Challenge the collection stamp at the desk.|Both clerks could deny the record exists.',
      '👁️ Ride the lift and watch who avoids the desk floor.|The goods may move while you wait.'
    ]
  },
  'forge': {
    'title': 'The helm remembers its maker',
    'locations': ['Mandalore · Sundari forge row', 'Mandalore · Clan landing field'],
    'details': [
      'Hammers fall in uneven rhythm along the row.',
      'Heat shimmers above cooling beskar plates.',
      'Clan banners hang still in the forge draft.'
    ],
    'beat':
        'A beskar war helm arrives for repair bearing Tor Vizsla’s clan mark, yet its inner lining carries Duchess Satine Kryze’s household seal.',
    'object': 'the beskar war helm',
    'actor': 'Tor Vizsla',
    'actorClass': 'Clan Warrior',
    'actorFaction': 'MAND',
    'line': 'Beskar does not lie. Men do, when they claim what they did not earn.',
    'goal': 'Learn whose hands the helm passed through before it reached the forge.',
    'tests': [
      'Trace the forge marks beneath the clan sigil.',
      'Ask Bo-Katan Kryze which landing crew delivered the helm.'
    ],
    'truths': [
      'The helm was taken from a fallen warrior and quietly returned through Satine’s household.',
      'A smith added both marks to raise the price of a disputed inheritance.'
    ],
    'faction': 'Mandalorian Clans',
    'stages': [
      'A clan runner asks for the helm by name.',
      'The forge master covers the workbench.',
      'Two banners are raised over the landing field.'
    ],
    'fallback': 'A repair rivet matches metal used only in Sundari household armor.',
    'reward': 'A clan escort through the landing field and a hearing before the forge masters.',
    'actions': [
      '🔎 Study the marks inside the helm’s lining.|Handling clan beskar draws attention.',
      '💬 Ask Tor Vizsla what proof of provenance he accepts.|A wrong question becomes an insult.',
      '🛡️ Stand with the smith until both claimants arrive.|Either clan may read it as allegiance.',
      '🤝 Offer to carry the helm to a neutral forge master.|Custody makes you part of the dispute.',
      '⚡ Name both seals aloud before the forge row.|Honor may answer faster than evidence.',
      '👁️ Watch who follows the helm toward the landing field.|The claimant may act before you return.'
    ]
  },
  'temple': {
    'title': 'The guard who never reported',
    'locations': ['Coruscant · Jedi Temple steps', 'Coruscant · Senate transit hall'],
    'details': [
      'Morning traffic moves below the Temple steps.',
      'A guard’s shadow crosses the stone at intervals.',
      'Transit announcements echo through the hall.'
    ],
    'beat':
        'The Temple guard rotation lists a Jedi for dawn duty, but the temple guard pike assigned to that post has not left its rack in three days.',
    'object': 'the untouched temple guard pike',
    'actor': 'Mace Windu',
    'actorClass': 'Jedi Guardian',
    'actorFaction': 'JEDI',
    'line': 'A name on a roster is not a presence. Find where the record breaks.',
    'goal': 'Discover why the rotation names a Jedi who never reported.',
    'tests': [
      'Compare the roster seal with the transit hall arrival log.',
      'Ask Obi-Wan Kenobi when the named Jedi last entered the Temple.'
    ],
    'truths': [
      'The Jedi was recalled in secret and the roster was never corrected.',
      'Someone inserted the name to leave the post empty at a chosen hour.'
    ],
    'faction': 'Jedi Order',
    'stages': [
      'The dawn guard changes without the named Jedi.',
      'A transit clerk seals the arrival log.',
      'The pike rack is moved behind a closed door.'
    ],
    'fallback': 'Dust on the pike grip preserves the outline of a gloved hand.',
    'reward': 'Permission to consult the Temple duty archive with an escort.',
    'actions': [
      '🔎 Examine the pike rack and roster together.|Temple guards will note your scrutiny.',
      '💬 Ask Obi-Wan Kenobi who last saw the named Jedi.|The answer may be guarded.',
      '🛡️ Remain at the unfilled post until the next rotation.|You may be mistaken for part of the watch.',
      '🤝 Offer the transit clerk a discreet exchange of records.|Senate staff fear Temple inquiries.',
      '⚡ Report the empty post to Mace Windu at once.|A formal inquiry may seal every record.',
      '👁️ Watch the transit hall at the next dawn change.|Another name may vanish from the roster.'
    ]
  },
  'clan': {
    'title': 'A bow strung with green light',
    'locations': ['Dathomir · Rancor rim', 'Dathomir · Ichor pool'],
    'details': [
      'Mist clings to the rancor tracks at the rim.',
      'Green light moves beneath the pool’s surface.',
      'Roots creak where no wind reaches.'
    ],
    'beat':
        'Rina Boone draws an ichor war bow at the pool, and the string answers with a note Talia Kael says only Mother Talzin has ever drawn from it.',
    'object': 'the ichor war bow',
    'actor': 'Talia Kael',
    'actorClass': 'Nightsister Witch',
    'actorFaction': 'NIGH',
    'line': 'The ichor remembers every hand. It does not choose lightly.',
    'goal': 'Learn why the bow answered Rina Boone at the pool.',
    'tests': [
      'Follow the ichor thread from the bowstring to the water.',
      'Ask Rina Boone what she felt through the Force when she drew it.'
    ],
    'truths': [
      'Mother Talzin prepared the bow for a successor she has not named.',
      'The pool’s ichor reacted to Rina’s intent, not to any clan rite.'
    ],
    'faction': 'Nightsisters',
    'stages': [
      'Sisters gather along the rancor rim.',
      'The pool brightens around Rina’s reflection.',
      'Mother Talzin’s attendants close the path to the water.'
    ],
    'fallback': 'A green strand remains caught on Rina’s glove after the string fades.',
    'reward': 'Safe passage to the clan mother’s fire under a sister’s escort.',
    'actions': [
      '🔎 Watch the ichor thread as the bow is lowered.|The sisters may read observation as challenge.',
      '💬 Ask Talia Kael what sign the clan expects.|She may test your understanding first.',
      '🛡️ Keep Rina Boone clear of the gathering sisters.|Protection can look like favoritism.',
      '🤝 Offer a service to the clan in exchange for an audience.|The price may bind you to the rim.',
      '⚡ Ask Mother Talzin to judge the sign now.|A public judgment cannot be withdrawn.',
      '👁️ Wait beside the pool until the light settles.|The bow may answer again without witnesses.'
    ]
  },
  'boardroom': {
    'title': 'Two owners, one charter',
    'locations': ['Etti IV · Charter desk', 'Etti IV · Patent vault'],
    'details': [
      'Polished stone reflects the charter desk lights.',
      'A vault door cycles open on a timed chime.',
      'Assistants carry sealed cases in matched pairs.'
    ],
    'beat':
        'Elara Vrenn presents a patent charter bearing her seal, but the vault copy names Hal Ashford as owner and both documents validate.',
    'object': 'the duplicated patent charter',
    'actor': 'Elara Vrenn',
    'actorClass': 'Corporate Executive',
    'actorFaction': 'CORP',
    'line': 'A charter with two owners is either a merger or a theft. I did not agree to a merger.',
    'goal': 'Determine how one patent came to carry two lawful owners.',
    'tests': [
      'Compare the vault seal against the charter desk registry.',
      'Ask Hal Ashford who delivered his copy to Redrock.'
    ],
    'truths': [
      'A registrar sold a second validated copy to force a hostile acquisition.',
      'Both firms inherited the claim from a dissolved subsidiary neither disclosed.'
    ],
    'faction': 'Corporate Sector',
    'stages': [
      'The vault timer shortens its cycle.',
      'An executive armored suit is brought to the charter desk.',
      'Both firms file injunctions before the hour ends.'
    ],
    'fallback': 'The charter paper carries a vault watermark from a retired press.',
    'reward': 'Access to the patent vault reading room under executive escort.',
    'actions': [
      '🔎 Compare both charters seal by seal.|Corporate security records every inspection.',
      '💬 Ask Elara Vrenn who handled her filing.|She may turn the question into a negotiation.',
      '🛡️ Keep the charter copies together until the registrar arrives.|Either firm may accuse you of favoring the other.',
      '🪙 Ask what settlement both owners would accept.|A price can become an admission.',
      '⚡ Demand the vault open both ownership files.|The disclosure may trigger the injunctions.',
      '👁️ Watch which assistant leaves before the vault chime.|The registrar may vanish into the crowd.'
    ]
  },
  'archive': {
    'title': 'The wheel turns backward',
    'locations': ['Lehon (Rakata Prime) · Kwa ruin steps', 'Yavin 4 · Temple archive'],
    'details': [
      'Salt wind moves through broken Kwa stonework.',
      'Archive lamps burn low over sealed shelves.',
      'Dust hangs where the air should be still.'
    ],
    'beat':
        'A precursor cipher wheel recovered on Lehon turns against its gears whenever Torin Steele reads its outer ring aloud.',
    'object': 'the precursor cipher wheel',
    'actor': 'Solen Rell',
    'actorClass': 'Memory Custodian',
    'actorFaction': 'PREC',
    'line': 'We remember the hand that locked it. We do not remember agreeing to open it.',
    'goal': 'Learn what the cipher wheel is keeping closed.',
    'tests': [
      'Match the wheel’s outer ring against the Yavin 4 archive rubbings.',
      'Ask Torin Steele which symbols changed after the first reading.'
    ],
    'truths': [
      'The wheel is a lock that tests intent through the Force before revealing its pattern.',
      'Solen Rell’s many memories include a warning the Arcanum mistook for a key.'
    ],
    'faction': 'The Arcanum',
    'stages': [
      'A second ring unlocks without being touched.',
      'Archive shelves seal row by row.',
      'Solen Rell begins answering in overlapping voices.'
    ],
    'fallback': 'A rubbing shows one symbol reversed from every archive copy.',
    'reward': 'A guided route into the sealed archive stacks with Torin Steele.',
    'actions': [
      '🔎 Study the wheel without turning it.|The rings may respond to attention alone.',
      '💬 Ask Solen Rell who locked the cipher.|Many answers may arrive at once.',
      '🛡️ Keep the wheel covered while the shelves seal.|The Arcanum may demand custody.',
      '🤝 Offer Torin Steele the Lehon rubbing for archive access.|The exchange may expose your source.',
      '⚡ Read the outer ring aloud in reverse.|Whatever listens may answer.',
      '👁️ Wait for the wheel to turn on its own.|The archive may close around the delay.'
    ]
  },
  'front': {
    'title': 'The name still standing',
    'locations': [
      'Outer Rim Fronts · Field hospital',
      'Outer Rim Fronts · Supply trench'
    ],
    'details': [
      'Bacta vapour hangs over the cots in a low, sweet haze.',
      'A clone trooper cuirass leans by the door, its tally marks freshly painted.',
      'The casualty board ticks as names are added in amber.'
    ],
    'beat':
        'The casualty list updates with a trooper’s number, time, and cause of death. The trooper named is standing in the room, helmet under one arm, reading it over the medic’s shoulder.',
    'object': 'the casualty list',
    'actor': 'Captain Rex',
    'actorClass': 'Military Officer',
    'actorFaction': 'REPU',
    'line': 'Nobody tells him yet. First we find out who wrote him dead.',
    'goal': 'Trace the entry before the list reaches the supply trench.',
    'tests': [
      'Compare the entry’s timestamp with the trooper’s duty log.',
      'Check whether the cuirass tally marks match the recorded unit.'
    ],
    'truths': [
      'A records droid merged two troopers who share a number fragment.',
      'Someone is clearing the trooper’s identity for another use.'
    ],
    'faction': 'Galactic Republic',
    'stages': [
      'Ahsoka Tano asks for the board to be frozen.',
      'The trench runner arrives to collect the list.',
      'Command seals the hospital records.'
    ],
    'fallback':
        'The order of names added around the false entry can still be reconstructed.',
    'reward': 'An introduction to the trench quartermaster who signs the lists.',
    'actions': [
      '🔎 Read the entries added before and after the false one.|The board may update while it is watched.',
      '💬 Ask the trooper where he was at the recorded time.|He may learn what the list says.',
      '🛡️ Keep the trooper inside the hospital until it is settled.|His absence from the trench will be noticed.',
      '🤝 Offer the medic help sorting the board for a look at its source feed.|The feed may be restricted for a reason.',
      '⚡ Strike the entry from the board before the runner arrives.|Deleting it may erase the only proof.',
      '👁️ Watch who checks the board next.|The list may travel faster than the watch.'
    ]
  },
  'foundry': {
    'title': 'The extra staff',
    'locations': [
      'Geonosis · Droid foundry floor',
      'Raxus Prime · Scrap exchange'
    ],
    'details': [
      'The foundry floor rings with cooling metal and conveyor clatter.',
      'A MagnaGuard electrostaff rests in a scrap lot, its tips still warm.',
      'Dust from the exchange hangs in the light like ground rust.'
    ],
    'beat':
        'The foundry line produces one electrostaff beyond its order count, stamped with a trophy mark no Geonosian die should carry. An identical staff is already tagged for sale on Raxus Prime.',
    'object': 'the uncounted electrostaff',
    'actor': 'Jace Briggs',
    'actorClass': 'Auditor',
    'actorFaction': 'CORP',
    'line': 'Grievous collects trophies. He does not usually let the foundry mint them.',
    'goal': 'Learn which staff came first without drawing the General’s attention.',
    'tests': [
      'Compare the trophy marks under magnification.',
      'Pull the foundry count for the shift the staff appeared.'
    ],
    'truths': [
      'A corporate buyer ordered a replica good enough to fool a collector.',
      'The foundry template was altered to divert weapons to the scrap market.'
    ],
    'faction': 'Separatist Alliance',
    'stages': [
      'The exchange lot is moved to a private viewing.',
      'A MagnaGuard patrol sweeps the foundry floor.',
      'General Grievous claims both staffs as his property.'
    ],
    'fallback':
        'The scrap tag’s lot number can still be traced through the exchange ledger.',
    'reward': 'A route into the exchange’s private viewing floor.',
    'actions': [
      '🔎 Examine the trophy mark for tool wear.|Handling the staff may trip its lot alarm.',
      '💬 Ask the lot keeper who consigned the staff.|Questions raise the price of answers.',
      '🛡️ Stand between the staff and the viewing crowd.|A collector’s guard may take offence.',
      '🪙 Bid a deposit for an hour alone with the lot.|The deposit marks the bidder in the ledger.',
      '⚡ Trigger the staff’s charge cycle to test its cells.|A live weapon draws every eye on the floor.',
      '👁️ Watch the foundry line for a second extra unit.|The shift may end before it repeats.'
    ]
  },
  'ice': {
    'title': 'What he carried through',
    'locations': ['Hoth · Perimeter trench', 'Hoth · Ice shelf relay'],
    'details': [
      'Wind drives ice crystals sideways through the trench lights.',
      'Gate anchor spikes stand in a row, frost feathering their heads.',
      'The relay mast hums a note that changes with the cold.'
    ],
    'beat':
        'Vorn Frost returns from the ice shelf speaking in two tones at once, one his own and one a breath behind. The spikes he carried through the gate are warm, and the frost on them forms patterns like writing.',
    'object': 'the warm anchor spikes',
    'actor': 'Reid East',
    'actorClass': 'Expedition Vanguard',
    'actorFaction': 'RUNR',
    'line': 'It is not who he serves. Ask what he brought back with him.',
    'goal': 'Separate Vorn from whatever crossed with him before the relay hears it.',
    'tests': [
      'Compare the frost patterns with the gate’s last opening record.',
      'Ask Vorn to name everything he carried, in order.'
    ],
    'truths': [
      'Gate exposure clung to the spikes and is using his voice to anchor itself.',
      'Vorn picked up a second passenger by choice and is hiding the bargain.'
    ],
    'faction': 'Gate Runners',
    'stages': [
      'The second tone begins finishing Vorn’s sentences.',
      'The relay starts repeating his words to the trench.',
      'The guild orders the spikes buried and Vorn held.'
    ],
    'fallback':
        'The order he carried the spikes in can still be checked against the trench log.',
    'reward': 'A guild introduction to the ice shelf relay keeper.',
    'actions': [
      '🔎 Study the frost patterns before they melt.|Close study means standing within earshot.',
      '💬 Ask Vorn what he carried through, item by item.|The other tone may answer first.',
      '🛡️ Move Vorn away from the relay and the trench line.|He may not agree to be moved.',
      '🤝 Offer Reid East a share of the salvage for his account of the crossing.|Guild salvage has its own claimants.',
      '⚡ Drive a clean spike into the ice to break the pattern.|A fresh anchor may give it a better hold.',
      '👁️ Listen for which tone speaks first.|Waiting lets the relay keep repeating him.'
    ]
  },
  'jungle': {
    'title': 'The signal in the spores',
    'locations': [
      'Felucia · Fungus field',
      'Felucia · Republic landing scar'
    ],
    'details': [
      'Spore motes drift through shafts of green light.',
      'A vault stalker carbine lies oiled and ready beside a cold camp.',
      'The fungus caps pulse faintly, all in the same slow rhythm.'
    ],
    'beat':
        'A distress signal repeats from the fungus field in a pattern too regular for a failing transmitter. Half the patrol hears words in it; the other half hears only sporesong.',
    'object': 'the repeating signal',
    'actor': 'Kara Nash',
    'actorClass': 'Tracker',
    'actorFaction': 'HUNT',
    'line': 'Laric pays for certainty. Out here, certainty gets people killed.',
    'goal': 'Prove whether the signal is real before Black Sun moves on it.',
    'tests': [
      'Record the signal from two points and compare the delay.',
      'Check the carbine’s owner against the landing scar manifest.'
    ],
    'truths': [
      'Spore exposure is shaping random static into a voice each listener expects.',
      'A real transmitter is buried in the field, timed to the fungus pulse.'
    ],
    'faction': 'Black Sun',
    'stages': [
      'Laric the Black sends scouts toward the signal.',
      'The spore drift thickens over the landing scar.',
      'Black Sun claims the field and clears it by force.'
    ],
    'fallback':
        'The carbine’s camp can still be searched for a transmitter log.',
    'reward': 'A scout’s route through the fungus field that avoids the drift.',
    'actions': [
      '🔎 Triangulate the signal from the scar’s edge.|Standing still invites the spores in.',
      '💬 Ask Kara Nash what words she hears in it.|Her answer may shape what others hear.',
      '🛡️ Mask the patrol and pull them upwind.|Masks mark the patrol as afraid of the field.',
      '🪙 Offer Laric the recording before he commits his scouts.|He may take the recording and move anyway.',
      '⚡ Fire a ranging shot over the signal’s source.|The shot may answer something that was listening.',
      '👁️ Wait through one full spore pulse and listen again.|The signal may be timed to the waiting.'
    ]
  },
  'station': {
    'title': 'The remembered route',
    'locations': [
      'Centerpoint Station · Docking spine',
      'Centerpoint Station · Gravity gallery'
    ],
    'details': [
      'The docking spine groans as clamps cycle with no ship present.',
      'In the gravity gallery, loose tools drift toward one wall.',
      'A sector authority master key turns in its lock by itself, slowly.'
    ],
    'beat':
        'Centerpoint Station begins aligning its docking spine for an arrival that is not on any schedule. The gravity gallery tilts along a route older than the Corporate Sector’s charts, as if the construct remembers a course.',
    'object': 'the turning master key',
    'actor': 'Sandra Lewis',
    'actorClass': 'Mechanic',
    'actorFaction': 'VAGA',
    'line': 'I maintain this station. I did not teach it that route.',
    'goal': 'Learn where the station thinks it is going before it commits.',
    'tests': [
      'Compare the alignment with the oldest route charts on file.',
      'Ask Vira Cross what her instruments recorded at the first tilt.'
    ],
    'truths': [
      'Celestial systems are completing a course laid down before the station was found.',
      'A researcher fed the construct a route and is letting it take the blame.'
    ],
    'faction': 'Corporate Sector',
    'stages': [
      'The spine clears a berth no ship has claimed.',
      'Sector authority locks the gravity gallery.',
      'The station begins drawing power for a full alignment.'
    ],
    'fallback':
        'The master key’s turning pattern can still be timed against the tilt.',
    'reward': 'Access to the gallery’s restricted observation deck.',
    'actions': [
      '🔎 Watch the key and time its turns against the tilt.|The gallery floor may not stay level.',
      '💬 Ask Sandra Lewis what the station has done before.|Her answer may be logged by sector authority.',
      '🛡️ Clear the docking spine before the clamps cycle again.|An empty spine may invite the arrival.',
      '🤝 Offer Vira Cross the alignment data for her readings.|Her readings may be company property.',
      '⚡ Pull the master key mid-turn to break the sequence.|The station may treat it as an instruction.',
      '👁️ Let the alignment finish one full cycle and record it.|A finished cycle may be hard to undo.'
    ]
  },
  'shrine': {
    'title': 'The sound before meaning',
    'locations': [
      'Ahch-To · First Temple steps',
      'Ahch-To · Caretaker village'
    ],
    'details': [
      'Sea wind carries the smell of salt and wet stone up the steps.',
      'A lastsignal tuning crown rests on a cloth, its bands humming faintly.',
      'Caretakers sweep the village lane and pointedly do not look up.'
    ],
    'beat':
        'At the First Temple steps, a vision arrives as sound before meaning: a tone like a struck bell, then a texture of rain on cloth. Only afterward does it begin to resemble a warning.',
    'object': 'the tuning crown',
    'actor': 'Zara Ven',
    'actorClass': 'Beacon',
    'actorFaction': 'PREC',
    'line': 'First it is a bell under water. Then it is rain. The meaning comes last, if it comes.',
    'goal': 'Hold the vision in its raw form long enough to read it truly.',
    'tests': [
      'Ask Zara Ven to describe the sound again without interpreting it.',
      'Compare Lyra Jett’s notes with the caretakers’ account of the hour.'
    ],
    'truths': [
      'The Force nexus is replaying an old moment, and the crown is tuning it in.',
      'Someone below the steps is shaping the vision toward a chosen meaning.'
    ],
    'faction': 'Precursor Remnant',
    'stages': [
      'The tone returns, closer to words.',
      'The caretakers close the village lane to visitors.',
      'The crown’s bands lock into a single sustained note.'
    ],
    'fallback':
        'The order of sounds can still be written down before meaning overwrites it.',
    'reward': 'An introduction to the caretaker who keeps the temple path.',
    'actions': [
      '🔎 Note the sounds in sequence before naming them.|Writing may fix a meaning too early.',
      '💬 Ask Zara Ven what the vision felt like, not what it said.|Her description may pull others into it.',
      '🛡️ Keep the crown covered and the steps clear.|The caretakers may read it as disrespect.',
      '🤝 Offer Lyra Jett a copy of the sequence for her records.|Records have a way of travelling.',
      '⚡ Touch the crown to sharpen the tone.|A sharper tone may cut both ways.',
      '👁️ Sit with the sound until it fades on its own.|Fading may take the warning with it.'
    ]
  },
  'referral': {
    'title': 'The case nobody signs',
    'locations': [
      'Coruscant · Republic liaison annex',
      'Coruscant · Referral docket office'
    ],
    'details': [
      'A referral file arrives with the suspect name already redacted by two different hands.',
      'The annex caf machine has been broken for a year; nobody with clearance drinks here.',
      'A Senate aide leaves by the service lift, carrying nothing, carefully.'
    ],
    'beat':
        'The Republic wants a Force-using arsonist taken quietly before the trial becomes a recruitment sermon. Liora Fen carries the referral; Sella Marr will only accept it if the evidence survives daylight.',
    'object': 'the double-redacted referral file',
    'actor': 'Liora Fen',
    'actorClass': 'Intelligence Agent',
    'actorFaction': 'REPU',
    'line':
        'My office wants him gone, not tried. I want him tried, not gone. The Accord is where those two sentences meet.',
    'goal': 'Decide what the referral really asks for, and what accepting it would make you part of.',
    'tests': [
      'Compare the two redaction hands against the annex sign-in ledger.',
      'Ask which court issued the original warrant, and watch who answers.'
    ],
    'truths': [
      'The suspect burned an empty warehouse and surrendered; the sermon risk was invented to move him off-world.',
      'The suspect is guilty and connected; a public trial would name a senator who paid for the fire.'
    ],
    'faction': 'Aegis Accord',
    'stages': [
      'The docket office begins its nightly shredding cycle.',
      'A warrant hunter is quietly assigned before the referral is signed.',
      'The Senate aide returns with a cleaner copy of the file.'
    ],
    'fallback':
        'The annex lift log still shows who visited the docket office after hours.',
    'reward': 'A standing introduction to the liaison annex and its unsigned cases.',
    'actions': [
      '🔎 Read the redactions by their edges, not their centres.|Handling the file puts your prints in an Accord audit.',
      '💬 Ask Liora which sentence she signed.|She will answer the question you did not ask.',
      '🛡️ Insist the suspect gets a named charge before any transfer.|The annex may route the case around you.',
      '🤝 Offer Sella a witness the Republic cannot redact.|Witnesses become referrals too.',
      '⚡ Confront the aide at the service lift.|A scene here becomes the story the referral was built to avoid.',
      '👁️ Let the shredder run and memorise what it eats.|Memory is not evidence, and the Accord knows it.'
    ]
  },
  'warrant': {
    'title': 'Alive is the contract',
    'locations': [
      'Nar Shaddaa · Warrant board alcove',
      'Nar Shaddaa · Bounty posting row'
    ],
    'details': [
      'A warrant board refreshes; one face stays pinned through every cycle.',
      'Restraint cuffs hang from a hunter belt, polished by use, never by display.',
      'A street kid is paid to watch the alcove and is watching the wrong door.'
    ],
    'beat':
        'Tamsin Rook has tracked a Force-using debt collector who breaks bones with the Force and pays his mother’s rent on time. The warrant says alive. The neighbourhood says otherwise.',
    'object': 'the pinned warrant',
    'actor': 'Tamsin Rook',
    'actorClass': 'Containment Specialist',
    'actorFaction': 'AEGI',
    'line':
        'Everyone here wants him dead or gone. My contract only pays for breathing. Help me keep him that way.',
    'goal': 'Bring the subject in alive, or learn why the warrant was written to fail.',
    'tests': [
      'Check the warrant bounty against the injury deductions already filed.',
      'Ask the street kid who pays him, and in what currency.'
    ],
    'truths': [
      'The subject is ready to surrender; a rival hunter is being paid to make sure he cannot.',
      'The subject is bait: the Accord wants the gang that protects him to show itself.'
    ],
    'faction': 'Aegis Accord',
    'stages': [
      'The subject changes bolt-holes an hour early.',
      'A second hunter takes position across the posting row.',
      'The neighbourhood goes quiet in the way that precedes a crowd.'
    ],
    'fallback':
        'The rent receipts still lead to the one door he never skips.',
    'reward': 'A warrant hunter who owes you a live one.',
    'actions': [
      '🔎 Read the warrant deductions before the name.|The warrant office notices who reads the small print.',
      '💬 Ask Tamsin who profits if he arrives injured.|She may name her own warrant master.',
      '🛡️ Offer the subject surrender terms on record, witnesses present.|A recorded offer binds you as well as him.',
      '🤝 Pay the street kid for the right door.|Kids sell the same door twice.',
      '⚡ Move on the bolt-hole before the second hunter does.|Alive gets harder in a crossfire.',
      '👁️ Watch the crowd instead of the subject.|Crowds telegraph, and telegraphs get read.'
    ]
  },
  'shotcaller': {
    'title': 'The ledger and the table',
    'locations': [
      'Aegis Accord Prison (Kaelor Moon) · Yard cages',
      'Aegis Accord Prison (Kaelor Moon) · Pod gallery'
    ],
    'details': [
      'Two yard cages face each other; the space between them belongs to whoever is owed.',
      'A commissary chit changes hands three times without being spent.',
      'Guards watch the yard through glass that only reflects one way, mostly.'
    ],
    'beat':
        'The Sun Remnant and the Kajidic Table are in a tax war over contraband, and a witness the Republic needs alive is sleeping in the wrong pod. Marek Voss will trade the witness safety for a price nobody wants to write down.',
    'object': 'the contraband ledger',
    'actor': 'Marek Voss',
    'actorClass': 'Intelligence Broker',
    'actorFaction': 'BLAC',
    'line':
        'I do not sell people. I sell the absence of accidents. The witness is currently very accident-prone.',
    'goal': 'Keep the witness alive through the tax war without buying the prison.',
    'tests': [
      'Trace the commissary chit back to the quartermaster ledger.',
      'Ask the Penitents which pod they refuse to enter, and why.'
    ],
    'truths': [
      'The tax war is real, and the witness is leverage both sides want intact.',
      'The war is theatre: both shot-callers are raising prices while the quartermaster takes his cut.'
    ],
    'faction': 'Aegis Accord',
    'stages': [
      'Yard rotations are redrawn an hour before the bell.',
      'A debt is called in on the witness pod.',
      'The Quiet Tier takes a name nobody expected.'
    ],
    'fallback':
        'The Penitents still keep a cot empty for anyone who asks properly.',
    'reward': 'A shot-caller’s word, which on Kaelor is a kind of currency.',
    'actions': [
      '🔎 Follow the chit, not the contraband.|Ledgers remember what people deny.',
      '💬 Ask Marek what the absence of accidents costs this week.|Prices quoted to you become prices owed by you.',
      '🛡️ Move the witness under Penitent protection.|The Penitents will ask what he did, and believe the answer.',
      '🤝 Offer the Table a debt settlement instead of a war.|Settlements need a guarantor, and guarantors get collected.',
      '⚡ Call the quartermaster’s cut out in front of both cages.|Accusations here are a kind of currency too.',
      '👁️ Let the rotation bell ring and see who does not move.|Stillness is information, and information is taxed.'
    ]
  },
  'audit': {
    'title': 'Scores that pay',
    'locations': [
      'Kaelor · Classification block',
      'Kaelor · Audit gallery'
    ],
    'details': [
      'Classification scores glow on a wall chart; two names changed colour overnight.',
      'A medic chart and a bounty filing disagree about the same broken arm.',
      'The audit gallery coffee is real, which means someone important is expected.'
    ],
    'beat':
        'Classification reviews on Kaelor have started following money instead of risk. Petra Lin signs the scores; Liora Fen audits them; the medic keeps a second set of notes.',
    'object': 'the wall chart of scores',
    'actor': 'Petra Lin',
    'actorClass': 'Security Analyst',
    'actorFaction': 'AEGI',
    'line':
        'My scores are defensible. Every one of them. That is exactly what should worry you.',
    'goal': 'Prove whether classification is for sale, and decide who gets told.',
    'tests': [
      'Match score changes against yard-rotation dates and incident reports.',
      'Compare the medic injury charts with the bounty deductions filed.'
    ],
    'truths': [
      'Scores are being nudged for shot-callers who pay through outside accounts.',
      'The scores are honest and the prison is worse than the chart admits; the audit is the cover story.'
    ],
    'faction': 'Aegis Accord',
    'stages': [
      'The wall chart refreshes and a third name changes colour.',
      'The auditor’s shuttle is delayed by weather that is not happening.',
      'A Quiet Tier review is moved up without a signature.'
    ],
    'fallback':
        'The medic second notes still exist, if she trusts you with them.',
    'reward': 'An auditor’s private channel and a classification chief who knows your name.',
    'actions': [
      '🔎 Photograph the chart before the next refresh.|Images of sealed records are contraband here.',
      '💬 Ask Petra which score she would defend last.|She will remember being asked.',
      '🛡️ Shield the medic notes from the audit sweep.|Protecting evidence can look like hiding it.',
      '🤝 Offer Liora the pattern in exchange for the witness pod.|Auditors trade in findings, not favours, officially.',
      '⚡ Confront the quartermaster with the commissary ledger.|He has survived worse rooms than this one.',
      '👁️ Watch who visits the chart after lights-out.|Night visitors get classified too.'
    ]
  },
  'pack': {
    'title': 'The wreck that answers',
    'locations': [
      'Jakku · Wreck spine',
      'Jakku · Scavenger exchange',
    ],
    'details': [
      'Sand ticks against a hull that should be cold.',
      'A pack marker has been moved two ribs down the spine.',
      'Something inside the wreck knocks back, once.',
    ],
    'beat':
        'Garrick Hunt has tracked a Gate scar across the Jakku wreck fields to a capital-ship spine that knocks when the pack knocks. The scavenger exchange wants the hull priced; the pack wants whatever is answering named before it is sold.',
    'object': 'the moved pack marker',
    'actor': 'Garrick Hunt',
    'actorClass': 'Tracker',
    'actorFaction': 'HUNT',
    'line':
        'We mark what we mean to come back for. Somebody moved the mark, and the wreck noticed before we did.',
    'goal': 'Learn what answers from inside the wreck before the exchange sells the hull.',
    'tests': [
      'Compare the marker scratches with pack sign from the last hunt.',
      'Ask the exchange clerk who priced the spine, and when.',
    ],
    'truths': [
      'A survivor crew sealed itself in a shielded compartment and is signalling in pack code it should not know.',
      'The Gate scar is replaying the wreck crew final knocking, and the exchange clerk is selling tickets to the echo.',
    ],
    'faction': 'Gate Hunters',
    'stages': [
      'The exchange auctioneer opens the spine lot.',
      'Sand starts moving against the wind.',
      'The knocking answers in a new rhythm.',
    ],
    'fallback':
        'The marker paint is fresh on the underside, where only a pack hand would check.',
    'reward': 'A pack hunting right over the wreck fields, witnessed at the exchange.',
    'actions': [
      '🔎 Read the marker scratches under raking light.|Sand is already filling the cuts.',
      '💬 Ask Garrick what the pack code for trapped sounds like.|He will want to know why you ask.',
      '🛡️ Clear the auction crowd off the spine.|The exchange will remember who cost it a sale.',
      '🤝 Offer the clerk a witnessed claim split for a delay.|Claims split in public bind in public.',
      '⚡ Knock the pack pattern yourself and listen.|Whatever answers will know your rhythm.',
      '👁️ Let the auction open and watch who bids first.|The first bid is a confession of prior knowledge.',
    ]
  },
  'ashworks': {
    'title': 'Scores in the ash',
    'locations': [
      'Mustafar · Ash causeway',
      'Mustafar · Research annex',
    ],
    'details': [
      'Ash falls upward past the annex vents.',
      'A containment score is chalked on a door that has no handle.',
      'The causeway lights burn blue where the ash is thickest.',
    ],
    'beat':
        'Dr. Elara Day runs Redrock research above the Mustafar ash fields, and her containment scores have started appearing on doors her team has not opened. Someone is grading her facility from inside the ash.',
    'object': 'the chalked containment score',
    'actor': 'Dr. Elara Day',
    'actorClass': 'Engineer',
    'actorFaction': 'REDR',
    'line':
        'My scores are defensible. The ones in chalk are better. That is the part I cannot file.',
    'goal': 'Find who is scoring the annex before the next grade is enforced.',
    'tests': [
      'Match the chalk hand against annex shift logs.',
      'Ask which doors the scores have appeared on, in order.',
    ],
    'truths': [
      'A former Redrock auditor is living in the vent system and grading the facility that erased her.',
      'Elara own night team is chalking warnings it cannot put in writing.',
    ],
    'faction': 'Redrock Security Consortium',
    'stages': [
      'The ash thickens over the causeway.',
      'A new score appears during the shift change.',
      'The annex vents reverse.',
    ],
    'fallback':
        'The chalk is annex-issue, from a store that has been sealed for a year.',
    'reward': 'A Redrock research annex that owes you an unfiled answer.',
    'actions': [
      '🔎 Photograph the score before the ash takes it.|Images of sealed research are contraband here.',
      '💬 Ask Elara which score she would defend last.|She will remember being asked.',
      '🛡️ Walk the causeway with the shift change.|Ash lung is a real price for curiosity.',
      '🤝 Offer the night team a channel that is not a file.|Channels offered become channels used.',
      '⚡ Chalk a score of your own and wait.|Graders answer graders.',
      '👁️ Watch the vent mouths through the ash fall.|Stillness in ash is information.',
    ]
  },
  'anchor': {
    'title': 'The shoal that holds',
    'locations': [
      'Unknown Regions · Anchor shoal',
      'Unknown Regions · Silent relay',
    ],
    'details': [
      'A distress call skips the same word twice.',
      'Compasses argue, then agree on the wrong bearing.',
      'Breath comes back a second early.',
    ],
    'beat':
        'Maren Ilvoss plans anchor placements for the Hollow Veil beyond the charted lanes, and one of her shoals has started holding ships that never entered it. The silent relay repeats their names in the wrong order.',
    'object': 'the split-circle seal',
    'actor': 'Maren Ilvoss',
    'actorClass': 'Strategist',
    'actorFaction': 'NOCT',
    'line':
        'An anchor holds a route open. This one is holding something else, and it learned the names from us.',
    'goal': 'Learn what the shoal is holding before the next ship is named.',
    'tests': [
      'Compare the relay name order against Veil placement logs.',
      'Ask Tovin Ashkar how a seal is seated, and how it is unseated.',
    ],
    'truths': [
      'A Precursor fragment is using the anchor as a harbour and paying in safe passage.',
      'A rival Veil cell seated a second seal and is collecting ships as leverage.',
    ],
    'faction': 'The Hollow Veil',
    'stages': [
      'The relay repeats a name not yet spoken.',
      'The shoal bearing shifts a degree.',
      'A held ship answers its own distress call.',
    ],
    'fallback':
        'The seal chalk marks are Veil work, but the second circle was drawn from inside.',
    'reward': 'A Veil anchor chart with one shoal honestly marked.',
    'actions': [
      '🔎 Read the seal circles from the relay side.|Reading a seal is a kind of touching it.',
      '💬 Ask Maren which name the relay should never say.|Names spoken here get repeated.',
      '🛡️ Hold the relay channel open for the held ships.|An open channel is a road both ways.',
      '🤝 Offer the Veil a witnessed unseating.|Witnesses to Veil work become Veil problems.',
      '⚡ Answer the distress call in the skipped word.|The shoal will know your voice.',
      '👁️ Let the relay finish its list and count the names.|Counting is also a kind of answer.',
    ]
  },
  'escrow': {
    'title': 'Held in good faith',
    'locations': [
      'Naboo · Free port bonded quay',
      'Kamino · Contract escrow gallery',
    ],
    'details': [
      'Bonded crates sweat in the Naboo sun.',
      'An escrow seal has been re-pressed over an older seal.',
      'The quay clerk keeps two ledgers and trusts neither.',
    ],
    'beat':
        'Brennic Tal audits bonded cargo for the Merchants Guild, and one escrow has been held in good faith by three different owners at once: a Naboo factor, a Kamino contract and a name that is only a seal. The Guild charter is the collateral.',
    'object': 'the re-pressed escrow seal',
    'actor': 'Brennic Tal',
    'actorClass': 'Cargo Auditor',
    'actorFaction': 'MERG',
    'line':
        'Escrow is trust with paperwork. Somebody has been spending the trust and filing the paperwork.',
    'goal': 'Establish who actually holds the escrow before the charter court does.',
    'tests': [
      'Compare the seal pressings against Guild die records.',
      'Ask the quay clerk which ledger the harbourmaster reads.',
    ],
    'truths': [
      'A Kamino contract registrar pledged the same escrow twice to cover a batch shortfall.',
      'The Guild itself quietly borrowed against the escrow to save a free port charter.',
    ],
    'faction': "Merchants' Guild",
    'stages': [
      'The charter court sends a runner.',
      'The bonded quay closes for audit.',
      'A third seal pressing appears.',
    ],
    'fallback':
        'The older seal under the new one is Guild-issue, from a die retired a decade ago.',
    'reward': 'A Guild escrow introduction that survives audit.',
    'actions': [
      '🔎 Lift the seal pressing under raking light.|Breaking a seal is a charter offence.',
      '💬 Ask Brennic who profits if the escrow is void.|Auditors remember who asked.',
      '🛡️ Stand witness at the quay while the ledgers are compared.|Witnesses to Guild audits get subpoenaed by charter.',
      '🤝 Offer the factor a witnessed settlement before court.|Settlements need a guarantor.',
      '⚡ Call the charter court runner by name.|Naming a runner makes you part of the filing.',
      '👁️ Let the audit close the quay and watch who leaves first.|First out is rarely first innocent.',
    ]
  },
  'refuge': {
    'title': 'The names we keep',
    'locations': [
      'Endor · Refuge rootline',
      'Jakku · Lost Fleet yard',
    ],
    'details': [
      'Refuge smoke rises where the drums allow.',
      'A registry page is weighted with a river stone.',
      'The rootline fence is mended with ship cable and patience.',
    ],
    'beat':
        'Tamsin Ardo keeps the Endor refuge for the Exiled and speaks for the Haven Council. Someone has been copying pages from the registry of displaced names, and the copies are surfacing at the Jakku yards with prices attached.',
    'object': 'the weighted registry page',
    'actor': 'Tamsin Ardo',
    'actorClass': 'Haven Scout',
    'actorFaction': 'EXIL',
    'line':
        'We keep the names so families can find each other. Somebody is selling the finding.',
    'goal': 'Trace the copied registry pages before the next family is priced.',
    'tests': [
      'Compare the copy hand against refuge visitor logs.',
      'Ask Jorun Pell who buys paper at the Lost Fleet yard.',
    ],
    'truths': [
      'A Returner scout is selling names to fund passage home for her own family first.',
      'A bounty broker planted a copyist in the refuge to harvest displaced identities.',
    ],
    'faction': 'The Exiled',
    'stages': [
      'The drums change pattern at dusk.',
      'A copied page surfaces with a price.',
      'The rootline fence is cut, politely.',
    ],
    'fallback':
        'The river stone on the page is Endor stone; the copyist stood in this room.',
    'reward': 'The Haven Council trust, and a refuge door that opens for you.',
    'actions': [
      '🔎 Read the registry page margins for copy marks.|Handling the registry is a Council matter.',
      '💬 Ask Tamsin which names are most at risk.|She will weigh you before answering.',
      '🛡️ Walk the rootline with the wall-keepers.|The forest prices curiosity in bites.',
      '🤝 Offer the Council a witnessed copy of your own findings.|Findings shared become Council record.',
      '⚡ Confront the yard buyer with a priced page.|Buyers of names collect sellers too.',
      '👁️ Let the drums finish and see who does not come in.|Absence is a kind of signature.',
    ]
  },
  'deadletter': {
    'title': 'The letter that arrived twice',
    'locations': [
      'Corellia · Charter dead-letter kiosk',
      'Nar Shaddaa · Quiet Exchange booth',
    ],
    'details': [
      'A dead-letter kiosk hums with unclaimed post.',
      'Two identical seals, one warm, one cold.',
      'The booth curtain moves without wind.',
    ],
    'beat':
        'Odessa Cho prices information at the Nar Shaddaa exchange for the Shadow Brokers, and a dead letter has arrived twice: once at her booth, once at a Corellia charter kiosk, with one line different. The different line is a name.',
    'object': 'the twice-arrived letter',
    'actor': 'Odessa Cho',
    'actorClass': 'Intelligence Broker',
    'actorFaction': 'SHBR',
    'line':
        'A dead letter is a promise nobody collected. Two of them is a threat with postage.',
    'goal': 'Learn which letter is the forgery before the name in it is used.',
    'tests': [
      'Compare the seal wax against Broker die records.',
      'Ask Corin Vask who verified the first arrival.',
    ],
    'truths': [
      'A source is warning the Brokers that their vault is already read.',
      'A rival broker is seeding a false name to burn a real source.',
    ],
    'faction': 'Shadow Brokers',
    'stages': [
      'The kiosk posts its unclaimed list.',
      'The booth curtain stills.',
      'A third letter is announced, not delivered.',
    ],
    'fallback':
        'The cold seal was pressed with a Broker die; the warm one was pressed by hand.',
    'reward': 'A Shadow Broker dead-drop that answers when you knock.',
    'actions': [
      '🔎 Compare the two letters line by line.|Reading Broker post is a debt.',
      '💬 Ask Odessa what the different line costs.|Prices quoted become prices owed.',
      '🛡️ Watch the kiosk while the list is posted.|Watchers get catalogued too.',
      '🤝 Offer a witnessed burn of the false letter.|Burning evidence is also a message.',
      '⚡ Post a reply to the dead-letter address.|Replies prove the address lives.',
      '👁️ Let the third letter arrive and see who flinches.|Flinches are a currency here.',
    ]
  },
  'beacon': {
    'title': 'The light below the canopy',
    'locations': [
      'Kashyyyk · Canopy beacon',
      'Kashyyyk · Shadowlands route marker',
    ],
    'details': [
      'Sap coats the ladder rungs, warm as skin.',
      'A route beacon blinks below the canopy, where no route is charted.',
      'The forest sways without wind.',
    ],
    'beat':
        'Fenwick Arlo charts lost routes through the Kashyyyk approaches for the Wayfarers Exchange, and a beacon has lit below the canopy on a route the Wookiee guides say was closed in honour. Something is asking to be rescued, or asking rescuers to descend.',
    'object': 'the uncharted beacon',
    'actor': 'Fenwick Arlo',
    'actorClass': 'Route Scout',
    'actorFaction': 'WAYF',
    'line':
        'A beacon is a promise that somebody wants finding. Below the canopy, promises have teeth.',
    'goal': 'Establish who lit the beacon before a rescue crew descends.',
    'tests': [
      'Compare the blink pattern against Exchange rescue codes.',
      'Ask Rorvakk what the honour closure on this route cost.',
    ],
    'truths': [
      'A stranded crew lit the beacon and is rationing air in the Shadowlands dark.',
      'A tribute convoy is using a rescue beacon to pull Wayfarer crews off the charted lanes.',
    ],
    'faction': "Wayfarers' Exchange",
    'stages': [
      'The beacon pattern changes to distress.',
      'Canopy guides close the ladder road.',
      'Something below answers the blink.',
    ],
    'fallback':
        'The beacon is Exchange-issue, from a crew lost two seasons ago.',
    'reward': 'A Wayfarer route chart with the closed lane honestly marked.',
    'actions': [
      '🔎 Read the blink pattern against the rescue code book.|Reading distress obliges response.',
      '💬 Ask Fenwick which crew the beacon was issued to.|Lost crews have families on the lanes.',
      '🛡️ Hold the ladder road while the guides decide.|Holding Wookiee roads is an honour matter.',
      '🤝 Offer the guides a witnessed descent, their terms.|Terms set in honour bind in honour.',
      '⚡ Answer the beacon with the Exchange all-clear.|An answer tells the dark you are coming.',
      '👁️ Let the pattern repeat and time what changes.|Timing distress is also a decision.',
    ]
  },
  'tithe': {
    'title': 'The second counting house',
    'locations': [
      'Nal Hutta · Tribute counting house',
      'Mandalore · Night convoy muster',
    ],
    'details': [
      'Tribute chits change hands without being spent.',
      'A second counting table stands folded against the wall.',
      'The convoy muster board lists a ship twice.',
    ],
    'beat':
        'Serafina Dross negotiates the Shadow Collective bargain at the Hutt court, and tribute is being counted a second time in a house that does not exist on the court plan. The night convoys out of Mandalore are paying the difference.',
    'object': 'the folded counting table',
    'actor': 'Serafina Dross',
    'actorClass': 'Syndicate Broker',
    'actorFaction': 'SHCO',
    'line':
        'The Collective bargain holds because everyone is cheated equally. Somebody is being cheated extra.',
    'goal': 'Find the second counting house before the syndicates recount with guns.',
    'tests': [
      'Trace a tribute chit from court table to convoy muster.',
      'Ask Orlan Pyke what the clans were promised this season.',
    ],
    'truths': [
      'A Hutt factor is skimming the Collective tribute to buy a rival syndicate quiet.',
      'The Collective itself runs the second count to test which syndicates notice.',
    ],
    'faction': "Maul's Shadow Collective",
    'stages': [
      'The court recount is announced.',
      'A night convoy musters early.',
      'The folded table is unfolded.',
    ],
    'fallback':
        'The second table bears Hutt court joinery and Collective chalk marks.',
    'reward': 'A Collective liaison who answers before the convoy sails.',
    'actions': [
      '🔎 Follow one chit through both countings.|Chits remember hands.',
      '💬 Ask Serafina who is cheated extra.|Brokers price their answers.',
      '🛡️ Stand witness at the recount.|Witnesses to tribute become part of the bargain.',
      '🤝 Offer the factor a witnessed amnesty for the skim.|Amnesty needs a guarantor syndicates accept.',
      '⚡ Name the second house in open court.|Naming it makes it real, and taxable.',
      '👁️ Let the convoy muster and watch who pays twice.|Double payment is a confession.',
    ]
  }
};
