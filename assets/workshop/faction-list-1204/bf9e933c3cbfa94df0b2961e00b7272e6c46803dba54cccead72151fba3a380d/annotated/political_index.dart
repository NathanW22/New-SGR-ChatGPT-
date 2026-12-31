import 'dart:convert';
import '../../lib/core/npc_compiler.dart';

void main() => print(const JsonEncoder.withIndent('  ').convert({
      for (final id in catalog.keys)
        if (id != 'NONE') id: catalog[id]!['name']
    }));

// SGR ASSET SKILL 1
// faction-list-1204@bf9e933c3cbfa94df0b2961e00b7272e6c46803dba54cccead72151fba3a380d
// Output SHA-256 b41e00cab8e160f63fbc59eb8b11a51993f36cdd999063e87eb35d3669467214
// Tool Dart 3.14.4 and Python 3
// Source status source
// How Run dart tools/preview/political_index.dart > tools/faction_names.json to extract named NPC factions.
// Original source. No parent asset skills.
// Provides [data] Stable compiler IDs and public names.
// See stamp.json for settings, input order and exact source hashes.
