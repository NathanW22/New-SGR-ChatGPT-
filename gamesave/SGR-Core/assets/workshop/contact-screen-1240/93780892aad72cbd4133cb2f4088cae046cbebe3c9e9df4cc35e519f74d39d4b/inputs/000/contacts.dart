import 'dart:convert';
import 'package:flutter/material.dart';
import 'core/campaign_folder.dart';
import 'core/relay.dart';

const _gold = Color(0xffe8c488),
    _panel = Color(0xff1b1f22),
    _mist = Color(0xffbec4c7);

class ContactScreen extends StatefulWidget {
  final JsonMap book;
  final bool readOnly;
  const ContactScreen({super.key, required this.book, this.readOnly = false});
  @override
  State<ContactScreen> createState() => _ContactsState();
}

class _ContactsState extends State<ContactScreen> {
  final query = TextEditingController();
  int filter = 0;
  List get cards => widget.book['contacts'];
  @override
  void dispose() {
    query.dispose();
    super.dispose();
  }

  bool matches(Map c) {
    final term = query.text.trim().toLowerCase();
    if (filter == 1 && c['blocked'] != null ||
        filter == 2 && c['identified'] == true) return false;
    return [
      c['name'],
      c['role'],
      c['alert'],
      c['channel'],
      c['circle'],
      c['species'],
      c['duration'],
      for (final key in [
        'facts',
        'leads',
        'operations',
        'history',
        'appearance'
      ])
        for (final e in c[key]) ...[e['value'], e['label'], e['source']]
    ].whereType<String>().any((v) => v.toLowerCase().contains(term));
  }

