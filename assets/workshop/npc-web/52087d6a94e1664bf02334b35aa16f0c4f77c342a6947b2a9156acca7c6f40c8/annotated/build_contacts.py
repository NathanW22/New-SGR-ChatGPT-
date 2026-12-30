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
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'bridge.js'
    subprocess.run(['dart','compile','js','-O2','--no-source-maps',str(p/'web_contacts.dart'),'-o',str(path)],check=True)
    swap('<script>const rows=',"""<!-- SGR 1.5.2 • npc-web | Preserved original controls and rolls. Build source in tools/preview/build_contacts.py. -->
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
# npc-web@52087d6a94e1664bf02334b35aa16f0c4f77c342a6947b2a9156acca7c6f40c8
# Output SHA-256 017d144e6d3110a3c52d1e5197afb1fb93a57ebaea8046140b0759c3c71919b6
# Tool Dart JS and Python
# Source status source
# How Run python3 tools/preview/build_contacts.py to insert one field and a private contact web into the original interface.
# Original source. No parent asset skills.
# Provides [mechanics] Age budget followed by backstory-driven linked sheets.
# See stamp.json for settings, input order and exact source hashes.
