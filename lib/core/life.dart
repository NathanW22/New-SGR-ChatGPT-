import 'gate.dart';

class Life {
  final String id, faction, role;
  Life(this.id, this.faction, this.role);
  factory Life.fromRow(Map row) => Life(row['npc_id'],
      (row['faction_id'] as String).split(' ').first, row['role']);
  int get key => keyOf(id);
  int get start => [5, 7, 9, 12, 16, 20][key % 6];
  int slot(int hour) => (hour - start) % 24;
  bool onDuty(int hour) =>
      slot(hour) >= 1 && slot(hour) <= 10 && slot(hour) != 5;
  bool get nonhumanCycle =>
      role.contains('fragment') ||
      role.contains('consciousness') ||
      role.contains('organization') ||
      role.contains('cultists') ||
      role == 'Individual Gate Runners';
  String get aspiration {
    final job = role.toLowerCase();
    if (job.contains('mechanic') || job.contains('pilot'))
      return 'Keep a ship of my own flying without guild debt';
    if (job.contains('scholar') ||
        job.contains('archiv') ||
        job.contains('research'))
      return 'Prove a disputed reading before the archive is sealed';
    if (job.contains('diplomat') || job.contains('senator'))
      return 'Build a coalition that can survive a change of government';
    if (nonhumanCycle)
      return 'Preserve a working network through the next rupture';
    return [
      'Bring every member of my team home',
      'Build a reputation beyond my superiors',
      'Save enough for an independent posting',
      'Train a successor I can trust',
      'Find the source of the missing reports',
      'Keep my home out of the war',
      'Close one warrant without a body',
      'Hold a charter no syndicate can buy',
      'Reopen a route the charts gave up on',
      'Bring the displaced home by name'
    ][keyOf('$id/$role') % 10];
  }

  // Batch 3 pool lift: 6 -> 24 goals (fixture rows, existing six first).
  // Widening shifts seeded draws; land with a version bump.
  String goal(int day) => [
        'Check on an overdue contact',
        'Secure supplies for the next shift',
        'Follow up a disputed report',
        'Find someone willing to cover tomorrow',
        'Practice a weak skill',
        'Pay back an old favor',
        'Walk the perimeter before the light changes',
        'Audit the seal ledger twice',
        'Copy the disputed inscription before it is sealed',
        'Price the cargo before customs clocks it',
        'Chart an exit nobody else has marked',
        'Feed the crew before the next crossing',
        'Sit with the wounded until the medic returns',
        'Reconcile the tribute count aloud',
        'Test the beacon and log the drift',
        'Hide the registry copy where only family looks',
        'Verify the report by a second road',
        'Mend armour where the dent faces out',
        'Leave an offering without witnesses',
        'Check fuel and faces in one glance',
        'Prove the charter fee was accounted',
        'Name who is missing, then search',
        'Sharpen the blade the clan issued',
        'Write the letter that cannot be sent',
      ][(key + day) % 24];
  String activity(int day, int hour) {
    final n = slot(hour);
    if (nonhumanCycle)
      return n < 5
          ? 'Listening for signals'
          : n < 11
              ? 'Coordinating linked elements'
              : n < 16
                  ? 'Reconstructing records'
                  : 'Maintaining the network';
    if (n >= 16) return 'Resting off duty';
    if (n == 0) return 'Preparing for duty';
    if (n == 5) return 'Meal break';
    if (n == 11) return 'Handing over the shift';
    if (n >= 12) return n < 14 ? goal(day) : 'Personal time';
    if (day >= 100 && faction == 'JEDI')
      return 'Seeking a safe route out of sight';
    if (day >= 100 && faction == 'REPU') return 'Facing a change of command';
    return n < 5 ? 'Working as $role' : 'Handling duties as $role';
  }

