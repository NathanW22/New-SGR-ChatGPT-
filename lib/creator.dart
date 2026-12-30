import 'package:flutter/material.dart';
import 'character_profile.dart';
class Creator extends StatefulWidget {
  const Creator({super.key});
  @override State<Creator> createState()=>_CreatorState();
}
class _CreatorState extends State<Creator> {
  final fields=List.generate(8,(_)=>TextEditingController());
  int step=0;
  final perks=<String>[];
  void addPerk(){final value=fields[5].text.trim();if(value.isEmpty)return;setState((){if(!perks.any((p)=>p.toLowerCase()==value.toLowerCase()))perks.add(value);fields[5].clear();});}
  String? error;
  static const labels=['Age','Name','Paths','Class','Specialty perk','Attributes','Backstory'];
  @override void dispose(){for(final f in fields){f.dispose();}super.dispose();}
  Widget field(int i,String label,{int lines=1})=>TextField(controller:fields[i],decoration:InputDecoration(labelText:label),maxLines:lines,keyboardType:i==0?TextInputType.number:TextInputType.multiline);
  void next(){
    final indices=[[0],[1],[2,3],[4],[5],[6],[7]][step];
    if(step==4){addPerk();if(perks.isEmpty){setState(()=>error="Add at least one perk.");return;}}
    if(step!=6 && step!=4 && indices.any((i)=>fields[i].text.trim().isEmpty) || step==0 && (int.tryParse(fields[0].text.trim())??-1)<0){setState(()=>error='Enter valid information before continuing.');return;}
    if(step==5){try{CharacterProfile.parseAttributes(fields[6].text);}on ArgumentError catch(e){setState(()=>error=e.message.toString());return;}}
    if(step<6){setState((){step++;error=null;});return;}
    final p=CharacterProfile(age:int.parse(fields[0].text.trim()),name:fields[1].text,pathOne:fields[2].text,pathTwo:fields[3].text,characterClass:fields[4].text,perk:perks.join('\n'),stats:fields[6].text,backstory:fields[7].text);
    Navigator.pop(context,p);
  }
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('A new life')),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:680),child:ListView(padding:const EdgeInsets.all(24),children:[
    Text('Step ${step+1} of 7 — ${labels[step]}',style:Theme.of(context).textTheme.headlineSmall),LinearProgressIndicator(value:(step+1)/7),const SizedBox(height:24),
    ...switch(step){0=>[field(0,'Age in years')],1=>[field(1,'Character name')],2=>[field(2,'First path'),field(3,'Second path')],3=>[field(4,'Class')],4=>[for(final p in perks) ListTile(title:Text(p),trailing:IconButton(icon:const Icon(Icons.delete_outline),onPressed:()=>setState(()=>perks.remove(p)))),field(5,'Custom specialty perk'),OutlinedButton(onPressed:addPerk,child:const Text('Add perk'))],5=>[field(6,'Desired attributes and strengths',lines:8),const Text('Optional numeric format: Strength: 90/100. Other descriptions are preserved.')],_=>[field(7,'Your history, abilities, relationships and ambitions',lines:10),const Text('A blank backstory is allowed. Origin and power compilation are not yet implemented.')]},
    if(error!=null)Text(error!),const SizedBox(height:24),FilledButton(onPressed:next,child:Text(step==6?'Save character draft':'Continue')),if(step>0)TextButton(onPressed:()=>setState((){step--;error=null;}),child:const Text('Back')),
  ]))));
}
