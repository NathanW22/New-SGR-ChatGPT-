"""Read-only, offline player-visible contact export. Never exports private NPC sheets."""
import argparse, base64, json, re, hashlib
from pathlib import Path
from campaign_save import load, require
from ui_edit import load as load_ui
ROOT=Path(__file__).resolve().parents[1]
def visible(x):
    return not (x.get('hidden') is True or x.get('private') is True or x.get('known') is False) and x.get('visibility','public') in ('public','player','observed')
def project(save):
    s=load(save); r=s['records']; clock=r['clock_state']; layout=load_ui(save/'ui')['layout']; cards=[]
    dart=(ROOT/'lib/core/contact_book.dart').read_text(); mapping={fp:int(i) for fp,i in re.findall(r"'([a-f0-9]{64})': (\d+)",dart)}; mapping.update({fp:int(i) for i,fp in re.findall(r"(\d+),\s*'([a-f0-9]{64})'",dart)})
    legacy={'veyra_senn':('Veyra Senn','Intelligence broker'),'mace_windu':('Mace Windu','Former master'),'san_hill':('San Hill','Banking Clan chairman'),'unknown_woman_92':('Unidentified woman','Suspected Sith intermediary')}
    for n in r['npcs']['records']:
        c=n.get('public_contact',{}); ident=n['id']; old=legacy.get(ident)
        if not visible(n) or not visible(c) or not (old or c or n.get('known') is True): continue
        masked=c.get('identified') is False or n.get('identity_known') is False
        name=None if masked else c.get('name') or n.get('public_name') or (old[0] if old else None)
        card={'name':name or c.get('alias') or 'Unidentified contact','role':c.get('role') or n.get('public_role') or (old[1] if old and not masked else ''),'identified':bool(name and ident!='unknown_woman_92'),'scores':{},'facts':[],'operations':[],'leads':[],'history':[],'appearance':[],'blocked':'Offline dossier — communication requires gameplay confirmation'}
        def add(key,label,value):
            if isinstance(value,(str,int)) and value!='': card[key].append({'label':label,'value':str(value)})
        for key in ('relationship','location','last_seen','status','affiliation','species','age','relationship_months'):
            add('facts',key.replace('_',' ').title(),c.get(key))
        for key in ('facts','operations','leads','events'):
            for e in c.get(key,[]):
                if isinstance(e,dict) and visible(e): add('history' if key=='events' else 'leads' if e.get('confirmed') is False else key,e.get('label','Recorded'),e.get('text'))
                elif isinstance(e,str): add('history' if key=='events' else key,'Recorded',e)
        if old and not masked:
            for key in ('location','last_seen','relationship','age','species','relationship_months','payment_received'): add('facts',key.replace('_',' ').title(),n.get(key))
            add('operations','Order',n.get('order'))
        for key in ('trust','respect','loyalty','attraction'):
            v=c.get('metrics',{}).get(key,n.get(key) if ident=='veyra_senn' else None)
            if type(v) is int and 0<=v<=100: card['scores'][key.title()]=v
        for m in r['missions']['records']:
            if not masked and visible(m) and m.get('agent')==ident:
                add('operations','Mission',m.get('objective') or m.get('status'))
                if m.get('id')=='refinery' or m.get('reported') is True:
                    for f in m.get('findings',[]): add('operations','Reported finding',f)
        a=r['appearance']['characters'].get(ident,{}); fp=a.get('known'); rev=next((v for v in a.get('history',[]) if v.get('fingerprint')==fp and v.get('turn')==a.get('known_turn')),None)
        if rev and not masked:
            add('appearance','Last observed turn',rev['turn']); add('appearance','Appearance revision',a['history'].index(rev)+1)
            if card['identified']:
                for k,v in rev.get('visual',{}).get('physical_traits',{}).items(): add('appearance',k.replace('_',' ').title(),v)
            tile=mapping.get(fp)
            if tile is not None and layout['imagery']['cinematic']:
                card['png']=base64.b64encode((ROOT/'assets/contacts'/f'{tile}.png').read_bytes()).decode()
        cards.append(card)
    return {'contacts':cards,'day':clock['day'],'turn':clock['turn'],'time':clock['local_time'],'checkpoint':s['sha256'],'charts':layout['visuals']['charts'],'portraitSize':layout['imagery']['portrait_size']}
def export(save,out):
    require(not out.resolve().is_relative_to(save.resolve()),'Export outside save')
    book=project(save); template=(ROOT/'tools/preview/seamless_contacts.html').read_text(); out.write_text(template.replace('/*BOOK*/',json.dumps(book).replace('<',r'\u003c')),encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--save',type=Path,required=True);p.add_argument('--html',type=Path,required=True);a=p.parse_args();export(a.save,a.html)

# SGR ASSET SKILL 1
# seamless-contacts@d89956dd2bc71ca148dd58defd1a02c49a9f6b5086288800d328aa303e81b4f6
# Output SHA-256 ec92ff99ec677be491fd9f53262a6a3ded26a1465c69c22f75db878ec184c3ef
# Tool Python and HTML
# Source status source
# How Export player-visible records and matching portrait assets into local tabs.
# Original source. No parent asset skills.
# Provides [workflow] Read-only offline contact navigation
# See stamp.json for settings, input order and exact source hashes.