  Future<void> overview(int i) async {
    FocusManager.instance.primaryFocus?.unfocus();
    final stack = [i];
    while (mounted) {
      final index = stack.last;
      final c = cards[index] as JsonMap;
      final result = await showDialog<Object>(
          context: context,
          builder: (ctx) => Dialog(
              backgroundColor: _panel,
              insetPadding:
                  const EdgeInsets.symmetric(horizontal: 12, vertical: 28),
              child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 540),
                  child: Column(mainAxisSize: MainAxisSize.min, children: [
                    Padding(
                        padding: const EdgeInsets.fromLTRB(16, 6, 6, 4),
                        child: Row(children: [
                          if (stack.length > 1)
                            IconButton(
                                tooltip: 'Back to previous contact',
                                onPressed: () => Navigator.pop(ctx, -1),
                                icon: const Icon(Icons.arrow_back)),
                          const Expanded(
                              child: Text('Contact overview',
                                  style: TextStyle(
                                      color: _gold,
                                      fontWeight: FontWeight.w600))),
                          IconButton(
                              tooltip: 'Close overview',
                              onPressed: () => Navigator.pop(ctx),
                              icon: const Icon(Icons.close))
                        ])),
                    const Divider(height: 1),
                    Flexible(
                        child: SingleChildScrollView(
                            padding: const EdgeInsets.all(17),
                            child: Column(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  _person(c, true),
                                  if (c['expanded'] == true)
                                    const Text('Background expansion',
                                        style: TextStyle(
                                            color: _mist, fontSize: 12)),
                                  const SizedBox(height: 14),
                                  if (c['channel'] != null)
                                    Text(c['channel'],
                                        style: const TextStyle(color: _mist)),
                                  if (c['blocked'] != null)
                                    Text(c['blocked'],
                                        style: const TextStyle(color: _mist))
                                  else if (!widget.readOnly)
                                    FilledButton.icon(
                                        style: FilledButton.styleFrom(
                                            backgroundColor: _gold,
                                            foregroundColor: Colors.black),
                                        onPressed: () async {
                                          final req = await showDialog<JsonMap>(
                                              context: ctx,
                                              builder: (_) => _RelayDialog(
                                                  widget.book, index));
                                          if (ctx.mounted && req != null)
                                            Navigator.pop(ctx, req);
                                        },
                                        icon: const Icon(Icons.cell_tower),
                                        label:
                                            const Text('Attempt comm relay')),
                                  if (c['scores'].isNotEmpty) ...[
                                    _heading('Relationship'),
                                    _scores(c)
                                  ],
                                  for (final pair in const {
                                    'facts': 'Known facts',
                                    'operations': 'Orders & operations',
                                    'leads': 'Unconfirmed',
                                    'history': 'Shared history',
                                    'appearance': 'Last observed appearance'
                                  }.entries)
                                    if (c[pair.key].isNotEmpty) ...[
                                      _heading(pair.value),
                                      for (final e in c[pair.key]) ...[
                                        Text(e['label'],
                                            style: const TextStyle(
                                                fontSize: 13, color: _mist)),
                                        Text(e['value'],
                                            style:
                                                const TextStyle(fontSize: 16)),
                                        if (e['source'] != null)
                                          Text(e['source'],
                                              style: const TextStyle(
                                                  color: Color(0xff9ed4ce),
                                                  fontSize: 12)),
                                        const SizedBox(height: 10)
                                      ]
                                    ],
                                  if (c['connections'] != null) ...[
                                    _heading('Known connections'),
                                    for (final j in c['connections'])
                                      ListTile(
                                          contentPadding: EdgeInsets.zero,
                                          title: Text(cards[j]['name']),
                                          subtitle:
                                              Text(cards[j]['role'] ?? ''),
                                          trailing:
                                              const Icon(Icons.chevron_right),
                                          onTap: () => Navigator.pop(ctx, j))
                                  ]
                                ])))
                  ]))));
      if (!mounted || result == null) return;
      if (result is JsonMap) {
        Navigator.of(context).pop(result);
        return;
      }
      if (result == -1) {
        stack.removeLast();
      } else if (stack.contains(result)) {
        stack.removeRange(stack.indexOf(result as int) + 1, stack.length);
      } else {
        stack.add(result as int);
      }
    }
  }

  Widget _heading(String label) => Padding(
      padding: const EdgeInsets.only(top: 16, bottom: 10),
      child: Text(label.toUpperCase(),
          style: const TextStyle(
              color: _gold,
              fontSize: 12,
              letterSpacing: 1.3,
              fontWeight: FontWeight.bold)));
  Widget _person(Map c, bool full) {
    final size = full
        ? 85.0
        : switch (widget.book['portraitSize']) {
            'large' => 79.0,
            'compact' => 49.0,
            _ => 64.0
          };
    final fallback = ColoredBox(
        color: const Color(0xff373633),
        child: Center(
            child: Text(
                c['identified'] ? c['name'].toString().characters.first : '?',
                style: const TextStyle(color: _gold, fontSize: 24))));
    final photo = c['png'] != null
        ? Image.memory(base64Decode(c['png']),
            fit: BoxFit.cover, errorBuilder: (_, e, s) => fallback)
        : c['tile'] != null
            ? Image.asset('assets/contacts/${c['tile']}.png',
                fit: BoxFit.cover, errorBuilder: (_, e, s) => fallback)
            : fallback;
    return Row(children: [
      ClipRRect(
          borderRadius: BorderRadius.circular(12),
          child: SizedBox(width: size, height: size * 4 / 3, child: photo)),
      const SizedBox(width: 12),
      Expanded(
          child:
              Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(c['name'],
            style: TextStyle(
                fontSize: full ? 22 : 18,
                fontWeight: FontWeight.bold,
                height: 1.17)),
        if (c['role'] != null)
          Text(
              c['suspected'] &&
                      !RegExp('^(suspected|possible|alleged|rumored)',
                              caseSensitive: false)
                          .hasMatch(c['role'])
                  ? 'Possible role · ${c['role']}'
                  : c['role'],
              style: TextStyle(color: c['suspected'] ? _gold : _mist)),
        if (c['age'] != null ||
            c['duration'] != null ||
            c['circle'] != null ||
            full && c['species'] != null)
          Text(
              [
                if (full) c['species'],
                c['circle'],
                if (c['age'] != null) 'Age ${c['age']}',
                c['duration']
              ].whereType<String>().join(' · '),
              style: const TextStyle(color: _mist, fontSize: 13)),
        if (c['alert'] != null)
          Text(c['alert'], style: const TextStyle(color: _gold, fontSize: 13)),
      ])),
      if (!full)
        Icon(c['blocked'] == null ? Icons.cell_tower : Icons.chevron_right,
            color: c['blocked'] == null ? _gold : _mist, size: 19)
    ]);
  }

  Widget _scores(Map c) => LayoutBuilder(builder: (_, box) {
        final columns = box.maxWidth < 265 ||
                MediaQuery.textScalerOf(context).scale(14) > 17
            ? 1
            : 2;
        return Wrap(spacing: 14, runSpacing: 10, children: [
          for (final e in (c['scores'] as Map).entries)
            SizedBox(
                width: (box.maxWidth - 14 * (columns - 1)) / columns,
                child: Column(children: [
                  Row(children: [
                    Expanded(
                        child:
                            Text(e.key, style: const TextStyle(fontSize: 13))),
                    Text('${e.value}/100',
                        style: const TextStyle(color: _gold, fontSize: 12))
                  ]),
                  if (widget.book['charts'])
                    LinearProgressIndicator(
                        value: e.value / 100,
                        color: _gold,
                        backgroundColor: Colors.white12)
                ]))
        ]);
      });
  @override
  Widget build(BuildContext context) {
    final indexes = [
      for (var i = 0; i < cards.length; i++)
        if (matches(cards[i])) i
    ];
    return Theme(
        data: ThemeData.dark(useMaterial3: true),
        child: Builder(
            builder: (inner) => Scaffold(
                backgroundColor: const Color(0xff101315),
                appBar: AppBar(title: Text('Contacts · ${cards.length}')),
                body: SafeArea(
                    child: Center(
                        child: ConstrainedBox(
                            constraints: const BoxConstraints(maxWidth: 680),
                            child: ListView(
                                padding: const EdgeInsets.all(14),
                                keyboardDismissBehavior:
                                    ScrollViewKeyboardDismissBehavior.onDrag,
                                children: [
                                  TextField(
                                      controller: query,
                                      decoration: InputDecoration(
                                          prefixIcon: const Icon(Icons.search),
                                          hintText:
                                              'Search names, roles or intel',
                                          suffixIcon: IconButton(
                                              tooltip: 'Clear',
                                              icon: const Icon(Icons.clear),
                                              onPressed: () =>
                                                  setState(query.clear))),
                                      onChanged: (_) => setState(() {})),
                                  Wrap(spacing: 6, children: [
                                    for (final e in [
                                      'All',
                                      'Relay',
                                      'Unidentified'
                                    ].asMap().entries)
                                      ChoiceChip(
                                          showCheckmark: false,
                                          label: Text(e.value),
                                          selected: filter == e.key,
                                          onSelected: (_) =>
                                              setState(() => filter = e.key))
                                  ]),
                                  if (indexes.isEmpty)
                                    const Text('No contacts found'),
                                  for (final i in indexes)
                                    Card(
                                        color: _panel,
                                        clipBehavior: Clip.antiAlias,
                                        child: InkWell(
                                            onTap: () => overview(i),
                                            child: Padding(
                                                padding:
                                                    const EdgeInsets.all(12),
                                                child: Column(children: [
                                                  _person(cards[i], false),
                                                  if (cards[i]['scores']
                                                      .isNotEmpty) ...[
                                                    const Divider(height: 24),
                                                    _scores(cards[i])
                                                  ]
                                                ]))))
                                ])))))));
  }
}

