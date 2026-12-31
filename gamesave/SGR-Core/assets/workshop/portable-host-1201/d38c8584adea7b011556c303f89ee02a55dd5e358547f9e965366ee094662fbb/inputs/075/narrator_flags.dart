/// Local diagnostics only. No network client or scene serializer may read this file.
import 'dart:convert';
import 'dart:io';
import 'package:crypto/crypto.dart';
import 'release.dart';

typedef Flag = Map<String, dynamic>;
const levels = ['low', 'med', 'high'];
const categories = {
  'formula',
  'lore',
  'state',
  'choice',
  'missing',
  'tone',
  'other'
};
final _id = RegExp(r'^[A-Za-z0-9][A-Za-z0-9:_-]{0,39}$');
String _clean(String s) => s.trim().replaceAll(RegExp(r'\s+'), ' ');
String _key(String s) =>
    _clean(s).toLowerCase().replaceAll(RegExp(r'^[ .]+|[ .]+$'), '');

// Match the Python fixture's UTF-8 JSON separators, including nested lists.
String _wire(Object? v) {
  if (v is List) return '[${v.map(_wire).join(', ')}]';
  if (v is Map)
    return '{${v.entries.map((e) => '${jsonEncode(e.key)}: ${_wire(e.value)}').join(', ')}}';
  return jsonEncode(v);
}

Flag? _parse(dynamic raw) {
  if (raw is! Flag ||
      raw.keys.any((k) => !const {
            'cat',
            'sev',
            'engine',
            'expect',
            'why',
            'refs'
          }.contains(k)) ||
      !categories.contains(raw['cat']) ||
      !levels.contains(raw['sev'])) return null;
  final out = <String, dynamic>{'cat': raw['cat'], 'sev': raw['sev']};
  for (final k in ['engine', 'expect', 'why']) {
    final v = raw[k];
    if (v is! String || v.trim().isEmpty) return null;
    var s = _clean(v);
    if (k == 'why' && s.runes.length > 160) {
      s = '${String.fromCharCodes(s.runes.take(159)).trimRight()}…';
    }
    if (k != 'why' && s.runes.length > 120) return null;
    out[k] = s;
  }
  final refs = <String, dynamic>{};
  if (raw.containsKey('refs')) {
    final r = raw['refs'];
    if (r is! Flag ||
        r.keys.any((k) => !const {'loc', 'npc', 'mission'}.contains(k)))
      return null;
    for (final k in ['loc', 'mission']) {
      final v = r[k];
      if (v == null) continue;
      if (v is! String ||
          !(k == 'loc' ? RegExp(r'^LOC\d{3}$') : _id).hasMatch(v)) return null;
      refs[k] = v;
    }
    final a = r['npc'];
    if (a != null) {
      if (a is! List ||
          a.length > 4 ||
          a.any((n) => n is! String || !_id.hasMatch(n))) return null;
      if (a.isNotEmpty) refs['npc'] = a.cast<String>().toSet().toList()..sort();
    }
  }
  if (refs.isNotEmpty) out['refs'] = refs;
  if (_wire(out).runes.length > 512) return null;
  final basis = [
    out['cat'],
    _key(out['engine']),
    _key(out['expect']),
    refs['loc'] ?? '',
    refs['npc'] ?? [],
    refs['mission'] ?? ''
  ];
  final fp =
      sha256.convert(utf8.encode(_wire(basis))).toString().substring(0, 16);
  return {...out, 'fp': fp, 'id': 'FLG-${fp.substring(0, 12)}'};
}

List<Flag> selectFlags(dynamic raw) {
  final byId = <String, Flag>{};
  if (raw is List) {
    for (final item in raw) {
      final row = _parse(item);
      if (row != null) byId.putIfAbsent(row['fp'], () => row);
    }
  }
  return [
    for (final level in levels.reversed)
      for (final row in byId.values)
        if (row['sev'] == level) row
  ].take(2).toList();
}

void recordFlags(File file, dynamic raw,
    {required int turn, required int day, required int revision}) {
  try {
    final rows = selectFlags(raw);
    if (rows.isEmpty || FileSystemEntity.isLinkSync(file.path)) return;
    final delta = rows
        .map((row) => jsonEncode({
              ...row,
              'v': 1,
              'day': day,
              'turn': turn,
              'revision': revision,
              'version': sgrVersion
            }))
        .join('\n');
    file.writeAsStringSync('$delta\n', mode: FileMode.append, flush: true);
    final lines = file.readAsLinesSync();
    if (lines.length <= 500 && file.lengthSync() <= 256 * 1024) return;
    final groups = <String, Flag>{};
    for (final line in lines) {
      try {
        final r = jsonDecode(line);
        if (r is! Flag || r['fp'] is! String || !levels.contains(r['sev']))
          continue;
        final g =
            groups.putIfAbsent(r['fp'], () => {...r, 'agg': true, 'count': 0});
        g['count'] += r['count'] ?? 1;
        if (levels.indexOf(r['sev']) > levels.indexOf(g['sev']))
          g['sev'] = r['sev'];
        g['last_seen'] = r['last_seen'] ??
            {
              for (final k in ['turn', 'day', 'revision', 'version']) k: r[k]
            };
      } on Exception {
        continue;
      }
    }
    final ordered = groups.values.toList()
      ..sort((a, b) {
        final bySeverity = levels.indexOf(b['sev']) - levels.indexOf(a['sev']);
        if (bySeverity != 0) return bySeverity;
        final byCount = (b['count'] as int).compareTo(a['count']);
        if (byCount != 0) return byCount;
        final byTime =
            (b['last_seen']['turn'] as int).compareTo(a['last_seen']['turn']);
        return byTime != 0 ? byTime : (a['fp'] as String).compareTo(b['fp']);
      });
    final temp = File('${file.path}.rotate');
    temp.createSync(exclusive: true);
    final meta = jsonEncode({
      'meta': true,
      'kind': 'narrator_flags_compaction',
      'dropped_aggregates': ordered.length - ordered.take(200).length
    });
    temp.writeAsStringSync(
        '$meta\n${ordered.take(200).map(jsonEncode).join('\n')}\n',
        flush: true);
    temp.renameSync(file.path);
  } catch (_) {
    // Diagnostics must never invalidate an already committed turn.
  }
}
