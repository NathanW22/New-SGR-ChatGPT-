import 'npc_compiler.dart';

void validateFactions(dynamic ledger, Map pc) {
  void check(bool ok) {
    if (!ok) throw const FormatException('Invalid faction ledger');
  }

  check(ledger is Map &&
      ledger['schema'] == 1 &&
      ledger['owner'] == pc['id'] &&
      ledger['origin'] is Map &&
      ledger['balances'] is Map &&
      ledger['receipts'] is List);
  final values = <String, List<int>>{};
  bool valid(dynamic key) => key != 'NONE' && catalog.containsKey(key);
  for (final row in (ledger['origin'] as Map).entries) {
    check(valid(row.key) &&
        row.value is Map &&
        row.value['rep'] is int &&
        row.value['rep'].abs() <= 100 &&
        row.value['ip'] == 0);
    values[row.key] = [row.value['rep'], 0];
  }
  final used = <String>{};
  for (final receipt in ledger['receipts']) {
    check(receipt is Map &&
        receipt['key'] is String &&
        used.add(receipt['key']) &&
        receipt['action'] is String &&
        receipt['result'] is Map &&
        receipt['result']['credits'] is int &&
        receipt['result']['effects'] is List);
    for (final change in receipt['result']['effects']) {
      check(change is Map &&
          valid(change['faction']) &&
          change['standing'] is int &&
          change['influence'] is int);
      final row = values.putIfAbsent(change['faction'], () => [0, 0]);
      row[0] += change['standing'] as int;
      row[1] += change['influence'] as int;
      check(row[0].abs() <= 100 && row[1] >= 0);
    }
  }
  check(values.length == ledger['balances'].length);
  for (final entry in values.entries) {
    final row = ledger['balances'][entry.key];
    check(row is Map &&
        row['rep'] is int &&
        row['ip'] is int &&
        entry.value[0] == row['rep'] &&
        entry.value[1] == row['ip']);
  }
}

List<Map<String, dynamic>> publicFactions(Map r) {
  final accounts = r['factions']?['balances'] as Map? ?? {};
  return [
    for (final key in accounts.keys.toList()..sort())
      {
        'name': catalog[key]!['name'],
        'standing': accounts[key]['rep'],
        'influence': accounts[key]['ip']
      }
  ];
}

String factionLines(Map r) => [
      for (final n in r['factions']?['local_supply'] ?? [])
        "\n${n['lane']} · ${n['stage']} · ${n['message']} ${n['markup']}% local surcharge",
      for (final f in publicFactions(r))
        "\n${f['name']} · ${f['standing']} standing · ${f['influence']} IP"
    ].join();
