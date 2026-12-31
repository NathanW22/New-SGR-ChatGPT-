import 'npc_compiler.dart';
import 'story_bank.dart';

const storyLocks = {
  'case': [
    'port', 'frontier', 'court', 'ruins', 'underworld', 'gate',
    'choir', 'till', 'prison', 'vault', 'cathedral', 'cantina',
    'desk', 'forge', 'temple', 'clan', 'boardroom', 'archive',
    'front', 'foundry', 'ice', 'jungle', 'station', 'shrine',
    'referral', 'warrant', 'shotcaller', 'audit',
    'pack', 'ashworks', 'anchor', 'escrow',
    'refuge', 'deadletter', 'beacon', 'tithe'
  ],
  'pace': [
    'immediate', 'tight', 'patient', 'slow',
    'instant', 'brief', 'measured', 'lingering'
  ],
  'voice': [
    'terse', 'courteous', 'wry', 'guarded',
    'formal', 'blunt', 'warm', 'solemn'
  ],
  'motive': [
    'protect', 'repay', 'expose', 'escape',
    'warn', 'recruit', 'conceal', 'atone'
  ],
  'approach': [
    'observation',
    'dialogue',
    'protection',
    'exchange',
    'intervention',
    'patience'
  ],
  'interpretation': ['first', 'second'],
  'detail': ['first', 'second', 'third'],
  'complication': [
    'witness', 'custody', 'debt', 'publicity',
    'delay', 'collateral', 'loyalty', 'access'
  ],
};

// Keyed by story, never by display name. Some seeds use longer titles or aliases.
const storyRoster = {
  'choir': 'FORB008',
  'till': 'VAGA010',
  'prison': 'AEGI008',
  'vault': 'PREC003',
  'cathedral': 'PREC004',
  'cantina': 'CIV002',
  'desk': 'CRIM001',
  'forge': 'MAND001',
  'temple': 'JEDI002',
  'clan': 'NIGH001',
  'boardroom': 'CORP002',
  'archive': 'PREC001',
  'front': 'CLONE001',
  'foundry': 'CORP005',
  'ice': 'RUNR004',
  'jungle': 'HUNT002',
  'station': 'VAGA012',
  'shrine': 'ARC-ZV',
  'referral': 'REPU001',
  'warrant': 'AEGI013',
  'shotcaller': 'BLAC006',
  'audit': 'AEGI015',
  'pack': 'HUNT001',
  'ashworks': 'REDR008',
  'anchor': 'NOCT001',
  'escrow': 'MERG002',
  'refuge': 'EXIL001',
  'deadletter': 'SHBR005',
  'beacon': 'WAYF003',
  'tithe': 'SHCO002'
};

const motives = {
  'protect':
      'Keep a dependent out of the official account. Offer a private route to cooperate.',
  'repay':
      'Settle a favor without naming the creditor. A small concession can open the conversation.',
  'expose':
      'Get independent corroboration before speaking publicly. A second source matters more than money.',
  'escape':
      'Leave before the next shift arrives. A safe exit is worth more than a promise.',
  'warn':
      'Pass a warning without being named as its source. Proof that it arrived matters more than thanks.',
  'recruit':
      'Test whether a stranger can be trusted with a small task before offering a larger one.',
  'conceal':
      'Keep one fact out of every record. A plausible, boring explanation is the safest cover.',
  'atone':
      'Repair an old harm without asking for forgiveness. Let the work speak before any confession.'
};
const costs = {
  'witness':
      'A witness can help but will be seen helping. Give them a chance to decline.',
  'custody':
      'Moving the evidence could break its chain of custody. Make a record first.',
  'debt':
      'A useful favor may create an obligation. State the price before an agreement.',
  'publicity':
      'Public proof could endanger a source. Offer a quieter way to verify it.',
  'delay':
      'Every hour spent verifying closes another door. Say what waiting will cost.',
  'collateral':
      'Something valued must stay behind as surety. Name who holds it and when it returns.',
  'loyalty':
      'Helping here means refusing someone else. Do not pretend both promises can stand.',
  'access':
      'The way in is open once, under one name. A second visit will be remembered.'
};
const voices = {
  'terse':
      'Use short clauses and one concrete fact. Let silence carry the request.',
  'courteous':
      'Use a title, then ask permission before an uncomfortable question.',
  'wry':
      'Make one dry observation about the situation. Drop the humor when danger becomes personal.',
  'guarded':
      'Answer the literal question. Volunteer one precise detail only after trust is earned.',
  'formal':
      'Use full titles and complete sentences. Let protocol carry the threat.',
  'blunt':
      'State the price and the deadline first. Soften nothing, threaten nothing.',
  'warm':
      'Ask after people by name before business. Remember one kindness and repay it plainly.',
  'solemn':
      'Speak as if the words will be recorded. Pause before names of the dead.'
};

