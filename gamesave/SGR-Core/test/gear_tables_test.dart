import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/gear_tables.dart';
import 'package:star_gate_runner/core/gate.dart';
import 'package:star_gate_runner/core/progression.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('Bundled tables resolve weighted boundaries across all roles', () async {
    await GearTables.load(rootBundle.loadString);
    expect(GearTables.registry, hasLength(342));
    expect(GearTables.pools, hasLength(7));
    for (final rank in GearTables.pools.keys) {
      final roles = GearTables.pools[rank] as Map;
      expect(roles, hasLength(5));
      for (final role in roles.keys) {
        final rows = roles[role] as List;
        expect(GearTables.drawLoot(rank, role, 0), rows.first['name']);
        expect(GearTables.drawLoot(rank, role, 0.9999999), rows.last['name']);
      }
    }
    final lines = equippedLines({
      'inventory': {
        'equipped': {'main': 'Surplus Scout Rifle'}
      }
    });
    expect(lines.single, contains('aim +2'));
  });

  test('Seeded sentient loadout remains stable and uses the registry',
      () async {
    await GearTables.load(rootBundle.loadString);
    Gate spawn() => Gate.generate(9, 'C',
        location: 'LOC002', entityType: 'Sentient combatant');
    final gate = spawn();
    expect(gate.toJson(), spawn().toJson());
    final inventory =
        gate.inhabitants.expand((n) => n['dossier']['Inventory'] as List);
    expect(
        inventory.any((item) => GearTables.registry.containsKey(item['name'])),
        isTrue);
  });

  test('Missing or corrupt assets clear the whole cache', () async {
    await GearTables.load(rootBundle.loadString);
    expect(GearTables.loaded, isTrue);
    await GearTables.load((_) async => '{}');
    expect(GearTables.loaded, isFalse);
    expect(GearTables.drawLoot('C', 'Elite', 0.5), isNull);
  });
}
