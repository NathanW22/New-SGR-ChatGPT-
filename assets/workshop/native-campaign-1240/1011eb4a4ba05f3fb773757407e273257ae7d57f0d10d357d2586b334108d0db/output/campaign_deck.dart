// SGR • native-campaign-1221 • see skills/native-campaign.md.
// Render a verified snapshot. No writes, provider calls or simulation here.
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'core/campaign_folder.dart';
import 'core/campaign_play.dart';

const menuIcons = {
  'Character': Icons.person_outline,
  'Inventory': Icons.backpack_outlined,
  'Missions': Icons.checklist_rounded,
  'Contacts': Icons.people_outline,
  'Intel': Icons.hub_outlined,
  'Galaxy': Icons.public,
  'History': Icons.menu_book_outlined,
  'Save': Icons.storage_rounded,
  'Ship': Icons.rocket_launch_outlined,
  'Crew': Icons.groups_outlined,
  'Factions': Icons.flag_outlined,
  'Brief': Icons.article_outlined,
};
const _muted = Color(0xffbdbec3);
const _mint = Color(0xff46c894);
const _blue = Color(0xff71a8f5);
const _gold = Color(0xffdfbe85);

String _digits(dynamic n) => n is int
    ? n.toString().replaceAllMapped(RegExp(r'\B(?=(\d{3})+(?!\d))'), (_) => ',')
    : n?.toString() ?? '—';

class CampaignDeck extends StatelessWidget {
  final JsonMap snapshot;
  final JsonMap? layout;
  final Uint8List? portrait;
  final VoidCallback? onContacts;
  final Widget story;
  final bool busy;
  const CampaignDeck(
      {super.key,
      required this.snapshot,
      this.layout,
      this.portrait,
      this.onContacts,
      required this.story,
      this.busy = false});

