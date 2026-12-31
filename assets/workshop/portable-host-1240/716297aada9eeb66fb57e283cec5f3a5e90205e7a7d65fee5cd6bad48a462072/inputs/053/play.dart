import 'campaign_deck.dart';
import 'core/release.dart';
import 'core/contact_book.dart';
import 'core/relay.dart';
import 'contacts.dart';
import 'core/campaign_folder.dart';
import 'core/campaign_play.dart';
import 'core/campaign_shelf.dart';
import 'dart:io';
import 'package:path/path.dart' as path;
import 'dart:convert';
import 'core/narrator_flags.dart' show recordFlags;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'narrator.dart';
import 'core/sandbox_context.dart';
import 'core/generation.dart';
import 'store.dart';
import 'creator.dart';
import 'character_profile.dart';

class Play extends StatefulWidget {
  final Store store;
  final Narrator? narrator;
  final Directory? campaignDirectory;
  final CampaignCard? selection;
  const Play(
      {super.key,
      required this.store,
      required this.narrator,
      this.selection,
      this.campaignDirectory});
  @override
  State<Play> createState() => _PlayState();
}

class _PlayState extends State<Play> {
  bool busy = false;
  bool loading = true;
  FolderCampaign? folder;
  JsonMap? snapshot, layout;
  Uint8List? portrait;
  static const requestedDirectory = String.fromEnvironment('SGR_CAMPAIGN_DIR');
  FolderCampaign? resolveFolder() {
    if (widget.selection != null)
      return FolderCampaign(widget.selection!.folder);
    if (widget.campaignDirectory != null)
      return FolderCampaign(widget.campaignDirectory!);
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
        final (data, ui) = loading && widget.selection != null
            ? widget.selection!.open()
            : (folder!.load(), folder!.ui());
        if (mounted)
          setState(() {
            snapshot = data;
            final r = data['records'];
            final fp =
                r['appearance']?['characters']?[r['character']['id']]?['known'];
            final image =
                fp is String && ui?['layout']?['imagery']?['cinematic'] != false
                    ? verifiedPortrait(folder, fp)
                    : null;
            portrait = image == null ? null : base64Decode(image);
            layout = ui?['layout'];
            active = data['records']['character']['id'];
            displayedTurn = data['records']['clock_state']['turn'];
            scene = savedScene(data);
            loading = false;
          });
        return;
      }
      if (widget.narrator == null) {
        if (mounted)
          setState(() {
            loading = false;
            error =
                'No linked campaign here. Open a gamesave folder or link a narrator to start a sandbox.';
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
      final req = await Navigator.of(context).push<JsonMap>(MaterialPageRoute(
          builder: (_) =>
              ContactScreen(book: book, readOnly: widget.narrator == null)));
      if (req != null && mounted && widget.narrator != null) {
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
    if (busy || widget.narrator == null) return;
    setState(() {
      busy = true;
      menuText = null;
      error = null;
    });
    try {
      if (folder != null) {
        await continueCampaign(folder!, widget.narrator!, snapshot!, action!);
        input.clear();
        await load();
        return;
      }
      final u = await widget.store.read();
      final seed = jsonDecode(await rootBundle.loadString('assets/seed.json'))
          as Map<String, dynamic>;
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
      final sandbox = SandboxContext(seed, u.day, hour);
      final locations = sandbox.allowed(scene?['locationId']);
      final saved = await widget.store.residents();
      final (next, batch) = await generateScene(
          widget.narrator!,
          {
            'day': u.day,
            'turn': u.turn,
            'profile': profile,
            'localNpcs': [
              for (final n in saved)
                if (scene != null && n['locationId'] == scene!['locationId'])
                  residentView(n, locations[n["locationId"]] ?? "Unknown")
            ],
            'localGates': scene == null
                ? []
                : await widget.store.gateViews(scene?['locationId']),
            'approximateShiftHour': hour,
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
          residents: saved,
          sandbox: sandbox);
      await widget.store.commitScene(
          expected: u,
          profile: profile,
          scene: next.toJson(),
          action: action,
          batch: batch);
      recordFlags(
          File(path.join(
              path.dirname(widget.store.db.path), 'narrator_flags.jsonl')),
          next.flags,
          turn: u.turn + 1,
          day: u.day,
          revision: u.turn + 1);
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

  @override
  Widget build(BuildContext context) {
    final linked = snapshot != null;
    final readOnly = widget.narrator == null;
    final children = <Widget>[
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
      else if (active == null && readOnly)
        const Text("Review requires a linked save.")
      else if (active == null)
        FilledButton(
            onPressed: busy ? null : () => run(null),
            child: const Text('Create character and opening'))
      else if (scene != null) ...[
        Text(scene!['prose'] as String,
            style: const TextStyle(fontSize: 18, height: 1.5)),
        const SizedBox(height: 16),
        if (linked)
          Container(
              padding: const EdgeInsets.fromLTRB(14, 10, 12, 10),
              decoration: const BoxDecoration(
                  color: Color(0xff242221),
                  border: Border(
                      left: BorderSide(color: Color(0xffdfbe85), width: 3))),
              child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('OBJECTIVE',
                        style: TextStyle(
                            fontSize: 11,
                            color: Color(0xffdfbe85),
                            letterSpacing: 1.5,
                            fontWeight: FontWeight.w700)),
                    const SizedBox(height: 4),
                    Text(scene!['objective'],
                        style: const TextStyle(
                            fontSize: 15, fontWeight: FontWeight.w500))
                  ]))
        else
          Text('Objective: ${scene!['objective']}'),
        if (linked) const SizedBox(height: 14),
        if (folder == null) ...[
          for (final gate in gates) gatePanel(gate),
          const Text('Mechanical check (manual test mode)'),
          DropdownButton<String>(
              value: domain,
              items: ['social', 'duel', 'engineering', 'force']
                  .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                  .toList(),
              onChanged: busy ? null : (v) => setState(() => domain = v!)),
          DropdownButton<String>(
              value: difficulty,
              items: ['routine', 'challenging', 'extreme']
                  .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                  .toList(),
              onChanged: busy ? null : (v) => setState(() => difficulty = v!)),
          FilledButton(
              onPressed: busy ? null : check,
              child: const Text('Commit check')),
          if (runtime != null)
            Text(
                'Force: ${runtime!['force']} | Last check: ${runtime!['lastCheck']}'),
        ],
        if (readOnly)
          const Padding(
              padding: EdgeInsets.symmetric(vertical: 12),
              child: Text('Read-only · Link a narrator from Home to play.')),
        for (final (index, c) in (scene!['choices'] as List).indexed) ...[
          OutlinedButton(
              style: linked
                  ? OutlinedButton.styleFrom(
                      alignment: Alignment.centerLeft,
                      minimumSize: const Size(0, 48),
                      padding: const EdgeInsets.symmetric(
                          horizontal: 16, vertical: 10),
                      shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12)),
                      backgroundColor: const Color(0xff1e1e20),
                      foregroundColor: const Color(0xfff2ddb6),
                      disabledForegroundColor: Colors.white60,
                      side: const BorderSide(color: Colors.white12))
                  : null,
              onPressed: busy || readOnly ? null : () => run(c as String),
              child: Text(
                  folder != null && layout?['actions']?['numbered'] != false
                      ? '${index + 1}. $c'
                      : c as String)),
          if (linked) const SizedBox(height: 6)
        ],
        if (!readOnly &&
            (folder == null ||
                layout?['actions']?['custom_input'] != false)) ...[
          TextField(
              minLines: 2,
              maxLines: 6,
              controller: input,
              decoration: const InputDecoration(labelText: '7. Custom action')),
          FilledButton(
              onPressed: busy
                  ? null
                  : () {
                      if (input.text.trim().isNotEmpty) run(input.text);
                    },
              child: const Text('Submit action'))
        ]
      ] else
        const Text('No playable scene for this sandbox character.'),
      if (folder == null)
        const Text(
            'Gate actions update the ledger immediately. Your next story action brings the narrator up to date.')
    ];
    return Scaffold(
      appBar: AppBar(
          title: Text(!linked
              ? 'A New Life'
              : readOnly
                  ? 'Campaign review'
                  : 'Campaign'),
          actions: [
            if (linked && !readOnly)
              Padding(
                  padding: const EdgeInsets.only(right: 12),
                  child: ConstrainedBox(
                      constraints: BoxConstraints(
                          maxWidth: MediaQuery.sizeOf(context).width * .32),
                      child: Text(widget.narrator!.provider,
                          overflow: TextOverflow.ellipsis))),
          ]),
      body: linked
          ? CampaignDeck(
              snapshot: snapshot!,
              layout: layout,
              portrait: portrait,
              onContacts: openContacts,
              busy: busy,
              story: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: children))
          : Center(
              child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 760),
                  child: ListView(
                      padding: const EdgeInsets.all(20), children: children))),
    );
  }
}
