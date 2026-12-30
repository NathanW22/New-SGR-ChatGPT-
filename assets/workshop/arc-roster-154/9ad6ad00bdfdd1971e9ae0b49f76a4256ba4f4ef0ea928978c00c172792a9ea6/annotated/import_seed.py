import csv,io,json,sys,zipfile,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
with zipfile.ZipFile(sys.argv[1]) as z:
 def rows(file,keys):
  data=csv.DictReader(io.StringIO(z.read('SGR Current Version/data/'+file).decode('utf-8-sig')))
  return [{k:r[k] for k in keys} for r in data if r.get(keys[0])]
 npcs=rows('02_npc_roster.csv',['npc_id','name','species','role','loc_id','faction_id','dialogue_voice','key_traits'])
 locations=rows('06_locations.csv',['location_id','name','type','key_lore_notes'])
 for row in json.loads((root/'tools/arc_roster.json').read_text()):
  if not any(n['npc_id']==row['npc_id'] or n['name'].casefold()==row['name'].casefold() for n in npcs):
   npcs.append(row)
 for records,key in [(npcs,'npc_id'),(locations,'location_id')]:
  assert len({r[key] for r in records})==len(records),key
 (root/'assets/seed.json').write_text(json.dumps({'npcs':npcs,'locations':locations},ensure_ascii=False,indent=2))
 print(len(npcs),len(locations))

# SGR ASSET SKILL 1
# arc-roster-154@9ad6ad00bdfdd1971e9ae0b49f76a4256ba4f4ef0ea928978c00c172792a9ea6
# Output SHA-256 7d9d6e1d7579ea324d000b57373fa80eac6add036bd020607aafc0a56650f6fd
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Append four compatible story profiles after the supplied CSV roster and retain original order.
# Original source. No parent asset skills.
# Provides [data] Stable NPC seed library.
# See stamp.json for settings, input order and exact source hashes.
