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
    swap('<script>const rows=',"""<!-- SGR 1.12.0 • npc-web | Preserved original controls and rolls. Build source in tools/preview/build_contacts.py. -->
<script>"""+(p/'npc-web.js').read_text()+"\n"+path.read_text().replace('</script','<\\/script')+"\n</script><script>const rows=")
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
# npc-web-1120@cea8ee308baa7b94d35c1d21b5ebf7b36cdaef1232aae9aca1dbb6491c0976e2
# Output SHA-256 53c947f7f80037ce8f893ff0d7ae7c38f7d52b2f1b4b8a0873fb2c384e767b36
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/preview/build_contacts.py to include additive faction choices and the existing network generator.
# Use npc-web-1110@8a15a82ecfc725524ddca130f09cb1c65e6c8052588e17de6a94b5d349e0fef5 [mechanics] Preserve age-scaled networks and contextual inventories.
# Provides [mechanics] Seed-compatible locked NPC generation.
# See stamp.json for settings, input order and exact source hashes.