String? environment(String location) {
  final l = location.toLowerCase();
  // Specific authored places first, so e.g. a cantina booth or transfer
  // dock reaches its own case instead of the generic keyword below.
  // The original six generic patterns keep their keywords and order.
  for (final e in {
    'pack': 'wreck spine|scavenger exchange',
    'ashworks': 'ash causeway|research annex|mustafar',
    'anchor': 'anchor shoal|silent relay|unknown regions',
    'escrow': 'bonded quay|contract escrow|free port',
    'refuge': 'refuge rootline|lost fleet yard|endor',
    'deadletter': 'dead-letter kiosk|quiet exchange booth',
    'beacon': 'canopy beacon|shadowlands route|kashyyyk',
    'tithe': 'tribute counting|night convoy muster|nal hutta',
    'shotcaller': 'yard cages|pod gallery',
    'audit': 'classification block|audit gallery',
    'referral': 'liaison annex|referral docket',
    'warrant': 'warrant board|bounty posting',
    'gate': 'gate perimeter|breach perimeter',
    'choir': 'low choir|choir|service lift',
    'till': 'sooted till|fuel annex|undercity stair',
    'prison': 'aegis accord prison|intake gallery|transfer dock',
    'vault': 'precursor vault|archive throat',
    'cathedral': 'bleeding cathedral|frozen nave|kyber throat',
    'cantina': 'mos eisley|cantina booth|docking bay 94',
    'boardroom': 'charter desk|patent vault|boardroom',
    'desk': 'faction desk|desk row|vertical city',
    'forge': 'forge row|clan landing|sundari',
    'temple': 'jedi temple|senate transit',
    'clan': 'rancor rim|ichor pool',
    'archive': 'temple archive|kwa ruin',
    'front': 'field hospital|supply trench|outer rim fronts',
    'foundry': 'droid foundry|foundry floor|scrap exchange',
    'ice': 'ice shelf|perimeter trench|hoth',
    'jungle': 'fungus field|landing scar|felucia',
    'station': 'centerpoint|docking spine|gravity gallery',
    'shrine': 'first temple|caretaker village|ahch-to',
    'port':
        'transfer concourse|customs|dock|gantry|quay|transit|spaceport|hangar|boarding',
    'ruins': 'ruin|shrine|sanctuary|tomb',
    'court': 'delegat|embassy|treaty|senate|council|diplomat',
    'frontier': 'settlement|farm|reservoir|outpost|cistern',
    'underworld': 'market|exchange|cantina|bazaar'
  }.entries) {
    if (RegExp(e.value).hasMatch(l)) return e.key;
  }
  return null;
}

