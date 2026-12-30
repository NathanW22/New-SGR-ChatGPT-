import 'dart:convert';
import 'package:flutter/services.dart';

/// Generated gear tables: the 342-item gear registry and the rank x role
/// gate loot pools, built from the canonical SGR sheets (Weapons, Armor,
/// Accessories). Sheets stay canonical; regenerate the JSON assets after
/// any sheet publish. Both tables are optional at runtime: when they fail
/// to load, spawns keep their signature weapons and equipment resolution
/// falls back to the hardcoded gear.
class GearTables {
  static Map<String, dynamic> registry = const {};
  static Map<String, dynamic> pools = const {};

  static bool get loaded => registry.isNotEmpty;

  static Future<void> load() async {
    try {
      final reg = jsonDecode(
              await rootBundle.loadString('assets/gear_registry.json'))
          as Map<String, dynamic>;
      final loot = jsonDecode(
              await rootBundle.loadString('assets/gate_loot_pools.json'))
          as Map<String, dynamic>;
      registry = (reg['gear'] as Map).cast<String, dynamic>();
      pools = (loot['pools'] as Map).cast<String, dynamic>();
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
