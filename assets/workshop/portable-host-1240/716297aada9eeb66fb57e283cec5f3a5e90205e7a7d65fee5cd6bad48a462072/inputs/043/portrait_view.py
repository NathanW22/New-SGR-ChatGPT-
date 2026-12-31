"""Read only the player's latest observation. Never use a full NPC sheet as a prompt."""
import hashlib
import json
from pathlib import Path

from campaign_save import require

ROOT=Path(__file__).resolve().parents[1]


def visible(part):
    return (part.get('visible') is not False and not part.get('hidden') and not part.get('private')
            and part.get('known') is not False and part.get('visibility') in (None,'player','public','observed'))


def string(x):
    return x.strip() if isinstance(x,str) and x.strip() else None


def details(visual):
    """Common public fields for the self view, contact dossier and art direction."""
    mask=visual.get('disguise')
    if mask is not None and mask is not False:
        desc=mask.get('visible_description') if isinstance(mask,dict) else mask
        yield 'Disguise',string(desc) or 'Concealing attire'
        return
    kit=visual.get('equipment')
    parts=kit.values() if isinstance(kit,dict) else kit if isinstance(kit,list) else [kit]
    for part in parts:
        if isinstance(part,dict):
            part=part.get('name') if visible(part) else None
        if string(part):
            yield 'Equipped',string(part)
    for k,label in [('injuries','Injury'),('cybernetics','Cybernetic')]:
        for part in visual.get(k,[]):
            if not visible(part) or part.get('status') in ('healed','removed'):
                continue
            line=' · '.join(filter(None,[string(part.get('location')),string(part.get('visible_description'))]))
            if line:
                yield label,line
    if string(visual.get('condition')):
        yield 'Condition',string(visual['condition'])


def stock(cid,fp):
    """Only signed tiles with the exact recorded fingerprint can stand in for cached art."""
    from asset_bridge import BASE
    from asset_skills import verify
    source=ROOT/'tools/preview'
    index=json.loads((source/'contact-index.json').read_bytes())
    old=index['legacy'].get(cid)
    tile=old[2] if old and old[3]==fp else index['network'].get(fp)
    if tile is None:
        return None
    pin=json.loads((source/'contacts-pins.json').read_bytes())['tiles'][tile]
    path=ROOT/f'assets/contacts/{tile}.png'
    require(not path.is_symlink() and verify(BASE,pin)['output']['sha256']==hashlib.sha256(path.read_bytes()).hexdigest(),
            'Bundled portrait mismatch')
    return path,pin


def inspect(root,snapshot,args):
    from appearance import public,request
    host=args[:1]==['--host']
    r=snapshot['records']
    pc=r['character']['id']
    ids=(args[1:] if host else args) or [pc]
    require(1<=len(ids)<=6 and len(ids)==len(set(ids)),'Choose one to six distinct subjects')
    state=r['appearance']
    people={n['id']:n for n in r['npcs']['records']}
    results=[]
    for who in ids:
        n=people.get(who)
        card=(n or {}).get('public_contact') or {}
        require(who==pc or (n and visible(n) and visible(card) and n.get('identity_known') is not False
                and card.get('identified') is not False and who!='unknown_woman_92'),
                'Choose a known subject')
        entry=state['characters'].get(who)
        require(entry and entry.get('known'),'No observed appearance')
        rev=public(state,who)['appearance']
        require(rev,'No observed appearance')
        result=request(root,who)
        row=dict(status=result['status'],observedTurn=entry.get('observed_turn',rev['turn']),
                 revision=entry.get('observed_count',1),
                 details=[dict(label=k,value=v) for k,v in details(rev['visual'])])
        if host:
            row['hostOnly']=dict(subject=who,fingerprint=rev['fingerprint'],asset=result['asset'],
                                 source=result.get('asset_skill'))
            if result['status']=='pending':
                row['hostOnly']['generation']=result['generation']
        results.append(row)
    return dict(checkpoint=snapshot['sha256'],portraits=results)
