class Universe {
  final int day, turn;
  final String? activeCharacter;
  final bool order66;
  const Universe({this.day=1,this.turn=0,this.activeCharacter,this.order66=false});
  int get phase => order66 ? 2 : 1;
  Universe advance(int days) {
    if (days < 0 || activeCharacter == null) throw StateError('Invalid advance');
    return Universe(day:day+days,turn:turn+1,activeCharacter:activeCharacter,order66:order66 || day+days>=100);
  }
  Universe enter(String id) {
    if(activeCharacter != null || id.trim().isEmpty) throw StateError('Invalid character entry');
    return Universe(day:day,turn:turn,activeCharacter:id,order66:order66);
  }
  Universe die() {
    if(activeCharacter==null) throw StateError('No active character');
    return Universe(day:day,turn:turn+1,order66:order66);
  }
}
