import 'core/release.dart';
import 'core/contact_book.dart';
import 'core/relay.dart';
import 'contacts.dart';
import 'core/campaign_folder.dart';
import 'core/campaign_play.dart';
import 'dart:io';
import 'package:path/path.dart' as path;
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'narrator.dart';
import 'core/routes.dart';
import 'core/generation.dart';
import 'core/civic.dart';
import 'store.dart';
import 'creator.dart';
import 'character_profile.dart';

class Play extends StatefulWidget {
  final Store store;
  final Narrator narrator;
  const Play({super.key, required this.store, required this.narrator});
  @override
  State<Play> createState() => _PlayState();
}

class _PlayState extends State<Play> {
  bool busy = false;
  bool loading = true;
  FolderCampaign? folder;
  JsonMap? snapshot, layout;
  static const requestedDirectory = String.fromEnvironment('SGR_CAMPAIGN_DIR');
  FolderCampaign? resolveFolder() {
    final dir = Directory(requestedDirectory.isNotEmpty
        ? requestedDirectory
        : path.join(path.dirname(widget.store.db.path), 'gamesave'));
    if (requestedDirectory.isEmpty && !dir.existsSync()) return null;
    return FolderCampaign(dir);
  }

  String? error, menuText;
  Map<String, dynamic>? scene;
  String? active;
  Map<String, dynamic>? runtime;
  List<Map<String, dynamic>> gates = [];
  int displayedTurn = -1;
  String domain = 'social';
  String difficulty = 'challenging';
  final input = TextEditingController();
  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void dispose() {
    input.dispose();
    super.dispose();
  }

  Future<void> load() async {
    try {
      if (loading) folder = resolveFolder();
      if (folder != null) {
        final data = folder!.load(), ui = folder!.ui();
        if (mounted)
          setState(() {
            snapshot = data;
            layout = ui?['layout'];
            active = data['records']['character']['id'];
            displayedTurn = data['records']['clock_state']['turn'];
            scene = savedScene(data);
            loading = false;
          });
        return;
      }
      final u = await widget.store.read();
      final s = await widget.store.latestScene();
      final views = await widget.store.gateViews(s?['locationId']);
      final p = u.activeCharacter == null
          ? null
          : await widget.store.profile(u.activeCharacter!);
      if (mounted)
        setState(() {
          loading = false;
          active = u.activeCharacter;
          scene = s;
          gates = views;
          displayedTurn = u.turn;
          runtime = p?['runtime'] as Map<String, dynamic>?;
        });
    } catch (e) {
      if (mounted) setState(() => error = '$e');
    }
  }

