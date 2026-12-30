import 'dart:math';
import 'package:flutter/material.dart';
import 'core/expedition.dart';
class ExpeditionLab extends StatefulWidget {
 const ExpeditionLab({super.key});
 @override State<ExpeditionLab> createState()=>_ExpeditionLabState();
}
class _ExpeditionLabState extends State<ExpeditionLab>{
 final rng=Random(); late Gate gate; late Fighter pc,boss; int room=0; String log=''; String target='torso';
 @override void initState(){super.initState();reset();}
 void reset(){gate=Gate.generate(rng.nextInt(1<<30),'A');pc=Fighter(id:'runner',level:34,hp:160,senses:20,agility:18,mastery:5,saber:true,items:{'legacy-blade'});boss=Fighter(id:'boss:${gate.seed}',hp:180,senses:18,agility:16,mastery:4,saber:true);room=0;log='Enter the anomaly.';}
 void exchange(){setState((){final hit=Combat.attack(pc,boss,rng,target:target);boss=hit.defender;log='Your attack: ${hit.outcome}';if(boss.alive){final reply=Combat.attack(boss,pc,rng);pc=reply.defender;log+='\nBoss response: ${reply.outcome}';if(!pc.alive){final loot=LegacyLoot.recover(pc,boss,pc.items);pc=loot.$1;boss=loot.$2;log+='\nBoss recovered the legacy blade.';}}});}
 @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Expedition mechanics lab')),body:ListView(padding:const EdgeInsets.all(24),children:[const Text('Isolated prototype — no changes to your campaign.'),Text('${gate.rank}-rank · Room ${room+1}/${gate.rooms.length}'),Text(gate.rooms[room],style:const TextStyle(fontSize:24)),if(room<gate.rooms.length-1)FilledButton(onPressed:()=>setState(()=>room++),child:const Text('Explore next room (layout preview)')) else ...[Text('Boss traits: ${gate.traits.join(', ')}'),Text('Signature abilities: ${gate.abilities.join(', ')} (metadata only)'),Text('Runner HP ${pc.hp} · Boss HP ${boss.hp}'),Text('Runner injuries: ${pc.lostLimbs.join(', ')}'),Text('Boss injuries: ${boss.lostLimbs.join(', ')}'),DropdownButton<String>(value:target,items:['torso','left arm','right arm','left leg','right leg'].map((x)=>DropdownMenuItem(value:x,child:Text(x))).toList(),onChanged:(v)=>setState(()=>target=v!)),FilledButton(onPressed:pc.alive&&boss.alive&&!boss.lostLimbs.contains(target)?exchange:null,child:const Text('Resolve attack and response')),Text('Boss possessions: ${boss.items.join(', ')}')],Text(log),OutlinedButton(onPressed:()=>setState(reset),child:const Text('New isolated expedition'))]));
}
