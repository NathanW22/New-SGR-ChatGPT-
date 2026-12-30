import '../lib/core/network.dart';

void main() {
  final g = Galaxy();
  for (int d = 1; d <= 365; d++) {
    if ([1, 5, 15, 30, 50, 100, 150, 365].contains(d)) {
      print(
          'Day $d • ${g.markets.values.where((m) => m.imports > 0).length} importing • ${g.markets.values.where((m) => m.funds == 0).length} empty treasuries • ${g.markets.values.where((m) => m.stock == 0).length} sold out • index ${g.index}');
    }
    g.nextDay();
  }
}
