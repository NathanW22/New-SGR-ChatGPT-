"""Local supply operations v1. Quotes and commitments use the same checkpoint."""
import copy
from campaign_save import digest, require
from world_sim import minute
from progression import owned, issue_name

LANES = {
    'freight': ('Repair kit', ('Repair kit','Engineering toolkit','Utility Belt'),
                'A cargo lift has jammed with the last pallet of spare parts halfway up.',
                'The lift grinds free. A fitter takes the first crate straight to the night shift.'),
    'signal': ('Comlink', ('Comlink','Secure communicator','Encrypted datapad'),
               'The relay depot has quarantined a shipment with duplicate serial numbers.',
               'A clean manifest comes back. The depot starts issuing radios again.'),
    'safety': ('Reinforced Work Gloves', ('Padded Work Vest','Reinforced Work Gloves','Armored civilian clothing'),
               'A torn seal has left the safety lockers empty at shift change.',
               'The inspectors sign the release. Workers collect their gear in pairs.'),
    'shelter': ('Hooded Poncho', ('Hooded Poncho','Insulated Coveralls','Thermal Scarf'),
                'A storm front has soaked the relief tents and the dry stores are under tarpaulin and argument.',
                'The dry stores open. Families collect coverings in order of the queue the clerk kept.'),
    'field': ('Ashwalker survival kit', ('Ashwalker survival kit','Dust Goggles','Armored Dust Boots'),
              'Ash and grit have closed the field track, and the survey crews are short of working kit.',
              'The track crew signs the kit back in. Dust goggles go out with the next survey pair.'),
    'transit': ('Flight jacket', ('Flight jacket','Spacer Jacket','Cargo Pants'),
                'A grounded shuttle has stranded its crew without flight gear for the relief run.',
                'The crew kits up in the hangar office. The relief shuttle lifts on the next window.')
}
# Elapsed minutes, stage, markup, contract base, automatic response.
STAGES = [(0,'warning',0,120,'The desk is calling for local help.'),
          (10,'shortage',25,200,'The desk is rationing the remaining stock.'),
          (40,'critical',50,320,'The faction has sent a relief convoy.'),
          (70,'restored',0,0,'The relief shipment has arrived.')]
METHODS = {'crew':(12,100),'express':(5,75)}
QUIET = ['Ask the clerk who signed the original manifest',
         'Compare the dock tally with the last shipment',
         'Find out who is waiting for the next consignment',
         'Check the public arrival board for another route',
         'Ask the shift supervisor about the delay',
         'Leave the desk and return to the previous lead',
         'Ask who the relief is actually for',
         'Check the weather board for the next window',
         'Find the crew that unloaded the last shipment',
         'Compare the price board with yesterday',
         'Ask the desk what runs out next',
         'Walk the queue and listen before deciding']


def identity(port,lane):
    return 'supply-'+digest([port,lane])[:20]


def stage(row,at):
    elapsed=at-row['start']
    require(elapsed>=0,'Supply clock moved backwards')
    if 'finish' in row and at>=row['finish']:
        return (0,'resolved',0,0,LANES[row['lane']][3])
    return next(s for s in reversed(STAGES) if elapsed>=s[0])


def entries(r):
    return r.get('factions',{}).get('supply',{})


def price_stamp(r,item):
    for key,row in entries(r).items():
        if row['port']==r['context_pack']['loc'] and item in LANES[row['lane']][1]:
            at=minute(r['clock_state'])
            rate=stage(row,at)[2]
            if rate:
                return dict(id=key,minute=at,markup=rate)
    return None


def payout(base,method,standing_bonus):
    return base*METHODS[method][1]*(100+standing_bonus)//10000


def bulletin(r):
    from factions import NAMES,tier
    if not entries(r):
        return []
    c=r['context_pack']
    now=minute(r['clock_state'])
    gear=set(map(issue_name,owned(r['inventory'])))
    result=[]
    for key,row in sorted(entries(r).items()):
        if row['port']!=c['loc']:
            continue
        tool,goods,warning,_=LANES[row['lane']]
        _,name,rate,fee,message=stage(row,now)
        until=row['start']+70-now
        sponsor=row['sponsor']
        standing=r['factions']['balances'].get(sponsor,{}).get('rep',0)
        offers=[]
        if fee and sponsor in c.get('faction_offices',[]) and standing>=-9:
            for method,(duration,_) in METHODS.items():
                if duration<=until and (method=='crew' or tool in gear):
                    offers.append(dict(method=method,minutes=duration,
                        credits=payout(fee,method,tier(standing)[1]),tool=tool if method=='express' else None))
        result.append(dict(lane=row['lane'],sponsor=NAMES[sponsor],stage=name,
                           message=(warning+' ' if fee else '')+message,markup=rate,
                           goods=list(goods),minutesToRelief=max(0,until) if fee else 0,
                           nextChange=min((row['start']+s[0]-now for s in STAGES if s[0]>now-row['start']),
                                          default=None) if fee else None,offers=offers))
    return result


