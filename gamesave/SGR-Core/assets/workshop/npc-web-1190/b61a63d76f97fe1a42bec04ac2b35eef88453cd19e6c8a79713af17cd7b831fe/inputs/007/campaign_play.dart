import 'spotlight.dart';
import 'narrative_context.dart' show flagPolicy;
import 'story_focus.dart';
import 'action_director.dart';
import 'dart:convert';
import 'dart:io';
import 'campaign_folder.dart';
import 'release.dart';
import 'scene_brief.dart';
import 'progression.dart';
import 'faction_ledger.dart';
import 'flight.dart';
import 'contact_book.dart';
import '../narrator.dart';

const readCommands = {
  '/menu',
  '/brief',
  '/save',
  '/character',
  '/inventory',
  '/missions',
  '/contacts',
  '/intel',
  '/galaxy',
  '/factions',
  '/ship',
  '/crew',
  '/history'
};
bool isMenu(String? s) => readCommands.contains(s?.trim().toLowerCase());

String campaignMenu(FolderCampaign folder, String action) {
  return snapshotMenu(folder.load(), folder.ui()?['layout'], action);
}

String snapshotMenu(JsonMap s, Map? layout, String action) {
  final r = s['records'], pc = r['character'], clock = r['clock_state'];
  final cmd = action.trim().toLowerCase();
  final names = layout?['menus']?['items'] ??
      [
        'Character',
        'Inventory',
        'Missions',
        'Contacts',
        'Intel',
        'Galaxy',
        'History',
        'Save'
      ];
  String lines(Iterable<dynamic> items) =>
      items.isEmpty ? 'No confirmed entries.' : items.join('\n');
  switch (cmd) {
    case '/brief':
      return briefText(presentedBrief(s));
    case '/menu':
      return lines({
        for (final name in names) '/${name.toString().toLowerCase()}',
        ...readCommands.where((c) => c != '/menu')
      });
    case '/save':
      return "Revision ${s['revision']} · Day ${clock['day']} · Turn ${clock['turn']}\n${r['context_pack']['loc']}\n${savedScene(s)['objective']}";
    case '/character':
      return "${pc['name']} · ${pc['character_class'] ?? 'Runner'}\nHP ${pc['vitality']}/${pc['max_vitality']} · Force ${pc['force']}/${pc['max_force']} · ${pc['credits']} cr${progressionLines(r)}";
    case '/inventory':
      return lines([
        ...equippedLines(r),
        ..._strings(r['inventory']['items']),
        ..._strings(r['inventory']['assets'])
      ]);
    case '/intel':
      return lines([
        ..._strings(r['intelligence']['observed']),
        ...worldReports(r),
        if (r['intelligence']['evidence_custody'] is String)
          r['intelligence']['evidence_custody'],
        ...caseLines(r['intelligence'])
      ]);
    case '/missions':
      return lines([
        for (final m in r['missions']['records'] ?? [])
          if (m is Map && sceneVisible(m)) _missionLine(m)
      ]);
    case '/contacts':
      return contactLines(contactBook(s, layout: layout, withArt: false));
    case '/ship':
    case '/crew':
      return flightLines(r);
    case '/factions':
      final view = factionLines(r).trim();
      return view.isEmpty ? 'No confirmed faction standing.' : view;
    case '/galaxy':
      return lines([
        "${r['context_pack']['loc']} · Day ${clock['day']} · ${clock['local_time'] ?? ''}${factionLines(r)}",
        ...worldReports(r)
      ]);
    case '/history':
      return lines((r['history']['events'] as List)
          .reversed
          .whereType<Map>()
          .where(visibleEvent)
          .where((e) => e['event'] is String)
          .take(10)
          .map((e) => [
                if (e['day'] is int) "Day ${e['day']}",
                if (e['turn'] is int) "Turn ${e['turn']}",
                e['event']
              ].join(' · ')));
    default:
      throw const FormatException('Unknown menu');
  }
}

