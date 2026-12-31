// SGR native-campaign-1230 • verified manual handoff, session selection.
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:path/path.dart' as path;
import 'core/campaign_shelf.dart';
import 'narrator.dart';
import 'play.dart';
import 'store.dart';

class CampaignShelf extends StatefulWidget {
  final Store store;
  final Narrator? narrator;
  final String root;
  const CampaignShelf(
      {super.key,
      required this.store,
      this.narrator,
      this.root = const String.fromEnvironment('SGR_CAMPAIGN_LIBRARY')});
  @override
  State<CampaignShelf> createState() => _Shelf();
}

class _Shelf extends State<CampaignShelf> {
  late final root = widget.root.isNotEmpty
      ? widget.root
      : path.join(path.dirname(widget.store.db.path), 'campaigns');
  late Future<Map<String, CampaignCard?>> cards = compute(scanCampaigns, root);
  void refresh() => setState(() {
        cards = compute(scanCampaigns, root);
      });
  Future<void> open(CampaignCard card, Narrator? narrator) async {
    await Navigator.push(
        context,
        MaterialPageRoute(
            builder: (_) => Play(
                store: widget.store,
                narrator: narrator,
                campaignDirectory: card.folder,
                selection: card)));
    if (mounted) refresh();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('Campaigns'), actions: [
        IconButton(
            onPressed: refresh,
            icon: const Icon(Icons.refresh),
            tooltip: 'Refresh')
      ]),
      body: Center(
          child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760),
              child: FutureBuilder<Map<String, CampaignCard?>>(
                  future: cards,
                  builder: (context, state) {
                    if (state.connectionState != ConnectionState.done)
                      return const Center(child: CircularProgressIndicator());
                    return ListView(
                        padding: const EdgeInsets.all(16),
                        children: [
                          const Text('Local campaigns',
                              style: TextStyle(
                                  fontSize: 24, fontWeight: FontWeight.bold)),
                          const Text(
                              'Stage one folder per save with SGR.py device. Review offline without advancing a turn.'),
                          const SizedBox(height: 8),
                          SelectableText(root),
                          const Divider(height: 32),
                          if (state.hasError)
                            const Text(
                                'Cannot read this library. Check the folder and access.'),
                          if (state.data?.isEmpty == true)
                            const Text('No campaigns staged here.'),
                          for (final entry in state.data?.entries ??
                              const <MapEntry<String, CampaignCard?>>[])
                            Card(
                                child: Padding(
                                    padding: const EdgeInsets.all(16),
                                    child: Column(
                                        crossAxisAlignment:
                                            CrossAxisAlignment.start,
                                        children: [
                                          Text(entry.key,
                                              style: TextStyle(
                                                  color: Theme.of(context)
                                                      .colorScheme
                                                      .primary)),
                                          if (entry.value case final card?) ...[
                                            Text(card.name,
                                                style: Theme.of(context)
                                                    .textTheme
                                                    .headlineSmall),
                                            Text(card.when),
                                            Text(card.location),
                                            Text(
                                                'Checkpoint ${card.checkpoint.substring(0, 12)}'),
                                            const SizedBox(height: 12),
                                            Wrap(
                                                spacing: 12,
                                                runSpacing: 8,
                                                children: [
                                                  FilledButton(
                                                      onPressed: () =>
                                                          open(card, null),
                                                      child: const Text(
                                                          'Review offline')),
                                                  if (widget.narrator != null)
                                                    OutlinedButton(
                                                        onPressed: () => open(
                                                            card,
                                                            widget.narrator),
                                                        child: const Text(
                                                            'Play with linked AI')),
                                                ])
                                          ] else
                                            const Text(
                                                'Unavailable. Finish any edits and stage a verified copy.'),
                                        ])))
                        ]);
                  }))));
}
