// SGR device-exchange-1240 • same codec and comparison policy on every host.
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';
import 'package:crypto/crypto.dart';
import 'package:path/path.dart' as path;
import 'campaign_folder.dart';
import 'campaign_shelf.dart';
import 'contact_book.dart' show verifiedPortrait;

const exchangeLimit = 96 * 1024 * 1024;
const _state = 'campaign_state.json',
    _previous = 'campaign_previous.json',
    _origin = 'exchange_origin.json',
    _layout = 'ui/ui_state.json';
final _art = RegExp(r'^appearance/assets/([0-9a-f]{64})\.(png|json)$');
final _hex = RegExp(r'^[0-9a-f]{64}$');

void _require(bool test, String message) {
  if (!test) throw FormatException(message);
}

bool _allowed(String name) =>
    const {_state, _previous, _origin, _layout}.contains(name) ||
    _art.hasMatch(name);
String _digest(List<int> data) => sha256.convert(data).toString();

/// Uncompressed, bounded frames. Names are restricted before writing anything.
/// The trailer detects truncation and accidental changes. Only open trusted files.
Uint8List encodeFrames(Map<String, Uint8List> frames) {
  final out = BytesBuilder(copy: false)..add(ascii.encode('SGR-SAVE/1\n'));
  for (final name in frames.keys.toList()..sort()) {
    final bytes = frames[name]!;
    _require(_allowed(name) && frames.length <= 512 && bytes.isNotEmpty,
        'Unsupported exchange member.');
    out
      ..add(ascii.encode('$name ${bytes.length}\n'))
      ..add(bytes);
    _require(
        out.length + 32 <= exchangeLimit, 'Campaign exceeds the device limit.');
  }
  final data = out.takeBytes();
  return (BytesBuilder(copy: false)
        ..add(data)
        ..add(sha256.convert(data).bytes))
      .takeBytes();
}

Map<String, Uint8List> decodeFrames(Uint8List input) {
  _require(input.length >= 44 && input.length <= exchangeLimit,
      'Incomplete or oversized transfer.');
  final data = Uint8List.sublistView(input, 0, input.length - 32);
  _require(
      sha256.convert(data).toString() ==
          Digest(input.sublist(data.length)).toString(),
      'Transfer interrupted or changed. Export again.');
  var offset = 0;
  String line() {
    final end = data.indexOf(10, offset);
    _require(end > offset && end - offset <= 120, 'Invalid transfer header.');
    final text = ascii.decode(data.sublist(offset, end));
    offset = end + 1;
    return text;
  }

  _require(line() == 'SGR-SAVE/1', 'Unsupported device format.');
  final result = <String, Uint8List>{};
  while (offset < data.length) {
    final parts = line().split(' ');
    final n = int.tryParse(parts.last);
    if (parts.length != 2 ||
        n == null ||
        n < 1 ||
        '$n' != parts.last ||
        n > data.length - offset ||
        !_allowed(parts.first) ||
        result.containsKey(parts.first) ||
        result.length >= 512) {
      throw const FormatException('Invalid transfer member or length.');
    }
    result[parts.first] = Uint8List.sublistView(data, offset, offset + n);
    offset += n;
  }
  _require(result.containsKey(_state) && result.containsKey(_origin),
      'Missing campaign or transfer receipt.');
  return result;
}

bool _extends(JsonMap newer, JsonMap older) =>
    newer['revision'] > older['revision'] &&
    newer['records']['character']['id'] ==
        older['records']['character']['id'] &&
    (older['actions'] as Map)
        .entries
        .every((e) => newer['actions'][e.key] == e.value);

JsonMap _point(JsonMap s) => {
      'revision': s['revision'],
      'checkpoint': s['sha256'],
      'ledger': campaignDigest(s['actions'])
    };

class DeviceState {
  final JsonMap snap;
  final String? layout;
  final List<JsonMap> points;
  final String artwork;
  DeviceState._(this.snap, this.layout, this.points, this.artwork);
  String get id => snap['records']['character']['id'];
  String get hash => snap['sha256'];
  int get revision => snap['revision'];
  JsonMap get summary {
    final r = snap['records'], clock = r['clock_state'];
    return {
      'name': r['character']['name'],
      'day': clock['day'],
      'turn': clock['turn'],
      'time': clock['local_time'],
      'location': r['context_pack']['loc'],
      'revision': revision,
      'checkpoint': hash,
      'layout': layout,
      'artwork': artwork
    };
  }