// Older missions are sparse records without public titles. Never display a
// private ID as a fallback, or convert an old observation into a live timer.
String _missionLine(Map m) {
  final findings = _strings(m['findings']);
  final estimate = m['departure_window_seconds_estimate'];
  final heading = [
    m['title'],
    m['objective'],
    m['location'],
    if (m['recording_secured'] == true) 'Recording secured',
    if (findings.isNotEmpty) 'Reported findings',
    'Mission'
  ].whereType<String>().firstWhere((s) => s.trim().isNotEmpty);
  final summary = <String>{
    heading,
    if (m['status'] is String) m['status'] else 'unconfirmed',
    for (final key in ['objective', 'stage', 'location', 'meeting', 'deadline'])
      if (m[key] is String && (m[key] as String).trim().isNotEmpty) m[key],
    if (m['recording_secured'] == true) 'Recording secured',
    if (m['briefcase_secured'] is bool)
      m['briefcase_secured'] ? 'Briefcase secured' : 'Briefcase outstanding',
    if (estimate is int && estimate > 0 && m['briefcase_secured'] != true)
      'Departure estimate when observed · $estimate seconds',
    if (m['outstanding_payment'] is int)
      "Outstanding · ${m['outstanding_payment']} cr",
  };
  return [summary.join(' · '), for (final item in findings) '  • $item']
      .join('\n');
}

bool isUiEdit(String? text) => RegExp(r'^/editui(?:\s|$)', caseSensitive: false)
    .hasMatch(text?.trim() ?? '');
const editHelp =
    'Gameplay paused. Use the file-enabled campaign host for /editui. No turn spent.';

JsonMap _pick(Map m, List<String> keys) => {
      for (final k in keys)
        if (m.containsKey(k)) k: m[k]
    };
List<String> _strings(dynamic value) =>
    value is List ? value.whereType<String>().toList() : [];

List<String> worldReports(Map r) {
  final list = r['world_sim']?['reports'] as List? ?? [];
  String pad(int n) => n.toString().padLeft(2, '0');
  return [
    for (final report in list
        .whereType<Map>()
        .where(sceneVisible)
        .toList()
        .reversed
        .take(12)
        .toList()
        .reversed)
      if (report['message'] is String && report['minute'] is int)
        "Day ${report['minute'] ~/ 1440} · ${pad(report['minute'] % 1440 ~/ 60)}:${pad(report['minute'] % 60)} · ${report['message']}"
  ];
}

/// Render from committed records only. Never submit a whole save to a provider.
JsonMap savedScene(JsonMap snapshot) {
  final r = snapshot['records'],
      scene = r['context_pack'],
      history = r['history']['events'] as List;
  final prose = [
    if (scene['prose_turn'] == null || scene['prose_turn'] == scene['turn'])
      scene['prose'],
    for (final entry in history.reversed)
      if (entry is Map && visibleEvent(entry)) entry['event'],
    scene['loc']
  ].whereType<String>().firstWhere((t) => t.trim().isNotEmpty);
  return {
    'prose': prose,
    'objective': scene['objective'] ?? scene['chapter'] ?? scene['loc'],
    'locationId': scene['loc'],
    'choices': actionPlan(snapshot)['choices']
  };
}

JsonMap narratorContext(JsonMap snapshot, String action) {
  final r = snapshot['records'],
      intel = r['intelligence'],
      history = r['history']['events'] as List;
  final events = history.whereType<Map>().where(visibleEvent).toList();
  final memories = storyMemories(action, events);
  return {
    if (memories.isNotEmpty) 'optionalMemories': memories,
    'scene': savedScene(snapshot),
    'decisionBrief': presentedBrief(snapshot),
    if ((r['factions']?['local_supply'] as List? ?? const []).isNotEmpty)
      'localSupply': r['factions']['local_supply'],
    'priorities': actionPlan(snapshot)['priorities'],
    'clock': _pick(r['clock_state'], ['day', 'turn', 'local_time', 'o66']),
    'character': _pick(r['character'], [
      'name',
      'age',
      'character_class',
      'vitality',
      'max_vitality',
      'force',
      'max_force',
      'credits'
    ]),
    if (r['progression'] != null) 'progression': publicProgression(r),
    if (r['flight']?['ship'] != null) 'ship': publicShip(r),
    if (r['factions'] != null) 'factions': publicFactions(r),
    'items': _strings(r['inventory']['items']),
    'observations': _strings(intel['observed']),
    'lastHeardReports': worldReports(r),
    if (intel['evidence_custody'] is String)
      'custody': intel['evidence_custody'],
    'contacts': spotlight(snapshot, action, savedScene(snapshot)['prose']),
    'recent': [
      for (final e in events.reversed.take(3).toList().reversed)
        {
          for (final k in ['time', 'action', 'event'])
            if (e[k] is String) k: e[k]
        }
    ],
    'playerAction': action
  };
}

