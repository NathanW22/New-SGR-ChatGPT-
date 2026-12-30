/// Deterministic, serializable starting mechanics. No random or narrator grants.
class CharacterMechanics {
  static const attributes = ['strength','agility','endurance','reflexes','intelligence','perception','willpower','charisma','engineering','force sensitivity','force control','combat aptitude'];
  static const perkEffects = <String,String>{'dominating presence':'social','apex duelist':'duel','force prodigy':'force','technological savant':'engineering','limitless force potential':'growth'};
  static Map<String,dynamic> compile(Map<String,int> requested, List<String> perks) {
    final scores = <String,int>{for(final key in attributes) key:50,...requested};
    final entries = <Map<String,dynamic>>[];
    final seen = <String>{};
    for(final raw in perks) {
      final key = raw.trim().toLowerCase();
      if(key.isEmpty || !seen.add(key)) continue;
      entries.add({'name':raw.trim(),'effect':perkEffects[key], 'status':perkEffects.containsKey(key)?'active':'unmapped'});
    }
    return {'attributes':scores,'perks':entries,'maxVitality':50+scores['endurance']!, 'maxForce':scores['force sensitivity']!, 'mastery':{'force':scores['force control']!, 'duel':scores['combat aptitude']!, 'engineering':scores['engineering']!},'abilities':<String>[]};
  }
  /// A check is a preview until a gameplay transaction commits its outcome.
  static int score(Map<String,dynamic> state, String domain) {
    const pairs = {'social':['charisma','willpower'],'duel':['combat aptitude','reflexes'],'engineering':['engineering','intelligence'],'force':['force sensitivity','force control']};
    final pair = pairs[domain];
    if(pair==null) throw ArgumentError('Unknown check domain: $domain');
    final a = state['attributes'] as Map;
    final bonus = (state['perks'] as List).any((p)=>p['effect']==domain && p['status']=='active')?10:0;
    return ((a[pair[0]] as int)+(a[pair[1]] as int))~/2+bonus;
  }
}
