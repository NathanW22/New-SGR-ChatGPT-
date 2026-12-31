import 'dart:convert';

import 'package:crypto/crypto.dart';
import 'gear_contract.dart';

/// Only publish a coherent, reproducible pair. Unversioned callers retain
/// signature equipment fallback. Explicit replay requires a verified pair.
class GearTables {
  static Map<String, dynamic> registry = const {};
  static Map<String, dynamic> pools = const {};

  static String? get revision => loaded ? gearRevision : null;

  static bool get loaded => registry.isNotEmpty;

  static Future<void> load(Future<String> Function(String) readAsset) async {
    try {
      final source = await readAsset('assets/gear_registry.json');
      final table = await readAsset('assets/gate_loot_pools.json');
      if (sha256.convert(utf8.encode(source)).toString() != registryPin ||
          sha256.convert(utf8.encode(table)).toString() != lootPin) {
        throw const FormatException(
            'Gear and loot assets differ from their reviewed revisions.');
      }
      final reg = jsonDecode(source) as Map<String, dynamic>;
      final loot = jsonDecode(table) as Map<String, dynamic>;
      final items = reg['gear'] as Map<String, dynamic>;
      final ranks = loot['pools'] as Map<String, dynamic>;
      for (final roles in ranks.values) {
        for (final pool in (roles as Map).values) {
          for (final row in pool as List) {
            if (row is! Map ||
                !items.containsKey(row['name']) ||
                row['weight'] is! int ||
                row['weight'] <= 0) {
              throw const FormatException('Invalid loot entry');
            }
          }
        }
      }
      registry = items;
      pools = ranks;
    } catch (_) {
      registry = const {};
      pools = const {};
    }
  }

  /// Weighted draw from pools[rank][role]; [roll] is a [0, 1) draw from the
  /// caller's seeded Rolls so spawns stay deterministic. Null when the
  /// tables are not loaded or the pool is missing.
  static String? drawLoot(String rank, String role, double roll) {
    final byRole = pools[rank];
    if (byRole is! Map) return null;
    final pool = byRole[role];
    if (pool is! List || pool.isEmpty) return null;
    var total = 0;
    for (final e in pool) {
      total += (e['weight'] as num).toInt();
    }
    if (total <= 0) return null;
    var ticket = roll * total;
    for (final e in pool) {
      ticket -= (e['weight'] as num).toInt();
      if (ticket < 0) return e['name'] as String;
    }
    return pool.last['name'] as String;
  }
}
