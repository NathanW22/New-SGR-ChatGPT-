// SGR 1.5.2 • Adds a single dossier field before Inventory. The original
// generator still performs every existing roll. The Dart compiler builds ties.
let resolveNetwork
function connectWeb(fn){resolveNetwork=fn}
function network(npc,count,story,ties=[]){
 const data=JSON.parse(resolveNetwork(JSON.stringify({npc,count,story,ties})))
 if(data.error)throw Error(data.error)
 return data
}
function contactPanel(c,web){
 c.append(el('h3',web.target+' known contacts'),el('p',web.links.length+' linked · '+web.state))
 if(!web.target)return
 if(web.state!=='complete'){
  const text=el('textarea'),known=el('textarea'),apply=el('button','Build contact web'),message=el('p')
  for(const e of [text,known]){e.rows=4;e.style.cssText='box-sizing:border-box;width:100%;padding:10px;font:inherit;background:#111b29;color:white;border:1px solid #53657c;border-radius:8px'}
  text.placeholder='Enter the approved backstory here'
  const h=current.dossier.History
  text.value=[h.childhood,h.development,h.affiliationHistory,h.reason,h.formativeEvent].join('. ')+'.'
  known.placeholder='Name | relationship | class | age | faction code'
  c.append(el('h4','Review backstory'),text,el('p','Lock named contacts below, one per line. Use exact class names. Leave unknown values blank.'),known,el('small','Example — Tova Kell | Former shipmate | Pilot | 36 | NONE'),apply,message)
  apply.onclick=()=>{
    try{
     const ties=known.value.split('\n').filter(v=>v.trim()).map(line=>{
      const [name,basis,job,age,faction]=line.split('|').map(v=>v.trim())
      if(!name||!basis)throw Error('Supply a name and a relationship.')
      return {basis,locks:{name,...job&&{class:job},...age&&{age:Number(age)},...faction&&{faction}}}
     })
     current.dossier['Known contacts']=network(current,web.locked?web.target:null,text.value.trim(),ties)
     render()
    }catch(e){message.textContent=e.message}
  }
  return
 }
 c.append(el('p',web.backstory))
 const labels=new Map([[current.id,current.name],...web.people.map(p=>[p.id,p.name])])
 for(const p of web.people){
  const row=el('details'),d=p.dossier
  row.append(el('summary',p.name+' · '+d.Progression.class+' · '+d.Identity.age))
  for(const edge of web.edges.filter(e=>e.a===p.id||e.b===p.id)){
   row.append(el('p',labels.get(edge.a===p.id?edge.b:edge.a)+' — '+edge.basis))
  }
  const view=el('details'),body=el('pre',JSON.stringify(d,null,2))
  body.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere'
  view.append(el('summary','Full private NPC sheet'),body);row.append(view);c.append(row)
 }
}
