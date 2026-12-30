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
    swap('<script>const rows=',"""<!-- SGR 1.14.0 • npc-web | Preserved original controls and rolls. Build source in tools/preview/build_contacts.py. -->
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
# npc-web-1140@fc89345ff2c194f30b02481ee1979c7b54199b02bb918cd05c5101495b950d52
# Output SHA-256 dfd1e54bbeece7ec07d004a669e549ccb5ad2d4f1e629a50874ff0b9c8d142dc
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/preview/build_contacts.py to include additive faction choices and the existing network generator.
# Use npc-web-1130@267eec18c04279858e9cae2b71a34f2ebac60d554e285470d90529355885483d [mechanics] Preserve age-scaled networks and contextual inventories.
# Provides [mechanics] Seed-compatible locked NPC generation.
# See stamp.json for settings, input order and exact source hashes.
