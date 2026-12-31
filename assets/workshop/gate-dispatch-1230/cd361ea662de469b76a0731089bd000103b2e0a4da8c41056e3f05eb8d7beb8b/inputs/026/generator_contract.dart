// SGR • generator-compat-1230. Schema versions are independent of releases.
// Keep draw keys, IDs and ordering stable for all unversioned callers.
import 'class_options.dart';

const generatorVersion = 1;
const labelLocks = {
  'className': 'classId',
  'pathName': 'pathId',
  'secondaryPathName': 'secondaryPathId',
  'perkName': 'perkId',
  'secondPerkName': 'secondPerkId'
};

void checkGeneratorVersion(Map request, {String field = 'generatorVersion'}) {
  if (request.containsKey(field) &&
      (request[field] is! int || request[field] != generatorVersion)) {
    throw const FormatException(
        'Unsupported generator version. Keep the original request for review.');
  }
}

String exactId(Map<String, String> table, Object? label) {
  final matches = table.keys.where((key) => table[key] == label);
  if (label is! String || matches.length != 1)
    throw const FormatException(
        'Unknown or ambiguous build label. Supply the exact ID.');
  return matches.single;
}

Map<String, dynamic> resolveLabels(Map input) {
  final out = Map<String, dynamic>.from(input);
  for (final alias in labelLocks.entries) {
    if (!out.containsKey(alias.key)) continue;
    final id = alias.value;
    final names = id == 'classId'
        ? classNames
        : (id == 'pathId' || id == 'secondaryPathId')
            ? pathNames
            : perkNames;
    final found = exactId(names, out.remove(alias.key));
    if (out.containsKey(id) && out[id] != found)
      throw const FormatException(
          'Build label conflicts with an established ID.');
    out[id] = found;
  }
  return out;
}

// A displayed specialty is an ordered pick. Never promote a free-text player
// trait into an engine perk or treat a faction's paths as character paths.
Map<String, dynamic> recordedBuild(Map section) {
  checkGeneratorVersion(section, field: 'buildVersion');
  final picks = section['specialties'];
  if (picks != null && (picks is! List || picks.length > 2)) {
    throw const FormatException('Review the recorded specialty list.');
  }
  return resolveLabels({
    for (final k in labelLocks.values)
      if (section[k] != null && section[k] != '') k: section[k],
    for (final e in const {
      'archetype': 'className',
      'primaryPath': 'pathName',
      'secondaryPath': 'secondaryPathName'
    }.entries)
      if (section[e.key] != null && section[e.key] != '')
        e.value: section[e.key],
    if (picks is List && picks.isNotEmpty) 'perkName': picks.first,
    if (picks is List && picks.length == 2) 'secondPerkName': picks.last,
  });
}
