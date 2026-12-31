import 'class_options.dart';
import 'generator_contract.dart';

/// Read-only menu. The second path is identity only. Existing custom entries
/// remain in the creator and never implicitly acquire a mechanical perk.
Map<String, dynamic> creationPreview(Map input) {
  checkGeneratorVersion(input);
  if (input.containsKey('generatorVersion')) {
    input = resolveLabels(input)..remove('generatorVersion');
    if (input.containsKey('pickNames')) {
      final names = input.remove('pickNames');
      if (names is! List || input.containsKey('picks'))
        throw const FormatException(
            'Supply one pair of specialty names or IDs.');
      input['picks'] = [for (final name in names) exactId(perkNames, name)];
    }
    if (input['pathId'] != null && input['pathId'] == input['secondaryPathId'])
      throw const FormatException('Select two distinct paths.');
  }
  if (input.isEmpty) {
    return {'classes': classNames, 'paths': pathNames, 'custom': true};
  }
  final cls = input['classId'];
  final primary = input['pathId'];
  final secondary = input['secondaryPathId'];
  if (input.keys.any((k) => !const {
            'classId',
            'pathId',
            'secondaryPathId',
            'picks'
          }.contains(k)) ||
      !classNames.containsKey(cls) ||
      !pathNames.containsKey(primary) ||
      (secondary != null && !pathNames.containsKey(secondary))) {
    throw const FormatException('Use listed class and path IDs');
  }
  final signature = 'PRK-SIG-$cls-$primary';
  final ids = [signature, ...perkPools[cls]!, ...perkPools[primary]!];
  final picks = input['picks'] ?? [];
  if (picks is! List ||
      (input.containsKey('picks') &&
          (input['picks'] == null ||
              picks.toSet().length != 2 ||
              picks.length != 2 ||
              !picks.every(ids.contains)))) {
    throw const FormatException('Select two different perks from this preview');
  }
  return {
    'preview': true,
    'class': classNames[cls],
    'primary': pathNames[primary],
    if (secondary != null) 'secondary': pathNames[secondary],
    'perks': [
      for (final id in ids)
        {
          'id': id,
          'name': perkNames[id],
          'signature': signature == id,
          'selected': picks.contains(id)
        }
    ],
    'custom': true,
  };
}