/// Read-only hypothetical scene. Only a host can select and commit details.
RecordMap forge(RecordMap request, {RecordMap? snapshot}) {
  if (request.keys
      .any((k) => !['seed', 'locks', 'location', 'reroll'].contains(k)))
    throw const FormatException('Unknown story field');
  final seed = request['seed'];
  if (seed is! String || seed.trim().isEmpty || seed.length > 100)
    throw const FormatException('Provide a short seed');
  final locks = RecordMap.from(request['locks'] ?? {}),
      counters = RecordMap.from(request['reroll'] ?? {});
  for (final entry in locks.entries) {
    if (storyLocks[entry.key]?.contains(entry.value) != true)
      throw FormatException('Invalid lock: ${entry.key}');
  }
  for (final entry in counters.entries) {
    if (!storyLocks.containsKey(entry.key) ||
        entry.value is! int ||
        entry.value < 0 ||
        entry.value > 1000000) throw const FormatException('Invalid reroll');
  }
  final records = snapshot?['records'], ctx = records?['context_pack'];
  final loc = ctx?['loc'] ?? request['location'];
  if (loc != null && (loc is! String || loc.trim().isEmpty || loc.length > 180))
    throw const FormatException('Invalid location');
  if (ctx != null &&
      request.containsKey('location') &&
      request['location'] != loc)
    throw const FormatException('Cannot relocate the campaign');
  if (records != null &&
      (records['character']['alive'] != true || ctx['pending_action'] != null))
    throw const FormatException(
        'Resolve the campaign state before planning a new scene');
  final active = records?['gate_run']?['active'] == true;
  if (active)
    throw const FormatException(
        'Use the current Gate room dossier and resolver. No competing encounter can be inserted.');
  final inferred = loc == null ? null : environment(loc);
  // A case locked at one of its own authored locations is always
  // compatible, even where two cases share a place (Kwa ruin steps)
  // and the keyword map can only name one of them.
  final lockedCase = locks['case'];
  final authored = lockedCase != null &&
      loc is String &&
      (cases[lockedCase]!['locations'] as List)
          .any((l) => (l as String).toLowerCase() == loc.trim().toLowerCase());
  if (inferred != null &&
      lockedCase != null &&
      lockedCase != inferred &&
      !authored)
    throw const FormatException('Case incompatible with location');
  if (loc != null && inferred == null && !locks.containsKey('case'))
    throw const FormatException(
        'Select a compatible case for this unrecognized site');
  final roll = Rolls(seed);
  String draw(String key) {
    final pool = storyLocks[key]!;
    final start = roll.num('story/$key', 0, pool.length - 1);
    return locks[key] ??
        pool[(start + (counters[key] as int? ?? 0)) % pool.length];
  }

  final fields = {
    for (final key in storyLocks.keys)
      key: key == 'case' && inferred != null && !locks.containsKey('case')
          ? inferred
          : draw(key)
  };
  final key = fields['case']!, c = cases[key]!;
  List<String> list(String k) => List<String>.from(c[k] as List);
  final location = loc ?? roll.pick('location', list('locations'));
  final phase = fields['pace']!;
  final minutes =
      const {
        'immediate': 3,
        'tight': 15,
        'patient': 60,
        'slow': 240,
        'instant': 1,
        'brief': 8,
        'measured': 30,
        'lingering': 120
      }[phase]!;
  final detail =
      list('details')[storyLocks['detail']!.indexOf(fields['detail']!)];
  final picks = storyLocks['approach']!;
  final offset = picks.indexOf(fields['approach']!);
  final actions = list('actions');
  final options = <String>[], resolution = <RecordMap>[];
  for (var index = 0; index < 6; index++) {
    final i = (offset + index) % 6, pair = actions[i].split('|');
    options.add(pair.first);
    resolution.add({
      'intent': picks[i],
      'attempt': pair.first,
      'risk': pair.last,
      'check': const [
        'Sense or technical skill',
        'Credibility and what the contact could know',
        'Time, cover and witnesses',
        'Resources and meaningful agreement',
        'Risk, tools and reversibility',
        'Deadline and line of sight'
      ][i]
    });
  }
  final clock =
      records?['clock_state'] ?? {'day': 1, 'turn': 0, 'local_time': '12:00'};
  final id = 'story-${clock["turn"]}-${roll.hash.toRadixString(16)}-$key';
  final plan = <String, dynamic>{
    'schema': 1,
    'recipe': {
      'generator': 'story-forge',
      'version': '1.8.0',
      'request': request,
      'source': ['lib/core/story_forge.dart', 'lib/core/story_bank.dart'],
      'method':
          'Select a linked case. Preserve explicit locks, rotate keyed fields, and separate proposals from visible options.'
    },
    'id': id,
    'status': 'proposal',
    'seed': seed,
    'fields': fields,
    'basis': {
      'location': location,
      'day': clock['day'],
      'turn': clock['turn'],
      'time': clock['local_time'],
      if (ctx != null) ...{
        'revision': snapshot!['revision'],
        'checkpoint': snapshot['sha256'],
        'objective': ctx['objective'] ?? ctx['chapter']
      }
    },
    'preview': {
      'title': c['title'],
      'location': location,
      'opening': '$detail ${c["beat"]}',
      'objective': c['goal'],
      'choices': options,
      'custom_input': true
    },
    'private': {
      'place': {
        'anchor': location,
        'sensoryCue': detail,
        'focus': c['object'],
        'access': 'Check the saved route and access before entry.'
      },
      'contact': {
        'role': c['actor'],
        'reason': 'They can identify ${c["object"]}.',
        'motive': motives[fields['motive']],
        'voice': voices[fields['voice']],
        'sample': c['line'],
        'limit':
            'Use only firsthand observations. The underlying explanation remains unconfirmed.'
      },
      'mission': {
        'ask': c['goal'],
        'stake': costs[fields['complication']],
        'opportunity': c['reward'],
        'exit':
            'Leave the obligation unaccepted. Only established clocks continue.'
      },
      'evidence': {
        'lead': c['object'],
        'hypothesis':
            list('truths')[fields['interpretation'] == 'first' ? 0 : 1],
        'independentChecks': list('tests'),
        'custody': 'Unclaimed. Record the actual holder if acquired.'
      },
      'pressure': {
        'minutesPerStage': minutes,
        'proposedAuthority': c['faction'],
        'stages': list('stages')
      },
      'resolution': resolution,
      'aftermath': {
        'success': c['reward'],
        'partial':
            'Verify one clue at the cost of a visible complication. ${costs[fields["complication"]]}',
        'setback': c['fallback'],
        'callback':
            'On return, check who now controls ${c["object"]} and who witnessed the choice.'
      },
      'art': {
        'subject': '$location. $detail ${c["beat"]}',
        'focus': c['object'],
        'visibility': 'Show only approved details. Keep the explanation hidden.'
      },
    }
  };
  final time = clock['local_time'];
  final hour = time is String ? int.tryParse(time.split(':').first) : null;
  plan['bridges'] = {
    'npc': {
      'kind': storyRoster.containsKey(key) ? 'roster' : 'generate',
      if (storyRoster.containsKey(key)) ...{
        'npc_id': storyRoster[key],
        'actor': c['actor'],
        'instruction': 'Resolve by stable ID and verified aliases before any generation. Use the locked request only for missing details after checking the original sheet. Never duplicate or teleport this actor.'
      },
      'locationName': location,
      'day': clock['day'],
      'hour': hour ?? 12,
      'turn': clock['turn'],
      'knownNames': [
        for (final n in records?['npcs']?['records'] ?? [])
          if (n['name'] is String) n['name']
      ],
      'request': {
        'locationId': location,
        'npcRequests': [
          {
            'reason':
                'Identify ${c["object"]} in the proposed ${c["title"]} encounter.',
            // Named actors carry an actorClass/actorFaction split so
            // the compiler resolves them through an eligible catalog
            // class; class-actors keep the original NONE bridge.
            'locks': {
              if (c['actorClass'] != null) 'name': c['actor'],
              'class': c['actorClass'] ?? c['actor'],
              'faction': c['actorFaction'] ?? 'NONE'
            }
          }
        ]
      }
    },
    'world_updates': {
      'register': [
        {
          'kind': 'operation',
          'id': id,
          'location': location,
          'interval': minutes,
          'faction': c['faction'],
          'stages': list('stages')
        }
      ]
    },
  };
  return plan;
}