def view(r):
    from factions import desk_view
    return dict(location=r['context_pack']['loc'],
                clock={k:r['clock_state'].get(k) for k in ('day','turn','local_time')},
                supply=bulletin(r),**desk_view(r))


def options(note):
    lane=note['lane']
    actions={}
    for bid in note['offers']:
        name='Join the relief crew' if bid['method']=='crew' else 'Bring your '+bid['tool']
        label=f"{name} · {lane} · {bid['minutes']} min · {bid['credits']} credits"
        actions[label]=(bid['method'],bid['minutes'])
    if note['nextChange']:
        label=f"Stay for the next {lane} bulletin · {note['nextChange']} min"
        actions[label]=('wait',note['nextChange'])
    return actions


def apply(r,req,action):
    from factions import settle
    lane,method=req['lane'],req['method']
    ctx=r['context_pack']
    port=ctx['loc']
    ledger=r['factions']
    book=ledger.setdefault('supply',{})
    key=identity(port,lane)
    now=minute(r['clock_state'])
    if method=='post':
        require(key not in book and req['sponsor'] in ctx.get('faction_offices',[]),
                'Use an established local office and an unused supply line')
        book[key]=dict(port=port,sponsor=req['sponsor'],lane=lane,start=now,notice=action)
    elif method in METHODS:
        row=book[key]
        duration=METHODS[method][0]
        at=now-duration
        require('finish' not in row and now<=row['start']+70,'Expired supply contract')
        source=dict(kind='relief',faction=row['sponsor'],id=key,at=at,method=method,
                    base=stage(row,at)[3])
        result=settle(ledger['balances'],source)
        row.update(method=method,finish=now,action=action)
        ledger['receipts'].append(dict(key=key,source=source,action=action,result=result))
        r['character']['credits']+=result['credits']
        return result
    return None


def refresh(r):
    if entries(r):
        r['factions']['local_supply']=bulletin(r)


def validate(r):
    from factions import NAMES
    ledger=r['factions']
    book=entries(r)
    require(isinstance(book,dict),'Malformed supply records')
    paid=set()
    for key,row in book.items():
        complete='finish' in row
        require(set(row)=={'lane','port','sponsor','start','notice'} |
                ({'finish','method','action'} if complete else set()) and
                row['lane'] in LANES and row['sponsor'] in NAMES and row['port'] and
                key==identity(row['port'],row['lane']) and type(row['start']) is int and
                0<=row['start']<=minute(r['clock_state']) and row['notice'],'Invalid supply notice')
        if complete:
            require(row['method'] in METHODS and type(row['finish']) is int and
                    row['finish']<=min(minute(r['clock_state']),row['start']+70),'Invalid restoration')
    for rec in ledger['receipts']:
        src=rec['source']
        if src['kind']=='relief':
            key=src['id']
            row=book.get(key,{})
            require(key==rec['key'] and rec['action']==row.get('action') and
                    src['faction']==row['sponsor'] and src['method']==row['method'] and
                    src['at']+METHODS[src['method']][0]==row['finish'] and
                    src['base']==stage(row,src['at'])[3],'Invalid relief settlement')
            paid.add(key)
        if 'market' in src:
            stamp=src['market']
            row=book.get(stamp['id'])
            require(row and src['port']==row['port'] and src['item'] in LANES[row['lane']][1] and
                    stamp['minute']<=minute(r['clock_state']) and
                    stamp['markup']==stage(row,stamp['minute'])[2]>0,'Invalid local surcharge')
    require(paid=={k for k,v in book.items() if 'finish' in v},'Missing settlement')
    require(ledger.get('local_supply',[])==bulletin(r),'Stale regional briefing')


