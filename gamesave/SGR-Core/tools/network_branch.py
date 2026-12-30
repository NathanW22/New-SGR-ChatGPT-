"""Create a separate continuity branch for the supplied undercover campaign."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import tempfile
from campaign_save import atomic, load, envelope, project, require, encode
from campaign_handoff import export
from appearance import resolve

def branch(source, output):
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        archive = temp/'baseline.zip'
        export(source,archive)
        import zipfile
        with zipfile.ZipFile(archive) as z:
            z.extractall(temp)
        root = temp/'gamesave'
        old = load(root)
        r = copy.deepcopy(old['records'])
        pc = r['character']
        require(pc['id']=='rick_skywalker' and 'Vagabond intelligence network for four years' in pc.get('backstory','')
                and 'trained by Mace Windu' in pc['backstory'] and 'Private workshop' in r['inventory']['assets']
                and 'Nar Shaddaa' in r['context_pack']['loc'], 'Review the network for this background first')
        require(not r['context_pack'].get('pending_action') and not r['gate_run'].get('active')
                and not json.loads((root/'ui/ui_state.json').read_text()).get('pending'), 'Resolve pending actions first')
        people = r['npcs']['records']
        from local_host import command
        generated = json.loads(subprocess.check_output(command('contact_network')))
        ids = {p['id'] for p in people}
        names = {str(p.get(k)).casefold() for p in people for k in ('name','public_name')}
        for p in generated:
            require(p['id'] not in ids and p['name'].casefold() not in names,'Duplicate or previously expanded contact')
            ids.add(p['id'])
            names.add(p['name'].casefold())
            people.append(p)
        r['appearance'] = resolve(r,r.get('appearance'))
        r['save_metadata']['network_branch'] = {'origin':old['sha256'],'added':[p['id'] for p in generated],
            'note':'Optional SGR 1.5.2 history expansion. Added contacts are new fiction. No prior orders, debts, intel or favors awarded.'}
        proposal = envelope(r,old['revision'],old['actions'])
        atomic(root/'campaign_state.json',proposal)
        project(root,proposal)
        check = load(root)['records']
        for k in r.keys()-{'appearance','npcs','save_metadata'}:
            require(encode(check[k])==encode(old['records'][k]),'Changed record '+k)
        require(check['npcs']['records'][:-len(generated)]==old['records']['npcs']['records'],'Existing contact changed')
        return export(root,output)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--save',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    print(branch(a.save,a.output))