  void _open(BuildContext context, String name) {
    if (name == 'Contacts' && onContacts != null) {
      onContacts!();
      return;
    }
    final text = snapshotMenu(snapshot, layout, '/${name.toLowerCase()}');
    final body = Column(mainAxisSize: MainAxisSize.min, children: [
      ListTile(
          leading: Icon(menuIcons[name], color: _gold),
          title: Text(name),
          trailing: IconButton(
              tooltip: 'Close',
              onPressed: () => Navigator.pop(context),
              icon: const Icon(Icons.close))),
      const Divider(height: 1),
      Flexible(
          child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: SelectionArea(
                  child: Text(text,
                      style: const TextStyle(height: 1.55, fontSize: 16))))),
    ]);
    if (MediaQuery.sizeOf(context).width >= 720) {
      showDialog<void>(
          context: context,
          builder: (_) => Dialog(
              child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 560),
                  child: body)));
    } else {
      showModalBottomSheet<void>(
          context: context,
          isScrollControlled: true,
          useSafeArea: true,
          showDragHandle: true,
          builder: (ctx) => SafeArea(
              child: ConstrainedBox(
                  constraints: BoxConstraints(
                      maxHeight: MediaQuery.sizeOf(ctx).height * .72),
                  child: body)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = snapshot['records'],
        clock = r['clock_state'],
        scene = r['context_pack'];
    final fields = <String, String>{
      'day': 'Day ${clock["day"]}',
      'turn': 'Turn ${clock["turn"]}',
      if (clock['local_time'] != null)
        'local_time': clock['local_time'].toString(),
      'location': scene['loc'],
      if (clock['o66'] != null) 'countdown': 'O66 · ${clock["o66"]}',
      if (clock['era'] is String) 'era': clock['era'],
    };
    final header = layout?['header']?['fields'] ??
        ['day', 'turn', 'local_time', 'location'];
    final heading =
        Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(
          [
            for (final k in header)
              if (k != 'location' && fields.containsKey(k)) fields[k]
          ].join('   ·   '),
          style: const TextStyle(
              color: _gold, fontSize: 13, fontWeight: FontWeight.w600)),
      if (header.contains('location'))
        Text(fields['location']!,
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
      const SizedBox(height: 14)
    ]);
    final profile = _profile(context, r);
    return SafeArea(child: LayoutBuilder(builder: (ctx, b) {
      final expanded = b.maxWidth >= 960 && b.maxHeight >= 420;
      final pad = layout?['theme']?['spacing'] == 'compact' ? 12.0 : 16.0;
      Widget pane(Widget w, String id) => SingleChildScrollView(
          key: PageStorageKey(id),
          primary: false,
          padding: EdgeInsets.all(pad),
          child: w);
      return Align(
          alignment: Alignment.topCenter,
          child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: expanded ? 1320 : 740),
              child: expanded
                  ? Row(
                      key: const ValueKey('two panes'),
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                          SizedBox(
                              width: (b.maxWidth * .4).clamp(386.0, 464.0),
                              child: pane(profile, 'dossier')),
                          Expanded(
                              child: pane(
                                  Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.stretch,
                                      children: [heading, story]),
                                  'scene')),
                        ])
                  : pane(
                      Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            heading,
                            profile,
                            const SizedBox(height: 22),
                            story
                          ]),
                      'combined')));
    }));
  }

  Widget _profile(BuildContext context, Map r) {
    final pc = r['character'], level = r['progression']?['level'];
    final images = layout?['imagery'];
    final name = pc['name'] as String;
    final identity =
        Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(name,
          style: const TextStyle(
              fontSize: 23, height: 1.17, fontWeight: FontWeight.w800)),
      for (final line in [
        [pc['primary'], pc['character_class']],
        [if (level != null) 'Level $level', pc['secondary']]
      ])
        if (line.whereType<String>().isNotEmpty)
          Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(line.whereType<String>().join(' · '),
                  style: const TextStyle(
                      color: _muted,
                      fontSize: 15,
                      fontWeight: FontWeight.w500))),
      if ((layout?['status']?['fields'] ?? ['detection'])
              .contains('detection') &&
          pc['detection'] != null)
        Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
                pc['detection'] is String
                    ? pc['detection']
                    : 'Detection ${pc["detection"]}',
                style:
                    const TextStyle(color: _mint, fontWeight: FontWeight.w600)))
    ]);
    final fallback = DecoratedBox(
        decoration: const BoxDecoration(
            gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [Color(0xff524338), Color(0xff211f25)])),
        child:
            Center(child: Icon(Icons.person_outline, size: 52, color: _gold)));
    final picture = ClipRRect(
        borderRadius: BorderRadius.circular(16),
        child: AspectRatio(
            aspectRatio: .75,
            child: portrait == null
                ? fallback
                : Image.memory(portrait!,
                    fit: BoxFit.cover,
                    semanticLabel: name,
                    cacheWidth: 480,
                    errorBuilder: (_, __, ___) => fallback)));
    final status =
        layout?['status']?['fields'] ?? ['vitality', 'force', 'credits'];
    final menu = layout?['menus']?['items'] ?? menuIcons.keys.take(8);
    final labels = [
      for (final m in menu)
        if (menuIcons.containsKey(m)) m as String
    ];
    return DecoratedBox(
        decoration: BoxDecoration(
            color: const Color(0xff1d1d1f),
            borderRadius: BorderRadius.circular(22),
            border: Border.all(color: Colors.white12)),
        child: Padding(
            padding: const EdgeInsets.all(14),
            child: LayoutBuilder(builder: (ctx, b) {
              final scale = MediaQuery.textScalerOf(ctx);
              final size = switch (images?['portrait_size']) {
                'large' => 132.0,
                'compact' => 72.0,
                _ => 105.0
              };
              final photo = SizedBox(
                  width: (b.maxWidth * .32).clamp(0.0, size), child: picture);
              final stats = <Widget>[
                for (final k in status)
                  if (k == 'vitality' || k == 'force' || k == 'credits')
                    _Stat(k, pc[k], pc['max_$k'],
                        layout?['visuals']?['charts'] != false)
              ];
              final cols = b.maxWidth >= scale.scale(12) * 24
                  ? 4
                  : b.maxWidth >= scale.scale(12) * 12
                      ? 2
                      : 1;
              final statCols = b.maxWidth >= scale.scale(16) * 16 ? 3 : 1;
              final stack = b.maxWidth < scale.scale(16) * 15;
              return Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (images?['cinematic'] == false)
                      identity
                    else if (stack) ...[
                      Align(alignment: Alignment.centerLeft, child: photo),
                      const SizedBox(height: 10),
                      identity
                    ] else
                      Row(children: [
                        photo,
                        const SizedBox(width: 12),
                        Expanded(child: identity)
                      ]),
                    if (stats.isNotEmpty) ...[
                      const SizedBox(height: 16),
                      Wrap(spacing: 8, runSpacing: 10, children: [
                        for (final stat in stats)
                          SizedBox(
                              width:
                                  (b.maxWidth - (statCols - 1) * 8) / statCols,
                              child: stat)
                      ])
                    ],
                    if (labels.isNotEmpty) ...[
                      const Divider(height: 32, color: Colors.white12),
                      Wrap(spacing: 6, runSpacing: 6, children: [
                        for (final label in labels)
                          SizedBox(
                              width: (b.maxWidth - (cols - 1) * 6) / cols,
                              child: TextButton(
                                  key: ValueKey('menu-$label'),
                                  onPressed:
                                      busy ? null : () => _open(context, label),
                                  style: TextButton.styleFrom(
                                      backgroundColor: const Color(0xff070708),
                                      foregroundColor: Colors.white,
                                      shape: RoundedRectangleBorder(
                                          borderRadius:
                                              BorderRadius.circular(12)),
                                      minimumSize: const Size(0, 68),
                                      padding: const EdgeInsets.symmetric(
                                          horizontal: 4, vertical: 10)),
                                  child: Column(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(menuIcons[label], size: 22),
                                        const SizedBox(height: 5),
                                        FittedBox(
                                            fit: BoxFit.scaleDown,
                                            child: Text(label,
                                                softWrap: false,
                                                maxLines: 1,
                                                style: const TextStyle(
                                                    fontSize: 13,
                                                    fontWeight:
                                                        FontWeight.w600)))
                                      ])))
                      ])
                    ]
                  ]);
            })));
  }
}

