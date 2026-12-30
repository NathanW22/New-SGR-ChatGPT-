// Optional campaign branch. This emits NPC sheets only, never a gameplay turn.
import 'dart:convert';
import 'dart:io';
import '../lib/core/npc_compiler.dart';

// Calling name | gender | age | species | compiler class | public role | months
// | known circuit | prior connection | credible request | communication limit
const circles = <String, List<String>>{
  'Vagabond': [
    'Sera Dain|Female|42|Human|Transport Specialist|Night dispatch lead|47|Guild dispatch|She taught you to recognize a reroute by the pause before the destination code.|Identify who changed a freight slot.|The duty dispatcher can read traffic.',
    'Orris Kel|Male|51|Duros|Freighter Captain|Long-haul captain|45|Ship mailbox|You spent a crossing fixing the sound his port stabilizer made at idle.|Compare a departure time against regular freight runs.|Messages wait until his next buoy pass.',
    'Nima Voss|Female|34|Twi’lek|Pilot|Relief pilot|38|Crew channel|She flew your first cover rotation and still calls you by the wrong seat number on purpose.|Recognize a ship by its approach pattern.|Keep your real name off the crew channel.',
    'Halen Drex|Male|36|Zabrak|Mechanic|Transponder fitter|32|Service desk|He once found two ships wearing the same hull number on your repair list.|Check whether a hull serial fits its shipyard.|He works from a serial, never a rumor.',
    'Tal Renna|Female|39|Pantoran|Transporter|Cargo claims agent|27|Claims inbox|You were the only witness willing to sign her damaged freight report.|Compare a disputed seal with the claims register.|A claim creates a searchable paper trail.',
    'Varo Pell|Male|44|Human|Explorer|Route surveyor|19|Survey beacon|His penciled detour saved you a night inside a customs cordon.|Check whether a service route still exists.|Replies are batched between surveys.',
  ],
  'Temple': [
    'Ilen Marr|Female|48|Mirialan|Librarian|Temple archivist|190|Archive desk|She kept a stool beside the high shelves for you and never forgot which books you returned late.|Find a public registry entry by its older spelling.|Requests are logged under your Order identity.',
    'Corren Vale|Male|30|Human|Sentinel|Former sparring partner|201|Personal comlink|He could always tell when you were favoring your left side. You last trained together before going undercover.|Ask which patrol desk handles a district.|He will not disclose a patrol assignment.',
    'Pava Tir|Female|55|Togruta|Healer|Temple infirmary supervisor|218|Infirmary desk|She was the first person to insist you take a full day off after training.|Interpret unfamiliar medical terminology.|She protects patient names and records.',
    'Daro Ess|Male|61|Human|Temple Artisan|Saber workshop tutor|155||He let you ruin three emitters before explaining why all three had failed.|Recognize the tool marks on a precision component.|His old extension has been reassigned. Ask at the workshop.',
  ],
  'Docks': [
    'Kesa Rinn|Female|37|Rodian|Dockworker|Berth marshal|23|Quay switchboard|You helped move a disabled tug before it cost her a full shift of docking fees.|Check a berth assignment or a change of tug.|The quay records incoming calls.',
    'Jorad Fenn|Male|46|Human|Investigator|Cargo loss investigator|16|Claims line|You gave him a clean timeline when a dockside insurer blamed the wrong crew.|Trace a carrier through its insurer.|He needs a claim number before opening a file.',
    'Siva Thale|Female|28|Nautolan|Courier|Express courier|11|Courier dispatch|You recognize each other from the midnight run between the freight lifts.|Estimate how long a hand delivery would take.|She never names a client.',
    'Bex Dallo|Male|40|Duros|Pilot|Harbor tug pilot|9|Tug frequency|You traded him an engine diagnostic for a tow in heavy traffic.|Ask which ships needed tug assistance.|The entire tug pool can hear the call.',
    'Neris Korr|Female|33|Human|Translator|Freight interpreter|7||You shared a customs bench while she corrected three contradictory bills of lading.|Read an unfamiliar port abbreviation.|She only takes meetings at the exchange.',
  ],
  'Workshop': [
    'Tovan Jett|Male|58|Human|Engineer|Drive engineer|43|Workshop line|You split the cost of a used test stand and still exchange calibration notes.|Compare a drive signature against a model family.|He needs a clean reading.',
    'Anja Brell|Female|35|Zabrak|Merchant|Parts wholesaler|31|Trade terminal|She is the only vendor who ever refunded you for an overfilled crate.|Find which yards stock a particular replacement part.|Quotes are public to her sales staff.',
    'Lio Sen|Male|32|Mirialan|Technician|Comms bench technician|26|Bench comlink|The two of you spent a morning chasing a fault that vanished whenever the case was open.|Identify the maker of a relay component.|He can identify hardware, not who used it.',
    'Mira Quell|Female|41|Human|Physician|Freighter crew physician|21|Clinic desk|You rebuilt the cooling unit in her mobile clinic during a supply delay.|Ask where a crew can get treatment off shift.|The desk accepts no confidential details.',
    'Den Orro|Male|53|Pantoran|Journalist|Shipping correspondent|13||He returned your notes after a trade interview and kept your cover name out of print.|Find a company name in old shipping notices.|His newsroom closed. Look for him at the trade exchange.',
  ]
};

