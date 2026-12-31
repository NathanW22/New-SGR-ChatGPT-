// SGR native-campaign-1240 • verified manual handoff, session selection.
import 'dart:io';
import 'package:flutter/services.dart';
import 'core/device_exchange.dart';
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
  static const channel = MethodChannel('sgr/device_exchange');
  bool working = false;
  String? notice;

  Future<void> transfer([CampaignCard? selected]) async {
    if (working) return;
    setState(() {
      working = true;
      notice = null;
    });
    Directory? tmp;
    try {
      tmp = await Directory.systemTemp.createTemp('sgr-exchange-');
      final file = path.join(tmp.path, 'Campaign.sgrsave');
      if (selected != null) {
        await compute(prepareTransfer, (card: selected, file: file));
        if (!mounted) return;
        if (await channel.invokeMethod<bool>('save', file) == true)
          notice = 'Copy exported. Keep this private file with your campaign.';
        return;
      }
      if (await channel.invokeMethod<bool>('open', file) != true || !mounted)
        return;
      final result = await compute(
          reviewTransfer, (root: root, file: file, approval: null as String?));
      if (!mounted) return;
      final ready = result['status'] == 'accept';
      final approved = await showDialog<bool>(
          context: context,
          builder: (context) => AlertDialog(
                  title: Text(switch (result['status']) {
                    'accept' => 'Review checkpoint',
                    'hold' => 'Progress differs',
                    _ => 'Already on this device'
                  }),
                  scrollable: true,
                  content: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        checkpoint('Incoming', result['incoming']),
                        for (final local in result['local'])
                          checkpoint(local['folder'], local),
                        Text(switch (result['status']) {
                          'accept' =>
                            'Add this save as a new campaign? All earlier copies stay available.',
                          'hold' =>
                            'The histories, layout or artwork differ. Keep both originals and compare their last shared save.',
                          _ =>
                            'This checkpoint is already available. No copy is needed.'
                        }),
                      ]),
                  actions: [
                    TextButton(
                        onPressed: () => Navigator.pop(context, false),
                        child: Text(ready ? 'Cancel' : 'Close')),
                    if (ready)
                      FilledButton(
                          onPressed: () => Navigator.pop(context, true),
                          child: const Text('Add campaign'))
                  ]));
      if (approved != true || !mounted) return;
      final done = await compute(reviewTransfer,
          (root: root, file: file, approval: result['approval'] as String?));
      notice = 'Added ${done['folder']}. Choose Review offline to inspect it.';
      if (mounted) refresh();
    } on FormatException catch (e) {
      notice = e.message;
    } catch (_) {
      notice =
          'Transfer stopped. Check the file, access and pending edits. Existing saves are unchanged.';
    } finally {
      try {
        await tmp?.delete(recursive: true);
      } on FileSystemException {
        notice = 'Clear the app’s temporary files after closing the game.';
      }
      if (mounted)
        setState(() {
          working = false;
        });
    }
  }

  Widget checkpoint(String label, Map row) => Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(label,
            style: TextStyle(color: Theme.of(context).colorScheme.primary)),
        Text(row['name'], style: const TextStyle(fontWeight: FontWeight.bold)),
        Text("Day ${row['day']} · Turn ${row['turn']} · ${row['time']}"),
        Text(row['location']),
        SelectableText("Checkpoint ${row['checkpoint'].substring(0, 12)}")
      ]));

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
            onPressed: working ? null : refresh,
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
                              'Choose a trusted .sgrsave file or stage a folder with SGR.py device. Review offline without spending a turn.'),
                          const SizedBox(height: 8),
                          FilledButton.icon(
                              onPressed: working ? null : () => transfer(),
                              icon: const Icon(Icons.file_open_outlined),
                              label: const Text('Import campaign')),
                          if (working) const LinearProgressIndicator(),
                          if (notice != null)
                            Semantics(liveRegion: true, child: Text(notice!)),
                          ExpansionTile(
                              title: const Text('Local folder'),
                              children: [SelectableText(root)]),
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
                                                      onPressed: working
                                                          ? null
                                                          : () =>
                                                              open(card, null),
                                                      child: const Text(
                                                          'Review offline')),
                                                  OutlinedButton(
                                                      onPressed: working
                                                          ? null
                                                          : () =>
                                                              transfer(card),
                                                      child: const Text(
                                                          "Export copy")),
                                                  if (widget.narrator != null)
                                                    OutlinedButton(
                                                        onPressed: working
                                                            ? null
                                                            : () => open(
                                                                card,
                                                                widget
                                                                    .narrator),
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