class _RelayDialog extends StatefulWidget {
  final JsonMap book;
  final int index;
  const _RelayDialog(this.book, this.index);
  @override
  State<_RelayDialog> createState() => _RelayState();
}

class _RelayState extends State<_RelayDialog> {
  String mode = relayModes.first, message = '';
  @override
  Widget build(BuildContext context) {
    final c = widget.book['contacts'][widget.index];
    return AlertDialog(
        backgroundColor: _panel,
        scrollable: true,
        title: Text(c['name']),
        content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(c['channel']),
              for (final v in relayModes)
                ChoiceChip(
                    label: Text(v),
                    selected: mode == v,
                    onSelected: (_) => setState(() => mode = v)),
              if (mode == relayModes[1])
                TextField(
                    maxLength: 320,
                    maxLines: 3,
                    decoration: const InputDecoration(labelText: 'Message'),
                    onChanged: (s) => setState(() => message = s)),
              const Text(
                  'One story turn. Delivery and a reply are uncertain. Shared channels may expose your cover.')
            ]),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel')),
          FilledButton(
              onPressed: mode == relayModes[1] && message.trim().isEmpty
                  ? null
                  : () => Navigator.pop(
                      context,
                      requestRelay(widget.book, widget.index, mode,
                          mode == relayModes[1] ? message : '')),
              child: const Text('Attempt · 1 turn'))
        ]);
  }
}