  Future<void> openContacts() async {
    if (busy || folder == null) return;
    FocusManager.instance.primaryFocus?.unfocus();
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final book = contactBook(folder!.load(),
          save: folder, layout: folder!.ui()?['layout']);
      final req = await Navigator.of(context).push<JsonMap>(
          MaterialPageRoute(builder: (_) => ContactScreen(book: book)));
      if (req != null && mounted) {
        attemptRelay(folder!, req, commit: true);
        setState(() => menuText = null);
        await load();
      }
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> run(String? action) async {
    if (folder != null && action?.trim().toLowerCase() == '/contacts') {
      input.clear();
      return openContacts();
    }
    if (isMenu(action)) {
      try {
        final info = folder == null
            ? 'Folder menus are available in a linked campaign.'
            : campaignMenu(folder!, action!);
        setState(() {
          menuText = info;
          error = null;
        });
        input.clear();
      } catch (e) {
        if (mounted) setState(() => error = '$e');
      }
      return;
    }
    if (isUiEdit(action)) {
      setState(() => error = editHelp);
      return;
    }
    if (isGameUpdate(action)) {
      setState(() => error = updateHelp);
      return;
    }
    if (busy) return;
    setState(() {
      busy = true;
      menuText = null;
      error = null;
    });
    try {
      if (folder != null) {
        await continueCampaign(folder!, widget.narrator, snapshot!, action!);
        input.clear();
        await load();
        return;
      }
      final u = await widget.store.read();
      final seed = jsonDecode(await rootBundle.loadString('assets/seed.json'))
          as Map<String, dynamic>;
      final locations = <String, String>{
        for (final x in seed['locations']) x['location_id']: x['name']
      };
      Map<String, dynamic>? profile;
      if (u.activeCharacter == null) {
        if (!mounted) return;
        final draft = await Navigator.push<CharacterProfile>(
            context, MaterialPageRoute(builder: (_) => const Creator()));
        if (draft == null) return;
        profile =
            completePlayer(draft.toJson(), '${u.day}:${u.turn}:${draft.name}');
      } else {
        profile = await widget.store.profile(u.activeCharacter!);
        if (scene == null)
          throw StateError(
              'Existing sandbox character has no playable scene. Use a fresh database.');
      }
      final hour = (9 + u.turn ~/ 6) % 24;
      final route = Timeline();
      final directory = <Map<String, dynamic>>[];
      for (final row in seed['npcs']) {
        final routine = route.brief(row, u.day, hour);
        if (routine['alive'] == false) continue;
        final entry = <String, dynamic>{...row, 'routine': routine};
        if (routine.containsKey('where')) entry.remove('loc_id');
        directory.add(entry);
      }
      final ports = {
        for (final e in civic.entries)
          'LOC${e.key.toString().padLeft(3, '0')}': {
            'authority': e.value.authority(u.day),
            'market': e.value.market,
            'council': e.value.chamber,
            'school': e.value.college,
            'outpost': e.value.post,
            'issue': e.value.issue
          }
      };
      final saved = await widget.store.residents();
      final (next, batch) = await generateScene(
          widget.narrator,
          {
            'day': u.day,
            'turn': u.turn,
            'profile': profile,
            'locations': seed['locations'],
            'npcDirectory': directory,
            'localNpcs': [
              for (final n in saved)
                if (scene == null || n['locationId'] == scene!['locationId'])
                  residentView(n, locations[n["locationId"]] ?? "Unknown")
            ],
            'localGates': await widget.store.gateViews(scene?['locationId']),
            'approximateShiftHour': hour,
            'publicInstitutions': ports,
            'previousScene': scene,
            'committedHistory':
                await widget.store.narrativeHistory(u.activeCharacter),
            'playerAction': action
          },
          locations,
          [
            for (final n in [...seed['npcs'], ...saved])
              if (n['name'] is String) n['name'] as String
          ],
          residents: saved);
      await widget.store.commitScene(
          expected: u,
          profile: profile,
          scene: next.toJson(),
          action: action,
          batch: batch);
      input.clear();
      await load();
    } catch (e) {
      if (mounted) setState(() => error = '$e');
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> gateCommand(String id, String action) async {
    if (busy) return;
    setState(() {
      busy = true;
      menuText = null;
      error = null;
    });
    try {
      final u = await widget.store.read();
      if (displayedTurn != u.turn) throw StateError('Reload before acting');
      await widget.store.gateAction(u, id, action);
      await load();
    } catch (e) {
      if (mounted) setState(() => error = '$e');
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Widget gatePanel(Map<String, dynamic> g) => ExpansionTile(
          initiallyExpanded: g['status'] == 'inside',
          title: Text(
              "${g['rank']} · ${g['classification']} Gate · ${g['status']}"),
          subtitle: Text(g['lastResult'] ?? g['theme']),
          children: [
            if (g['status'] == 'open')
              FilledButton(
                  onPressed: busy ? null : () => gateCommand(g['id'], 'enter'),
                  child: const Text('Enter Gate')),
            if (g['status'] == 'inside') ...[
              Text("${g['room']} · ${g['tell']}"),
              for (final n in g['visible'])
                ListTile(
                    title: Text("${n['role']} · ${n['family']}"),
                    subtitle: Text("${n['name']} · ${n['tell']}")),
              Wrap(spacing: 6, children: [
                for (final action in ['duel', 'engineering', 'force'])
                  OutlinedButton(
                      onPressed:
                          busy ? null : () => gateCommand(g['id'], action),
                      child: Text(action == 'force' ? 'Force · 10 FP' : action))
              ])
            ]
          ]);
  Future<void> check() async {
    if (busy) return;
    setState(() {
      busy = true;
      menuText = null;
      error = null;
    });
    try {
      final u = await widget.store.read();
      await widget.store
          .commitCheck(expected: u, domain: domain, difficulty: difficulty);
      await load();
    } catch (e) {
      if (mounted) setState(() => error = '$e');
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  String folderHeading() {
    final r = snapshot!['records'],
        time = r['clock_state'],
        pc = r['character'];
    final fields = <String, String>{
      'day': 'Day ${time['day']}',
      'turn': 'Turn ${time['turn']}',
      if (time['local_time'] != null)
        'local_time': time['local_time'].toString(),
      'location': r['context_pack']['loc'],
      if (time['o66'] != null) 'countdown': 'O66 · ${time['o66']}',
      'vitality': 'HP ${pc['vitality']}/${pc['max_vitality']}',
      'force': 'Force ${pc['force']}/${pc['max_force']}',
      'credits': "${pc['credits']} cr",
      if (pc['detection'] != null) 'detection': 'Detection ${pc['detection']}'
    };
    String line(List<dynamic> keys) =>
        keys.where(fields.containsKey).map((k) => fields[k]!).join(' · ');
    return [
      line(layout?['header']?['fields'] ??
          ['day', 'turn', 'local_time', 'location']),
      line(layout?['status']?['fields'] ?? ['vitality', 'force', 'credits'])
    ].where((line) => line.isNotEmpty).join('\n');
  }

  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('A New Life'), actions: [
        if (snapshot != null &&
            layout?['menus']?['items']?.contains('Contacts') != false)
          IconButton(
              tooltip: 'Contacts',
              onPressed: busy ? null : openContacts,
              icon: const Icon(Icons.contacts_outlined))
      ]),
      body: Center(
          child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760),
              child: ListView(padding: const EdgeInsets.all(20), children: [
                if (error != null) Text(error!),
                if (menuText != null) Text(menuText!),
                if (busy) const LinearProgressIndicator(),
                if (loading)
                  if (error == null)
                    const LinearProgressIndicator()
                  else
                    OutlinedButton(
                        onPressed: () {
                          setState(() => error = null);
                          load();
                        },
                        child: const Text('Retry save load'))
                else if (active == null)
                  FilledButton(
                      onPressed: busy ? null : () => run(null),
                      child: const Text('Create character and opening'))
                else if (scene != null) ...[
                  if (snapshot != null)
                    Text(folderHeading(),
                        style: Theme.of(context).textTheme.labelLarge),
                  Text(scene!['prose'] as String,
                      style: const TextStyle(fontSize: 18, height: 1.5)),
                  const SizedBox(height: 16),
                  Text('Objective: ${scene!['objective']}'),
                  if (folder == null) ...[
                    for (final gate in gates) gatePanel(gate),
                    const Text('Mechanical check (manual test mode)'),
                    DropdownButton<String>(
                        value: domain,
                        items: ['social', 'duel', 'engineering', 'force']
                            .map((v) =>
                                DropdownMenuItem(value: v, child: Text(v)))
                            .toList(),
                        onChanged:
                            busy ? null : (v) => setState(() => domain = v!)),
                    DropdownButton<String>(
                        value: difficulty,
                        items: ['routine', 'challenging', 'extreme']
                            .map((v) =>
                                DropdownMenuItem(value: v, child: Text(v)))
                            .toList(),
                        onChanged: busy
                            ? null
                            : (v) => setState(() => difficulty = v!)),
                    FilledButton(
                        onPressed: busy ? null : check,
                        child: const Text('Commit check')),
                    if (runtime != null)
                      Text(
                          'Force: ${runtime!['force']} | Last check: ${runtime!['lastCheck']}'),
                  ],
                  for (final (index, c) in (scene!['choices'] as List).indexed)
                    OutlinedButton(
                        onPressed: busy ? null : () => run(c as String),
                        child: Text(folder != null &&
                                layout?['actions']?['numbered'] != false
                            ? '${index + 1}. $c'
                            : c as String)),
                  if (folder == null ||
                      layout?['actions']?['custom_input'] != false) ...[
                    TextField(
                        minLines: 2,
                        maxLines: 6,
                        controller: input,
                        decoration: const InputDecoration(
                            labelText: '7. Custom action')),
                    FilledButton(
                        onPressed: busy
                            ? null
                            : () {
                                if (input.text.trim().isNotEmpty)
                                  run(input.text);
                              },
                        child: const Text('Submit action'))
                  ]
                ] else
                  const Text('No playable scene for this sandbox character.'),
                if (folder == null)
                  const Text(
                      'Gate actions update the ledger immediately. Your next story action brings the narrator up to date.')
              ]))));
}
