part of 'npc_compiler.dart';

// Resolve versioned vocabulary references from the owning occupation table.
// Positions are pinned by FV001 and FV002 in the compatibility fixture.
const rolePositions = {'FV001': ('SITH', 2), 'FV002': ('SITH', 4)};

String resolveJob(String ref) {
  final slot = rolePositions[ref];
  if (slot == null) return ref;
  return (catalog[slot.$1]!['classes'] as List)[slot.$2] as String;
}

final classRoles = {
  for (final row in classRoleRefs.entries)
    row.key: row.value.map(resolveJob).toList(growable: false)
};

const buildKeys = {
  'classId',
  'pathId',
  'secondaryPathId',
  'perkId',
  'secondPerkId'
};

/// Propagate a locked specialty to its required class or primary path before
/// filtering jobs. Never relax a supplied constraint in order to make a draw.
RecordMap normalizeBuildLocks(RecordMap input) {
  final locks = {...input};
  void pin(String k, String v) {
    if (locks.containsKey(k) && locks[k] != v) {
      throw const FormatException('Incompatible class, path or perk lock');
    }
    locks[k] = v;
  }

  final job = locks['class'];
  if (job != null &&
      !catalog.values
          .any((group) => (group['classes'] as List).contains(job))) {
    final id = classNames.entries.where((e) => e.value == job).firstOrNull?.key;
    if (id != null) {
      pin('classId', id);
      locks.remove('class');
    }
  }
  for (final k in ['perkId', 'secondPerkId']) {
    if (!locks.containsKey(k)) continue;
    final owners = perkOwners[locks[k]];
    if (owners == null) throw const FormatException('Unknown specialty');
    for (final id in owners) {
      pin(classNames.containsKey(id) ? 'classId' : 'pathId', id);
    }
  }
  if ((locks.containsKey('perkId') &&
          locks['perkId'] == locks['secondPerkId']) ||
      (locks.containsKey('classId') &&
          !classNames.containsKey(locks['classId'])) ||
      ['pathId', 'secondaryPathId'].any((key) =>
          locks.containsKey(key) && !pathNames.containsKey(locks[key])) ||
      (locks.containsKey('pathId') &&
          locks['pathId'] == locks['secondaryPathId'])) {
    throw const FormatException('Use distinct valid paths and specialties');
  }
  if (locks['classId'] == 'CLS-12') pin('sex', 'Female');
  return locks;
}

List<String> occupations(String faction, RecordMap locks, {bool gate = false}) {
  if (faction == 'PREC' && buildKeys.any(locks.containsKey)) return [];
  final jobs = [
    ...List<String>.from(catalog[faction]!['classes'] as List),
    if (gate && faction == 'NONE') ...['Desert Raider', 'Fugitive']
  ];
  final id = locks['classId'];
  if (id == null) return jobs;
  if (locks['class'] == null && jobs.contains(classNames[id]))
    return [classNames[id]!];
  return jobs.where(classRoles[id]!.contains).toList();
}

/// Additional keyed draws preserve existing occupations, inventory and stats.
RecordMap classBuild(Rolls roll, String job, String sex, RecordMap locks) {
  final candidates = classRoles.keys
      .where((k) =>
          classRoles[k]!.contains(job) && (sex == 'Female' || k != 'CLS-12'))
      .toList();
  if (candidates.isEmpty && !buildKeys.any(locks.containsKey)) return {};
  final id = locks['classId'] ??
      classNames.keys.where((k) => classNames[k] == job).firstOrNull ??
      roll.pick('build1.class', candidates);
  if (!candidates.contains(id))
    throw const FormatException('Class incompatible with occupation');
  final primary = locks['pathId'] ??
      roll.pick(
          'build1.path',
          [...preferredPaths[id]!, ...preferredPaths[id]!, ...pathNames.keys]
              .where((k) => k != locks['secondaryPathId'])
              .toList());
  final second = locks['secondaryPathId'] ??
      roll.pick(
          'build1.second', pathNames.keys.where((k) => k != primary).toList());
  final signature = 'PRK-SIG-$id-$primary';
  final pool = [signature, ...perkPools[id]!, ...perkPools[primary]!];
  final first = locks['perkId'] ??
      (locks['secondPerkId'] != signature
          ? signature
          : roll.pick('build1.first', pool.skip(1).toList()));
  final other = locks['secondPerkId'] ??
      roll.pick('build1.other', pool.where((k) => k != first).toList());
  if (!pool.contains(first) || !pool.contains(other) || first == other) {
    throw const FormatException('Specialty outside the eligible pool');
  }
  return {
    'buildVersion': 1,
    'classId': id,
    'archetype': classNames[id],
    'pathId': primary,
    'primaryPath': pathNames[primary],
    'secondaryPathId': second,
    'secondaryPath': pathNames[second],
    'perkId': first,
    'secondPerkId': other,
    'specialties': [perkNames[first], perkNames[other]],
  };
}