  static DeviceState read(Directory root,
      {bool installed = false, bool arriving = false}) {
    final (snap, ui) = CampaignCard.inspect(root, installed: installed);
    final save = FolderCampaign(root);
    final rev = snap['revision'] as int;
    final actions = snap['actions'] as Map;
    _require(
        rev == actions.length &&
            actions.values.every((a) => a is String && a.isNotEmpty) &&
            snap['records']['character']['name'] is String &&
            (ui == null || ui['layout'] is Map),
        'Review campaign identity, UI or transaction history.');
    final prior = save.file(_previous);
    JsonMap? parent;
    if (prior.existsSync()) {
      parent = jsonDecode(prior.readAsStringSync()) as JsonMap;
      final body = {...parent}..remove('sha256');
      validateCampaign(parent);
      _require(
          parent['schema'] == 1 &&
              parent['revision'] == rev - 1 &&
              parent['sha256'] == campaignDigest(body) &&
              _extends(snap, parent),
          'Previous checkpoint does not match this campaign.');
    }
    final images = <String, String>{};
    final artDir = Directory(save.file('appearance/assets').path);
    if (artDir.existsSync()) {
      for (final entry in artDir.listSync(followLinks: false)) {
        final name = path.basename(entry.path);
        final m = _art.firstMatch('appearance/assets/$name');
        _require(entry is File && m != null, 'Unexpected portrait file.');
        final fp = m!.group(1)!;
        if (name.endsWith('.png')) {
          _require(verifiedPortrait(save, fp) != null,
              'Missing or changed portrait.');
        } else {
          _require(save.file('appearance/assets/$fp.png').existsSync(),
              'Unpaired portrait receipt.');
        }
        images[name] = _digest(File(entry.path).readAsBytesSync());
      }
    }
    final art = campaignDigest(images);
    final lineage = save.file(_origin);
    final points = <JsonMap>[];
    if (lineage.existsSync()) {
      final receipt = jsonDecode(lineage.readAsStringSync()) as JsonMap;
      final body = {...receipt}..remove('sha256');
      _require(
          receipt['sha256'] == campaignDigest(body) &&
              receipt['schema'] == 1 &&
              receipt['character'] == snap['records']['character']['id'] &&
              receipt['layout'] == ui?['sha256'] &&
              receipt['artwork'] == art &&
              body.length == 5,
          'Transfer receipt does not match this character, layout or portrait set.');
      final anchors = receipt['points'] as List;
      _require(anchors.isNotEmpty && anchors.length <= 32,
          'Invalid checkpoint list.');
      for (final row in anchors.cast<JsonMap>()) {
        final r = row['revision'];
        _require(
            row.length == 3 &&
                r is int &&
                r >= 0 &&
                r <= rev &&
                (points.isEmpty || r > points.last['revision']) &&
                _hex.hasMatch(row['checkpoint']) &&
                _hex.hasMatch(row['ledger']),
            'Invalid transfer ancestry.');
        if (r == rev)
          _require(campaignDigest(row) == campaignDigest(_point(snap)),
              'Checkpoint receipt changed.');
        if (r == rev - 1 && parent != null)
          _require(campaignDigest(row) == campaignDigest(_point(parent)),
              'Parent checkpoint changed.');
        points.add(row);
      }
      if (arriving)
        _require(points.last['revision'] == rev, 'Transfer receipt is stale.');
    } else {
      _require(!arriving, 'Missing transfer receipt.');
    }
    if (parent != null && (points.isEmpty || points.last['revision'] < rev - 1))
      points.add(_point(parent));
    if (points.isEmpty || points.last['revision'] < rev)
      points.add(_point(snap));
    while (points.length > 32) {
      points.removeAt(1);
    }
    return DeviceState._(snap, ui?['sha256'], points, art);
  }

  JsonMap get receipt {
    final body = {
      'schema': 1,
      'character': id,
      'layout': layout,
      'artwork': artwork,
      'points': points
    };
    return {...body, 'sha256': campaignDigest(body)};
  }

  String compare(DeviceState? local) {
    if (local == null) return 'accept';
    if (id != local.id || layout != local.layout || artwork != local.artwork)
      return 'hold';
    if (hash == local.hash) return 'unchanged';
    if (!_extends(snap, local.snap)) return 'hold';
    final key = campaignDigest(_point(local.snap));
    return points.any((p) => campaignDigest(p) == key) ? 'accept' : 'hold';
  }
}

