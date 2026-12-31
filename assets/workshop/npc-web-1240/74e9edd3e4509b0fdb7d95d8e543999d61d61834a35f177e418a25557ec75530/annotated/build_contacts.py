"""Rebuild the supplied standalone interface, preserving existing generator code."""
import subprocess
import tempfile
from pathlib import Path
p=Path(__file__).resolve().parent
s=(p/'npc-original.html').read_text()
def swap(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
groups=subprocess.check_output(['dart',str(p/'factions.dart')],text=True)
swap("const additions=", "const extraFactions="+groups+";Object.assign(catalog,extraFactions);const additions=")
key="if(!eligible.length)throw Error('No compatible faction');"
swap(key, "if(!locks.faction&&eligible.some(k=>!extraFactions[k])){for(let j=eligible.length-1;j>=0;--j)if(extraFactions[eligible[j]])eligible.splice(j,1)}"+key)
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'bridge.js'
    subprocess.run(['dart','compile','js','-O2','--no-source-maps',str(p/'web_contacts.dart'),'-o',str(path)],check=True)
    swap('<script>const rows=',"""<!-- SGR 1.24.0 • npc-web | Preserved original controls and rolls. Build source in tools/preview/build_contacts.py. -->
<script>"""+(p/'npc-web.js').read_text()+"\n"+path.read_text().replace('</script','<\\/script')+"\n</script><script>const rows=")
swap("fields[key]=e;return e", "e.setAttribute('aria-label',label);fields[key]=e;return e")
swap("function generate(seed,locks={},scene={}){", """function buildRequest(op,params={}){
 const reply=JSON.parse(resolveNetwork(JSON.stringify({op,...params})))
 if(reply.error)throw Error(reply.error)
 return reply
}
const buildMenu=buildRequest('menu')
function generate(seed,locks={},scene={}){
 locks=buildRequest('locks',{locks})
 const jobs=k=>{
  const all=catalog[k].classes,id=locks.classId
  if(k==='PREC'&&(id||locks.pathId||locks.secondaryPathId))return []
  if(!id)return all
  if(!locks.class&&all.includes(buildMenu.classes[id]))return [buildMenu.classes[id]]
  return all.filter(job=>buildMenu.roles[id].includes(job))
 }
""")
swap("(!locks.class||catalog[k].classes.includes(locks.class))","(jobs(k).length&&(!locks.class||jobs(k).includes(locks.class)))")
swap("const cls=get('class',r.classes)", "const cls=get('class',jobs(faction))")
swap("Progression:{class:cls,level", "Progression:{class:cls,...(non?{}:buildRequest('build',{seed:String(seed),job:cls,sex,locks})),level")
swap("'class','Class',","'class','Occupation',")
swap("field('locks','stage','Membership stage',stages);","""field('locks','stage','Membership stage',stages)
field('locks','classId','Class',Object.entries(buildMenu.classes))
field('locks','pathId','First path',Object.entries(buildMenu.paths))
field('locks','secondaryPathId','Second path',Object.entries(buildMenu.paths))
field('locks','perkId','First specialty',[])
field('locks','secondPerkId','Second specialty',[])
function buildChoices(){
 const cls=fields.classId, first=fields.pathId, second=fields.secondaryPathId
 const f=fields.faction.value, job=fields.class.value
 for(const option of cls.options){
   const id=option.value
   option.disabled=!!id&&(f==='PREC'||(id==='CLS-12'&&fields.sex.value==='Male')||
       (job?!buildMenu.roles[id].includes(job):!!f&&!catalog[f].classes.some(v=>buildMenu.roles[id].includes(v))))
 }
 if(cls.selectedOptions[0]?.disabled)cls.value=''
 for(const opt of second.options)opt.disabled=!!opt.value&&opt.value===first.value
 if(first.value===second.value)second.value=''
 const enabled=cls.value&&first.value
 const rows=enabled?buildRequest('preview',{input:{classId:cls.value,pathId:first.value}}).perks:[]
 for(const key of ['perkId','secondPerkId']){
  const select=fields[key], saved=select.value
  select.replaceChildren(new Option(enabled?'Automatic':'Choose class and first path',''))
  for(const row of rows)select.add(new Option((row.signature?'★ ':'')+row.name,row.id))
  if(rows.some(row=>row.id===saved))select.value=saved
  select.disabled=!enabled
 }
 if(fields.perkId.value===fields.secondPerkId.value)fields.secondPerkId.value=''
 for(const opt of fields.secondPerkId.options)opt.disabled=!!opt.value&&opt.value===fields.perkId.value
}
for(const key of ['sex','class','pathId','classId','perkId'])fields[key].onchange=buildChoices
buildChoices();
""")
swap("fields.faction.onchange=updateClasses;", "fields.faction.onchange=()=>{updateClasses();buildChoices()};")
swap("updateClasses();roll()", "updateClasses();buildChoices();roll()")
swap("field('advanced','name','Name');","field('locks','knownContacts','Known contacts',null,'number');fields.knownContacts.min=0;fields.knownContacts.max=80;fields.knownContacts.placeholder='Automatic by age';field('advanced','name','Name');")
swap("['age','CRP'].includes(k)","['age','CRP','knownContacts'].includes(k)")
swap("current=generate(++serial,locks);","""current=generate(++serial,locks);
const plan=network(current,locks.knownContacts)
const inventory=current.dossier.Inventory
delete current.dossier.Inventory
current.dossier['Known contacts']=plan
current.dossier.Inventory=inventory
""")
swap("c.replaceChildren();if(!d)", "c.replaceChildren();if($('tab').value==='Known contacts'){contactPanel(c,d);return}if(!d)")
swap(";$('stats').replaceChildren();for(const [k,v]", """;const webButton=el('button',d['Known contacts'].target+' known contacts · View network')
webButton.onclick=()=>{$('tab').value='Known contacts';render();$('tab').scrollIntoView({block:'center'})}
$('subtitle').append(webButton);$('stats').replaceChildren();for(const [k,v]""")
(p.parents[1]/'docs/SGR-NPC-Compiler.html').write_text(s)

# SGR ASSET SKILL 1
# npc-web-1240@74e9edd3e4509b0fdb7d95d8e543999d61d61834a35f177e418a25557ec75530
# Output SHA-256 688f0f61f1bf8971e921d06aeadc7854fb8844c5f8c45d3aaa0dd7fd6a0c80c1
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/preview/build_contacts.py for the shared build selector, class and path locks, specialty choices and existing network generator.
# Use npc-web-1201@33f6ae1cc14b4ca029a5b4a79c63c9f4bb53511ef6e5ee009a6054267de677a2 [mechanics] Preserve age-scaled networks and contextual inventories.
# Provides [mechanics] Seed-compatible locked NPC generation.
# See stamp.json for settings, input order and exact source hashes.