const folderPolicy = '''$storyDirection
Contact cards are context only. Only present characters can act here. Never infer presence from a reference, treat a shared acquaintance as common knowledge, or reveal an undisclosed link. You narrate Star Gate Runner from an authoritative campaign checkpoint. Return only a JSON object with prose, objective, locationId and choices, plus optional flags. $flagPolicy Copy scene.locationId exactly. Supply six distinct, concrete suggestions for the next consequential decision. A separate write-in is always available. Consult decisionBrief before narration. An estimated window refers to the original observation. A scheduled meeting is not proof that it happened. Do not assume unconfirmed equipment exists. Treat open questions as unresolved. Never infer a spent turn or create an automatic outcome from this brief.
Keep the player's chosen words and actions intact. Never supply their thoughts, speech or next decision. Treat campaign entries as history. Only equipped gear confers effects. Return requiresResolution for any check, advancement, fight, gear change, mission award or AP spend. Never disclose private power ratings. Treat lastHeardReports as dated accounts. Unverified claims may be false. Respect who saw what and who holds each item. Shared evidence belongs only to its named parties. A queued message or ringing channel establishes no receipt. A delivered report is a claim. Never copy the player's private observations into another person's knowledge. If relevant, let one known obligation or witnessed incident change a line or a concrete option. A broken commitment can motivate a request for proof. Never disclose a private motive. Refer any new promise, independent goal change, receipt, witnessed revelation or resolution to the host. Protect unknown identities. Give NPCs plausible reactions based on what they could observe. Stay in this location and instant. Do not resolve mechanics, complete missions, move items, assign rewards, introduce a new character, change the clock, or change relationships. Stop before any such resolution.
If the action requires mechanical adjudication, a generator or a location change before any story response, return only {"requiresResolution":true}.''';

Future<JsonMap> continueCampaign(FolderCampaign folder, Narrator narrator,
    JsonMap displayed, String action) async {
  if (action.trim().isEmpty ||
      isGameUpdate(action) ||
      isUiEdit(action) ||
      isMenu(action))
    throw const FormatException('A gameplay action is required');
  if (FileSystemEntity.typeSync(folder.file('.campaign-write.lock').path) !=
      FileSystemEntityType.notFound) throw StateError('Campaign is locked');
  final current = folder.load(), r = current['records'];
  if (current['sha256'] != displayed['sha256'])
    throw StateError('Campaign changed. Reopen Play before acting.');
  if (folder.ui()?['pending'] != null) throw StateError(editHelp);
  if (r['character']['alive'] != true ||
      r['context_pack']['pending_action'] != null ||
      r['progression']?['combat'] != null ||
      r['gate_run']['active'] == true) {
    throw StateError(
        'Resolve the outstanding state in the campaign host. No turn spent.');
  }
  final selected = actionPlan(current, writeIn: action)['writeIn'];
  if (selected == null ||
      selected['resolver'] != 'story' ||
      selected['credits'] != 0 ||
      selected['minutes'] != 0) {
    throw StateError(
        'Review this action with the campaign host. No turn spent.');
  }
  final raw =
      await narrator.generate(folderPolicy, narratorContext(current, action));
  final value = jsonDecode(raw);
  if (value is Map && value['requiresResolution'] == true) {
    throw StateError(
        'This move needs the campaign host to resolve it. The current turn is unchanged.');
  }
  final flags = value is Map ? value.remove('flags') : null;
  const keys = {'prose', 'objective', 'choices', 'locationId'};
  if (value is! Map || value.keys.any((k) => !keys.contains(k)))
    throw const FormatException('Unexpected fields in scene response');
  final result =
      Opening.parse(jsonEncode(value), {r['context_pack']['loc'] as String});
  return folder.commitScene(
      expected: current,
      action: action,
      prose: result.prose,
      objective: result.objective,
      choices: result.choices,
      flags: flags);
}
