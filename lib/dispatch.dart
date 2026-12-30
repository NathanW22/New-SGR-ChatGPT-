import 'package:flutter/material.dart';
import 'core/front.dart';
import 'store.dart';
import 'narrator.dart';

class Dispatch extends StatefulWidget {
  final Future<Store> store;
  final Narrator? narrator;
  const Dispatch({super.key, required this.store, this.narrator});
  @override
  State<Dispatch> createState() => _DispatchState();
}

class _DispatchState extends State<Dispatch> {
  final scroll = ScrollController();
  Front? front;
  bool busy = false;
  String? failure;
  late Store store;
  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void dispose() {
    scroll.dispose();
    super.dispose();
  }

  Future<void> load() async {
    try {
      store = await widget.store;
      await store.db.execute(
          'CREATE TABLE IF NOT EXISTS dispatch (id INTEGER PRIMARY KEY, data TEXT NOT NULL)');
      final data = await store.db.query('dispatch', where: 'id=1');
      final f =
          data.isEmpty ? Front() : Front.restore(data.single['data'] as String);
      if (mounted) setState(() => front = f);
    } catch (e) {
      if (mounted)
        setState(() => failure = 'Could not open the expedition. $e');
    }
  }

  Future<void> play(String action) async {
    if (busy) return;
    setState(() {
      busy = true;
      failure = null;
    });
    final before = front!.save;
    try {
      if (action == 'nominate') {
        if (!await nominateContact(widget.narrator!, front!.pitch)) {
          if (mounted)
            ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
                content: Text('The narrator kept this contact local.')));
          return;
        }
      }
      front!.act(action);
      await store.db.transaction((tx) async {
        final prev = await tx.query('dispatch', where: 'id=1');
        if (prev.isNotEmpty && prev.single['data'] != before)
          throw StateError('Save changed. Reopen Gate dispatch.');
        await tx.rawInsert(
            'INSERT OR REPLACE INTO dispatch(id,data) VALUES(1,?)',
            [front!.save]);
      });
      if (mounted && scroll.hasClients) scroll.jumpTo(0);
    } catch (e) {
      front = Front.restore(before);
      failure = 'Action rolled back. $e';
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final v = front?.view();
    return Scaffold(
        appBar: AppBar(title: const Text('Gate dispatch')),
        body: SafeArea(
            child: Center(
                child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 760),
                    child: ListView(
                        controller: scroll,
                        padding: const EdgeInsets.all(18),
                        children: [
                          if (failure != null) Text(failure!),
                          if (busy || v == null && failure == null)
                            const LinearProgressIndicator(),
                          if (v != null) ...[
                            Text(v.title,
                                style:
                                    Theme.of(context).textTheme.headlineMedium),
                            Text(v.subtitle,
                                style:
                                    const TextStyle(color: Color(0xffe0b976))),
                            for (final (title, body) in v.sections)
                              Card(
                                  child: Padding(
                                      padding: const EdgeInsets.all(16),
                                      child: Column(
                                          crossAxisAlignment:
                                              CrossAxisAlignment.start,
                                          children: [
                                            Text(title,
                                                style: Theme.of(context)
                                                    .textTheme
                                                    .titleMedium),
                                            Text(body,
                                                style: const TextStyle(
                                                    height: 1.55))
                                          ]))),
                            if (widget.narrator != null && front!.eligible)
                              OutlinedButton(
                                  onPressed:
                                      busy ? null : () => play('nominate'),
                                  child: const Text(
                                      'Ask linked narrator about a recurring role · sends contact and district details')),
                            for (final entry in v.actions.entries)
                              Padding(
                                  padding:
                                      const EdgeInsets.symmetric(vertical: 3),
                                  child: OutlinedButton(
                                      style: OutlinedButton.styleFrom(
                                          minimumSize: const Size(0, 50)),
                                      onPressed:
                                          busy ? null : () => play(entry.key),
                                      child: Text(entry.value))),
                            const Text(
                                'Local autosave · Separate from AI story and character drafts.'),
                          ]
                        ])))));
  }
}