List<RecordMap> buildNetwork() {
  final rows = <RecordMap>[];
  for (final circle in circles.entries) {
    final faction = switch (circle.key) {
      'Temple' => 'JEDI',
      'Vagabond' => 'VAGA',
      _ => 'NONE'
    };
    final place = switch (circle.key) {
      'Temple' => 'Coruscant',
      'Vagabond' => 'Corellia',
      _ => 'Nar Shaddaa'
    };
    for (final line in circle.value) {
      final f = line.split('|');
      final name = f[0],
          id = 'circle-' + name.toLowerCase().replaceAll(' ', '-');
      final locks = {
        'name': name,
        'sex': f[1],
        'age': int.parse(f[2]),
        'species': f[3],
        'class': f[4],
        'faction': faction,
        if (faction != 'NONE') 'stage': 'Full member',
        if (faction == 'VAGA') 'wing': 'Independent Operators'
      };
      final npc =
          NpcCompiler.generate(id, locks: locks, location: place, reason: f[8]);
      rows.add({
        ...npc,
        'known': true,
        'public_name': name,
        'public_role': f[5],
        'public_contact': {
          'circle': circle.key,
          'relationship_months': int.parse(f[6]),
          'relationship': f[8],
          if (f[7].isNotEmpty) 'channel': f[7],
          'facts': [
            {'label': 'Ask about', 'text': f[9]},
            {'label': 'Limit', 'text': f[10]}
          ],
          'origin': 'network-152'
        }
      });
    }
  }
  final pool = <RecordMap>[];
  for (final p in rows) {
    final c = p['public_contact'];
    final peers = rows
        .where((n) => n != p && n['public_contact']['circle'] == c['circle'])
        .toList();
    final ties = <RecordMap>[
      {'id': 'rick_skywalker', 'basis': c['relationship']},
      for (final peer in peers)
        {
          'id': peer['id'],
          'basis': 'Prior work together through the ' + c['circle'] + ' circle.'
        }
    ];
    c['connections'] = peers.map((a) => a['id']).toList();
    p['dossier'][ContactWeb.key] =
        ContactWeb.realize(p, c['relationship'] + ' ' + p['public_role'],
            registry: [
              {'id': 'rick_skywalker', 'name': 'Rick Skywalker'},
              ...rows.where((n) => n != p),
              ...pool
            ],
            ties: ties);
    pool.addAll(List<RecordMap>.from(p['dossier'][ContactWeb.key]['people']));
  }
  return rows;
}

void main() => stdout.write(jsonEncode(buildNetwork()));