def draft(snapshot,method,lane,sponsor=None,selected=None):
    from decision import choose
    r=snapshot['records']
    c=r['context_pack']
    require(lane in LANES and method in ('post','wait',*METHODS) and
            r['clock_state'].get('local_time') and not c.get('pending_action') and
            not r['gate_run'].get('active') and r['character']['alive'] and
            not r.get('progression',{}).get('combat'),'Complete the active encounter first')
    req=dict(method=method,lane=lane)
    duration=0
    if method=='post':
        req['sponsor']=sponsor
        label='Read the local '+lane+' notice from '+str(sponsor)
    else:
        require(sponsor is None,'Sponsor is already on the notice')
        note=next((n for n in bulletin(r) if n['lane']==lane),None)
        offered=[(label,d) for label,(op,d) in options(note).items() if op==method] if note else []
        require(offered,'This local offer is unavailable or expired')
        label,duration=offered[0]
    if selected is None:
        selected=choose(snapshot,7,label)
        if selected.get('outcome'):
            return selected
    d=selected['decision']
    require(d['resolver'] in ('story','region') and d['label']==label and not d['credits']
            and d['minutes'] in (0,duration),'Resolve the current choice first')
    from decision import elapse
    copy_r=copy.deepcopy(r)
    elapse(copy_r['clock_state'],duration)
    apply(copy_r,req,selected['action_id'])
    note=next(n for n in bulletin(copy_r) if n['lane']==lane)
    actions=options(note)
    rules={name:dict(resolver='region',minutes=m) for name,(_,m) in actions.items()}
    scene=dict(prose=note['message'],objective='Review the '+lane+' supply line at '+c['loc'],
               choices=[*actions,*QUIET][:6],action_rules=rules)
    return dict(selected,outcome=dict(region=req,scene=scene))


def mapped(snapshot,p):
    for note in bulletin(snapshot['records']):
        for name,(method,_) in options(note).items():
            if name==p['decision']['label']:
                return draft(snapshot,method,note['lane'],selected=p)
    raise ValueError('Refresh the local bulletin before accepting this job')


def prepare(snapshot,proposal):
    from decision import elapse
    req=proposal['outcome']['region']
    require(isinstance(req,dict) and 'method' in req and 'lane' in req,'Missing supply operation')
    d=proposal['decision']
    if d['resolver']=='region':
        expected=mapped(snapshot,{k:v for k,v in proposal.items() if k!='outcome'})
    else:
        expected=draft(snapshot,req['method'],req['lane'],req.get('sponsor'))
    require(digest(expected)==digest(proposal),'Use the unchanged supply proposal')
    r=copy.deepcopy(snapshot['records'])
    clock,c=r['clock_state'],r['context_pack']
    method=req['method']
    elapsed=METHODS[method][0] if method in METHODS else 0
    if method=='wait':
        elapsed=next(n['nextChange'] for n in bulletin(r) if n['lane']==req['lane'])
    elapse(clock,elapsed)
    clock['turn']+=1
    c.pop('action_requirements',None)
    c.update(clock,**proposal['outcome']['scene'],prose_turn=clock['turn'])
    r['history']['events'].append(dict(action_id=proposal['action_id'],action=d['label'],
        turn=clock['turn'],day=clock['day'],time=clock['local_time'],minutes=elapsed,event=c['prose'],
        supply=dict(req)))
    return {**{k:proposal[k] for k in ('action_id','checkpoint','expected_revision')},
            'records':{k:r[k] for k in ('clock_state','context_pack','history')},'supply':req}


def demo():
    """Disposable exercise with the same resolver as a real folder campaign."""
    import tempfile
    from pathlib import Path
    from demo_campaign import create
    from campaign_save import atomic,commit,load,envelope
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)/'exercise'
        create(root)
        r=load(root)['records']
        r['context_pack'].update(loc='Wayfarer freight office',faction_offices=['WAYF'])
        atomic(root/'campaign_state.json',envelope(r,0,{}))
        trail=[]
        for method in ('post','wait','wait','express'):
            s=load(root)
            p=draft(s,method,'freight','WAYF' if method=='post' else None)
            after=commit(root,p,preview=True)
            require(after==commit(root,p)==commit(root,p),'Regional replay failed')
            r=after['records']
            quote=next(q for q in view(r)['desks'][0]['offers'] if q['item']=='Utility Belt' and q['op']=='buy')
            note=bulletin(r)[0]
            trail.append(dict(time=r['clock_state']['local_time'],phase=note['stage'],
                message=note['message'],beltCredits=quote['credits'],contracts=note['offers'],
                credits=r['character']['credits']))
        return dict(practice=True,events=trail,receipt=r['factions']['receipts'][-1]['result'])
