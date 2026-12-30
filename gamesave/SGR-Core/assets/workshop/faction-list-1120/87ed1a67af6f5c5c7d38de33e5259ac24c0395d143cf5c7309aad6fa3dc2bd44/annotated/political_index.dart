import 'dart:convert';
import '../../lib/core/npc_compiler.dart';

void main() => print(const JsonEncoder.withIndent('  ').convert({
      for (final id in catalog.keys)
        if (id != 'NONE') id: catalog[id]!['name']
    }));

// SGR ASSET SKILL 1
// faction-list-1120@87ed1a67af6f5c5c7d38de33e5259ac24c0395d143cf5c7309aad6fa3dc2bd44
// Output SHA-256 b4f7f2090013f568bae5ae8a5df0975c6c0b4207c8cfb72b9a910bace67f1428
// Tool Dart 3.14.4 and Python 3
// Source status source
// How Run dart tools/preview/political_index.dart > tools/faction_names.json to extract named NPC factions.
// Original source. No parent asset skills.
// Provides [data] Stable compiler IDs and public names.
// See stamp.json for settings, input order and exact source hashes.
