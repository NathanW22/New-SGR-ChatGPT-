import 'core/release.dart';
import 'core/gear_tables.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'dispatch.dart';
import 'package:flutter/material.dart';
import 'store.dart';
import 'universe.dart';
import 'creator.dart';
import 'character_profile.dart';
import 'narrator.dart';
import 'play.dart';
import 'expedition_lab.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await GearTables.load(rootBundle.loadString);
  runApp(const Sgr());
}

class Sgr extends StatelessWidget {
  const Sgr({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
      title: 'Star Gate Runner',
      theme: ThemeData.dark(useMaterial3: true).copyWith(
          colorScheme: ColorScheme.fromSeed(
              seedColor: const Color(0xffc9a86a), brightness: Brightness.dark)),
      home: const Home());
}

class Home extends StatefulWidget {
  const Home({super.key});
  @override
  State<Home> createState() => _Home();
}

class _Home extends State<Home> {
  late Future<Store> store = Store.open();
  Narrator? narrator;
  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('STAR GATE RUNNER · $sgrVersion')),
      body: Center(
          child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 680),
              child: ListView(padding: const EdgeInsets.all(24), children: [
                const Text('A galaxy that remembers',
                    style: TextStyle(fontSize: 28)),
                const SizedBox(height: 24),
                FilledButton(
                    onPressed: () => Navigator.push(
                        context,
                        MaterialPageRoute(
                            builder: (_) =>
                                Dispatch(store: store, narrator: narrator))),
                    child: const Text('Gate dispatch · Offline')),
                OutlinedButton(
                    onPressed: () => Navigator.push(
                        context,
                        MaterialPageRoute(
                            builder: (_) => const ExpeditionLab())),
                    child: const Text('Expedition mechanics lab')),
                FilledButton(
                    onPressed: () => Navigator.push(
                        context,
                        MaterialPageRoute(
                            builder: (_) => FutureBuilder<Store>(
                                future: store,
                                builder: (c, s) => s.hasError
                                    ? Scaffold(
                                        body: Center(
                                            child: Text(
                                                'Storage error: ${s.error}')))
                                    : s.hasData
                                        ? Sandbox(store: s.data!)
                                        : const Scaffold(
                                            body: Center(
                                                child:
                                                    CircularProgressIndicator()))))),
                    child: const Text('Universe foundation sandbox')),
                OutlinedButton(
                    onPressed: () async {
                      final n = await Navigator.push<Narrator>(context,
                          MaterialPageRoute(builder: (_) => const AiCenter()));
                      if (n != null && mounted) setState(() => narrator = n);
                    },
                    child: const Text('AI Linking & Configuration')),
                FilledButton(
                    onPressed: narrator == null
                        ? null
                        : () async {
                            final db = await store;
                            if (mounted)
                              Navigator.push(
                                  context,
                                  MaterialPageRoute(
                                      builder: (_) => Play(
                                          store: db, narrator: narrator!)));
                          },
                    child: const Text('Play / Continue')),
                const Padding(
                    padding: EdgeInsets.only(top: 24),
                    child: Text(
                        'Development build • Experimental narration; mechanics incomplete.'))
              ]))));
}

class AiCenter extends StatefulWidget {
  const AiCenter({super.key});
  @override
  State<AiCenter> createState() => _AiCenter();
}

class _AiCenter extends State<AiCenter> {
  String provider = 'OpenAI';
  final endpoint = TextEditingController();
  final model = TextEditingController();
  final key = TextEditingController();
  @override
  void dispose() {
    endpoint.dispose();
    model.dispose();
    key.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('AI Linking Center')),
      body: Center(
          child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 680),
              child: ListView(padding: const EdgeInsets.all(24), children: [
                DropdownButtonFormField<String>(
                    value: provider,
                    decoration: const InputDecoration(labelText: 'Provider'),
                    items: [
                      'OpenAI',
                      'Anthropic',
                      'xAI',
                      'Ollama',
                      'LM Studio',
                      'Custom endpoint'
                    ]
                        .map((x) => DropdownMenuItem(value: x, child: Text(x)))
                        .toList(),
                    onChanged: (x) => setState(() => provider = x!)),
                TextField(
                    controller: endpoint,
                    decoration:
                        const InputDecoration(labelText: 'Server endpoint')),
                TextField(
                    controller: model,
                    decoration:
                        const InputDecoration(labelText: 'Model identifier')),
                const SizedBox(height: 24),
                TextField(
                    controller: key,
                    obscureText: true,
                    decoration: const InputDecoration(
                        labelText: 'API key (session only)')),
                const Text(
                    'Enter the full messages or chat completions endpoint. Gameplay context is sent to this server. Local HTTP requires platform network configuration.'),
                FilledButton(
                    onPressed: () {
                      try {
                        Navigator.pop(
                            context,
                            Narrator(
                                endpoint: Uri.parse(endpoint.text.trim()),
                                model: model.text.trim(),
                                key: key.text,
                                provider: provider));
                      } catch (e) {
                        ScaffoldMessenger.of(context)
                            .showSnackBar(SnackBar(content: Text("$e")));
                      }
                    },
                    child: const Text('Use narrator'))
              ]))));
}

class Sandbox extends StatefulWidget {
  final Store store;
  const Sandbox({super.key, required this.store});
  @override
  State<Sandbox> createState() => _Sandbox();
}

class _Sandbox extends State<Sandbox> {
  Universe? u;
  String? error;
  bool busy = false;
  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final x = await widget.store.read();
      if (mounted) setState(() => u = x);
    } catch (e) {
      if (mounted) setState(() => error = '$e');
    }
  }

  Future<void> act(String kind,
      {int days = 0, Map<String, dynamic>? profile}) async {
    if (busy) return;
    setState(() => busy = true);
    try {
      final x = await widget.store.apply(
          'action:${DateTime.now().microsecondsSinceEpoch}', kind,
          days: days, profile: profile);
      if (mounted) setState(() => u = x);
    } catch (e) {
      if (mounted) setState(() => error = '$e');
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('Universe sandbox')),
      body: Center(
          child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 680),
              child: ListView(padding: const EdgeInsets.all(24), children: [
                if (error != null) Text(error!),
                if (u == null)
                  const Text('Loading…')
                else ...[
                  Text('Day ${u!.day} · Turn ${u!.turn} · Phase ${u!.phase}',
                      style: const TextStyle(fontSize: 24)),
                  Text(u!.order66 ? 'Order 66 triggered' : 'Republic era'),
                  if (u!.activeCharacter == null)
                    FilledButton(
                        onPressed: busy
                            ? null
                            : () async {
                                final draft =
                                    await Navigator.push<CharacterProfile>(
                                        context,
                                        MaterialPageRoute(
                                            builder: (_) => const Creator()));
                                if (draft != null && mounted)
                                  await act('enter', profile: draft.toJson());
                              },
                        child: const Text('Create character draft'))
                  else ...[
                    FilledButton(
                        onPressed: busy ? null : () => act('advance', days: 1),
                        child: const Text('Advance one day')),
                    OutlinedButton(
                        onPressed:
                            busy ? null : () => act('advance', days: 100),
                        child: const Text('Advance 100 days (test)')),
                    OutlinedButton(
                        onPressed: busy ? null : () => act('death'),
                        child: const Text('Record test character death'))
                  ],
                  const Text(
                      'Developer sandbox only. Test actions are not actual gameplay.')
                ]
              ]))));
}