Uint8List exportDevice(Directory dir,
    {bool installed = false, String? expected, String? layout}) {
  final info = DeviceState.read(dir, installed: installed);
  _require(expected == null || info.hash == expected && info.layout == layout,
      'Save changed. Refresh before exporting.');
  final save = FolderCampaign(dir);
  final frames = <String, Uint8List>{
    _origin: Uint8List.fromList(utf8.encode(campaignJson(info.receipt)))
  };
  var size = frames[_origin]!.length;
  void take(String name) {
    final f = save.file(name);
    if (!f.existsSync()) return;
    size += f.lengthSync();
    _require(
        _allowed(name) &&
            !FileSystemEntity.isLinkSync(f.path) &&
            size < exchangeLimit &&
            frames.length < 512,
        'Use smaller, local campaign data.');
    frames[name] = f.readAsBytesSync();
  }

  for (final name in [_state, _previous, _layout]) {
    take(name);
  }
  final images = Directory(save.file('appearance/assets').path);
  if (images.existsSync()) {
    for (final f in images.listSync(followLinks: false)) {
      take('appearance/assets/${path.basename(f.path)}');
    }
  }
  final bytes = encodeFrames(frames);
  final now = DeviceState.read(dir, installed: installed);
  _require(campaignDigest(now.receipt) == campaignDigest(info.receipt),
      'Campaign changed during export. Retry.');
  return bytes;
}

/// Caller supplies an empty private staging directory. No existing save is a target.
DeviceState unpackDevice(Uint8List input, Directory stage) {
  final frames = decodeFrames(input);
  _require(stage.listSync().isEmpty && !FileSystemEntity.isLinkSync(stage.path),
      'Use an empty staging folder.');
  for (final entry in frames.entries) {
    final file = File(path.join(stage.path, entry.key));
    file.parent.createSync(recursive: true);
    file.createSync(exclusive: true);
    file.writeAsBytesSync(entry.value, flush: true);
  }
  FolderCampaign(stage).projectExchange();
  return DeviceState.read(stage, arriving: true);
}

/// The entire staged folder is published by one same-volume rename. An
/// interrupted copy stays hidden. Review binds both bytes and local heads.
JsonMap reviewTransfer(({String root, String file, String? approval}) request) {
  final root = Directory(request.root);
  final file = File(request.file);
  _require(
      file.lengthSync() <= exchangeLimit, 'Transfer exceeds the device limit.');
  if (!root.existsSync()) root.createSync(recursive: true);
  _require(
      FileSystemEntity.typeSync(root.path, followLinks: false) ==
          FileSystemEntityType.directory,
      'Use a local library folder.');
  final tmp = root.createTempSync('.sgr-import-');
  try {
    final data = file.readAsBytesSync();
    final arriving = unpackDevice(data, tmp);
    final matches = <JsonMap>[];
    final statuses = <String>[];
    final entries = root.listSync(followLinks: false)
      ..sort((a, b) => a.path.compareTo(b.path));
    for (final item in entries) {
      final label = path.basename(item.path);
      if (label.startsWith('.') || item is File) continue;
      _require(item is Directory, 'Remove linked folders before comparing.');
      final current = DeviceState.read(Directory(item.path));
      if (current.id != arriving.id) continue;
      final verdict = arriving.compare(current);
      statuses.add(verdict);
      matches.add({...current.summary, 'folder': label, 'result': verdict});
    }
    final status = statuses.contains('unchanged')
        ? 'unchanged'
        : statuses.contains('hold')
            ? 'hold'
            : 'accept';
    final review = {
      'status': status,
      'incoming': arriving.summary,
      'local': matches,
      'fileHash': _digest(data)
    };
    final approval = campaignDigest(review);
    if (request.approval == null) return {...review, 'approval': approval};
    _require(request.approval == approval && status == 'accept',
        'Save or selection changed. Compare again.');
    final label =
        'Turn-${arriving.summary['turn']}-${arriving.hash.substring(0, 12)}';
    final dest = path.join(root.path, label);
    _require(
        FileSystemEntity.typeSync(dest, followLinks: false) ==
            FileSystemEntityType.notFound,
        'Use the existing checkpoint.');
    tmp.renameSync(dest);
    return {...review, 'folder': label};
  } finally {
    if (tmp.existsSync()) tmp.deleteSync(recursive: true);
  }
}

void prepareTransfer(({CampaignCard card, String file}) request) {
  final card = request.card;
  final bytes =
      exportDevice(card.folder, expected: card.checkpoint, layout: card.layout);
  final file = File(request.file)..createSync(exclusive: true);
  file.writeAsBytesSync(bytes, flush: true);
  _require(_digest(file.readAsBytesSync()) == _digest(bytes),
      'Export did not finish. Retry.');
}