  Map<String, Object> brief(int day, int hour) => {
        'activity': activity(day, hour),
        'privateGoal': goal(day),
        'privateAspiration': aspiration,
        'onDuty': onDuty(hour)
      };
}

// Sparse contacts keep their identity and lived record when a sheet is added.
class Contact {
  final String id, name, job, home, faction;
  final List<String> memory = [], injuries = [], gear = [];
  int trust = 0;
  bool joined = false;
  Map<String, dynamic>? sheet;
  Contact(this.id, this.name, this.job, this.home, this.faction);
  Life get life => Life(id, faction, job);
  factory Contact.local(String home, String job, String faction, int index) {
    final id = '$home/$job/$index', rng = Draw(id);
    const given = [
      'Vara',
      'Nilo',
      'Iven',
      'Tess',
      'Ona',
      'Kerr',
      'Sira',
      'Daro',
      'Renn',
      'Zeli',
      'Jori',
      'Sen'
    ];
    const family = [
      'Tarn',
      'Kell',
      'Pol',
      'Venn',
      'Rinn',
      'Lott',
      'Drel',
      'Cor',
      'Voss',
      'Vek',
      'Koro',
      'Tel'
    ];
    final c = Contact(
        id,
        '${given[rng.next(given.length)]} ${family[rng.next(family.length)]}',
        job,
        home,
        faction);
    c.gear.add('$job kit');
    return c;
  }
  void promote(String reason, int day, int hour) {
    if (reason.trim().isEmpty) throw ArgumentError('Promotion needs a reason');
    if (sheet != null) return;
    final r = Draw(id), level = 2 + r.next(7);
    final stats = {
      for (final k in ['VIT', 'STR', 'AGI', 'SEN', 'FRC', 'STM', 'INT', 'CRP'])
        k: 8 + r.next(7)
    };
    stats['CRP'] = r.next(12);
    stats['INT'] = 14 + r.next(4);
    final hp = stats['VIT']! * 2 + level * 10,
        fp = stats['FRC']! * 3 + level * 2,
        stam = stats['VIT']! * 2 + level * 5;
    sheet = {
      'id': id,
      'name': name,
      'home': home,
      'faction': faction,
      'age': 22 + r.next(31),
      'species': 'Human',
      'class': job,
      'paths': ['Local specialist', 'Field support'],
      'level': level,
      'xp': 0,
      'ap': 0,
      'credits': 50 + r.next(300),
      'stats': stats,
      'hidden': {
        for (final k in ['CHA', 'EMP', 'LUK', 'WIL', 'DEX', 'ENG', 'TRAUMA'])
          k: k == 'TRAUMA' ? injuries.length * 5 : 7 + r.next(9)
      },
      'hp': hp,
      'maxHp': hp,
      'fp': fp,
      'maxFp': fp,
      'stamina': stam,
      'maxStamina': stam,
      'abilities': [job, 'Read local terrain'],
      'perk': 'Home ground',
      'traits': [r.next(2) == 0 ? 'Deliberate' : 'Restless', 'Resourceful'],
      'voice': r.next(2) == 0
          ? 'Speaks in short questions'
          : 'Names people before problems',
      'backstory':
          'Worked as a $job on ${sites[home]!.name} before meeting the runner.',
      'aspiration': life.aspiration,
      'history': memory,
      'gear': gear,
      'injuries': injuries,
      'reason': reason,
      'promotedAt': [day, hour],
      'schedule': [for (int h = 0; h < 24; h++) life.activity(day, h)]
    };
  }

  void update(int day, int hour, String location, {bool inside = false}) {
    if (sheet == null) return;
    sheet!.addAll({
      'bonds': {'runner': trust},
      'joined': joined,
      'objective': life.goal(day),
      'day': day,
      'hour': hour,
      'location': joined ? location : home,
      'schedule': [
        for (int h = 0; h < 24; h++)
          joined && inside && h == hour ? 'On gate duty' : life.activity(day, h)
      ]
    });
  }
}
