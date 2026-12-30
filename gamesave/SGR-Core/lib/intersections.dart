/// Historical presence uses a shared galactic minute scale, not turn numbers.
class Presence {
  final String universeId, characterId, locationId, snapshotId;
  final int arrival, departure;
  final bool authorized;
  Presence({required this.universeId, required this.characterId,
    required this.locationId, required this.snapshotId, required this.arrival,
    required this.departure, required this.authorized}) {
    if (arrival < 0 || departure <= arrival || [universeId, characterId, locationId, snapshotId].any((s)=>s.trim().isEmpty)) {
      throw ArgumentError('Invalid presence interval or identity');
    }
  }
  bool overlaps(Presence other) => authorized && other.authorized &&
    universeId != other.universeId && locationId == other.locationId &&
    arrival < other.departure && other.arrival < departure;
}
/// Eligibility is not a decision to introduce a character.
bool eligibleIntersection(Presence a, Presence b, {required bool historyCompatible,
  required bool destinationIdentityAvailable, required bool narrativeFit}) =>
  a.overlaps(b) && historyCompatible && destinationIdentityAvailable && narrativeFit;