class _Stat extends StatelessWidget {
  final String field;
  final dynamic value, maximum;
  final bool charts;
  const _Stat(this.field, this.value, this.maximum, this.charts);
  @override
  Widget build(BuildContext context) {
    final title = field[0].toUpperCase() + field.substring(1);
    final meter = field != 'credits';
    final color = field == 'force' ? _blue : _mint;
    final number =
        meter ? '${_digits(value)}/${_digits(maximum)}' : _digits(value);
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      FittedBox(
          fit: BoxFit.scaleDown,
          child: Row(children: [
            if (meter)
              Icon(field == 'force' ? Icons.bolt : Icons.favorite,
                  size: 16,
                  color: field == 'force' ? _gold : const Color(0xffff7075)),
            if (meter) const SizedBox(width: 3),
            Text(title,
                style: const TextStyle(
                    color: _muted, fontSize: 14, fontWeight: FontWeight.w500))
          ])),
      const SizedBox(height: 3),
      FittedBox(
          fit: BoxFit.scaleDown,
          child: Text(number,
              style:
                  const TextStyle(fontSize: 20, fontWeight: FontWeight.bold))),
      if (meter && charts && value is num && maximum is num && maximum > 0)
        Padding(
            padding: const EdgeInsets.only(top: 10),
            child: ExcludeSemantics(
                child: LinearProgressIndicator(
                    value: (value / maximum as double).clamp(0.0, 1.0),
                    color: color,
                    backgroundColor: Colors.white10,
                    borderRadius: BorderRadius.circular(4),
                    minHeight: 5)))
    ]);
  }
}
