"""Linked campaigns. Earn from resolved outcomes, keep all awards inside the save transaction."""
import copy
import hashlib
import json
import os
from campaign_save import require
from corellia import KIT
from faction_gear import CATALOG, SIGNATURES

STATS = ('strength','agility','endurance','reflexes','intelligence','perception',
         'willpower','charisma','engineering','force_sensitivity','force_control','combat_aptitude')
SLOTS = ('head','chest','legs','feet','main','off','back','neck','ring1','ring2','utility1','utility2','utility3')
GATE_XP = {'E':350,'D':850,'C':1700,'B':3500,'A':7500,'S':15000,'EX':25000}
CHECKS = {'social':('charisma','willpower'), 'engineering':('engineering','intelligence'),
          'force':('force_control','force_sensitivity'),'duel':('combat_aptitude','reflexes')}
PERKS = {'social':'Dominating Presence','engineering':'Technological Savant',
         'duel':'Apex Duelist','force':'Force Prodigy'}
# Ten skills for the five unlock slots (levels 10-50). No saber/blaster
# skill: effects() sums skills into the same totals duel() reads as the
# equipped-weapon gate, so a weapon-effect skill would let a character
# strike with a weapon they do not carry.
SKILLS = {'Field calibration':('engineering',6),'Quiet authority':('social',6),
          'Measured focus':('force',6),'Counterstep':('duel',6),'Steady aim':('aim',6),
          'Brace for impact':('armor',3),'Warm introduction':('social',6),
          'Jury-rigged fix':('engineering',6),'Quiet center':('force',6),
          'Closing distance':('duel',6)}
GEAR = {
    'Personal lightsaber':('main','saber',6),'Lightsaber':('main','saber',6),
    'Concealed blaster':('off','blaster',3),'Blaster pistol':('main','blaster',4),
    'Armored civilian clothing':('chest','armor',4),'Flight jacket':('chest','armor',1),
    'Secure communicator':('utility','social',2),'Comlink':('utility','social',1),
    'Engineering toolkit':('utility','engineering',6),'Repair kit':('utility','engineering',3),
    'Encrypted datapad':('utility','engineering',3)
}
GEAR.update({name: spec[1:4] for name, spec in KIT.items()})
GEAR.update({item: (slot, effect, value) for item, slot, effect, value in SIGNATURES.values()})


GEAR.update({name: (slot, effect, bonus)
             for items in CATALOG.values()
             for name, slot, effect, bonus, _price, _minimum in items})


def _load_registry():
    # Generated from the canonical SGR sheets; sheets stay canonical.
    # Optional at runtime: a missing file leaves GEAR as the only registry.
    path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      'assets','gear_registry.json')
    try:
        with open(path,encoding='utf-8') as f:
            gear = json.load(f).get('gear',{})
            return gear if isinstance(gear,dict) else {}
    except (OSError,ValueError,AttributeError):
        return {}


REGISTRY=_load_registry()
# Batch 3: every theme item name resolves in a gear table (registry,
# GEAR, SIGNATURES or faction CATALOG); the granted variant still
# carries its own slot/effect/bonus. Slot/effect match the resolved row.
THEMES = {
    'sentinel':[('Mist pendant','neck','force'),('Clan vambrace','off','armor'),('Temple field wrap','chest','armor'),('Sunspot monocular','head','aim'),('Meditation band','ring','force')],
    'pilot':[('Spacer tool roll','utility','engineering'),('Flight jacket','chest','armor'),('Routefinder survey scope','head','aim'),('Guild factor ledger','utility','social'),('Ashwalker boots','feet','duel')],
    'field':[('Ashwalker survival kit','utility','engineering'),('Redrock tactical greaves','legs','armor'),('Vault stalker visor','head','aim'),('Exile travel cloak','back','armor'),('Clan field knife','off','duel')],
}
TIER = {'routine':(40,250),'challenging':(75,750),'extreme':(110,2000)}
BEATS = {
    'endurance':'You take a longer breath before the familiar ache arrives.',
    'force_sensitivity':'A second pulse emerges beneath the hum of the room.',
    'engineering':'Your fingers find the fault before you reach for the scanner.',
    'charisma':'You hear the opening in a silence and know exactly when to speak.',
    'combat_aptitude':'Your guard settles into place a fraction sooner.',
    'strength':'The crate that used to need both hands comes up with one.',
    'agility':'Your footing finds the narrow ledge without a glance down.',
    'reflexes':'Your hand is already moving when the alarm finishes sounding.',
    'intelligence':'The pattern in the manifest resolves before you finish reading it.',
    'perception':'A changed note in the engine hum reaches you through the deck.',
    'willpower':'The urge to answer at once passes, and the silence holds.',
    'force_control':'The lifted tool steadies, then settles exactly where you meant it to.'
}


def number(x,low=0,high=10**12):
    return type(x) is int and low<=x<=high


def target(level):
    require(number(level,1,50),'Invalid level')
    n=1000
    for _ in range(level-1):
        n=(n*6+2)//5
    return n


def seed(r):
    pc=r['character']
    level=pc.get('level',1)
    xp=pc.get('xp',0)
    ap=pc.get('ap_pool',0)
    require(number(level,1,50) and number(xp) and (level==50 or xp<target(level)) and number(ap),
            'Reconcile legacy level, progress toward the next level and unspent AP before migrating')
    start=dict(level=level,xp=xp,ap_pool=ap)
    return dict(schema=1,owner=pc['id'],origin=start.copy(),**start,level_target=target(level),
                xp_history=[],levels=[],ap_spends=[],total_ap_spent=0,lootbox_history={},
                skills_unlocked={},bonus_ap={},gear={},checks=[],combat=None,encounters={},equipment_log=[])


def validate(p,pc):
    require(isinstance(p,dict) and p.get('schema')==1 and p['owner']==pc['id'],'Invalid progression owner')
    require(number(p['level'],1,50) and p['level_target']==target(p['level'])
            and number(p['xp']) and (p['level']==50 or p['xp']<p['level_target']),'Invalid experience')
    origin=p['origin']
    level,xp=origin['level'],origin['xp']
    require(number(level,1,50) and number(xp) and number(origin['ap_pool'])
            and (level==50 or xp<target(level)), 'Invalid starting balance')
    issued=set()
    expected_levels=[]
    for row in p['xp_history']:
        require(number(row['xp'],1,25000) and row['key'] not in issued,'Repeated or invalid award')
        issued.add(row['key'])
        xp+=row['xp']
        while level<50 and xp>=target(level):
            xp-=target(level)
            level+=1
            expected_levels.append(row['action'])
    require(expected_levels==[x['action'] for x in p['levels']],'Level award source mismatch')
    require((level,xp)==(p['level'],p['xp']),'XP does not reconcile')
    require([x['level'] for x in p['levels']]==list(range(origin['level']+1,level+1))
            and all(x['ap']==(4 if x['level']%5==0 else 3) for x in p['levels']),'Invalid level rewards')
    require(all(number(x['amount'],1,100) and x['stat'] in STATS for x in p['ap_spends']),'Invalid AP spend')
    require(all((k,v) in [('level50',10),('gates50',5)] for k,v in p['bonus_ap'].items()),'Unknown bonus')
    require('level50' not in p['bonus_ap'] or level==50,'Invalid level milestone')
    require('gates50' not in p['bonus_ap'] or sum(k.startswith('gate:') for k in issued)>=50,
            'Invalid Gate milestone')
    pool=origin['ap_pool']+sum(x['ap'] for x in p['levels'])+sum(p['bonus_ap'].values())
    spent=sum(x['amount'] for x in p['ap_spends'])
    require(spent==p['total_ap_spent'] and number(p['ap_pool']) and pool-spent==p['ap_pool'],'AP does not reconcile')
    require(set(p['lootbox_history'])=={str(x['level']) for x in p['levels'] if x['level']%5==0},
            'Missing or unearned crate')
    require(all(str(i) in {str(x['level']) for x in p['levels'] if x['level']%10==0}
                and name in SKILLS for i,name in p['skills_unlocked'].items())
            and len(set(p['skills_unlocked'].values()))==len(p['skills_unlocked']),'Invalid skill')
    fight=p['combat']
    if fight:
        require(fight['foe'] in p['encounters'] and p['encounters'][fight['foe']]['hp']>0
                and pc['alive'] and pc['vitality']>0,'Invalid active duel')


def draw(*parts):
    return int.from_bytes(hashlib.sha256(repr(parts).encode()).digest()[:8],'big')


def theme(pc):
    label=' '.join(str(pc.get(k,'')) for k in ('character_class','primary','secondary')).lower()
    if any(k in label for k in ('jedi','sith','force','chosen')): return 'sentinel'
    return 'pilot' if 'pilot' in label else 'field'


def crate(pc,level):
    family=theme(pc)
    roll=draw(pc['id'],family,level)
    pool=THEMES[family]
    items=[]
    for i in range(2+roll%4):
        name,slot,effect=pool[(i+roll//4)%len(pool)]
        n=draw(roll,i)%100
        quality,bonus=next((t,b) for edge,t,b in [(60,'Common',2),(85,'Uncommon',4),
                          (95,'Rare',7),(99,'Epic',10),(100,'Legendary',15)] if n<edge)
        items.append(dict(name=f'{name} · {quality} {level}',slot=slot,effect=effect,
                          bonus=bonus,rarity=quality))
    return dict(theme=family,level=level,items=items,opened_by=None)


def award(r,p,action,key,xp,source):
    require(number(xp,1,25000) and not any(v['key']==key for v in p['xp_history']),
            'Invalid or previously rewarded outcome')
    p['xp_history'].append(dict(action=action,key=key,source=source,xp=xp,turn=r['clock_state']['turn']))
    p['xp']+=xp
    while p['level']<50 and p['xp']>=p['level_target']:
        p['xp']-=p['level_target']
        p['level']+=1
        level=p['level']
        p['level_target']=target(level)
        ap=4 if level%5==0 else 3
        p['ap_pool']+=ap
        p['levels'].append(dict(action=action,level=level,ap=ap))
        if level%5==0:
            p['lootbox_history'][str(level)]=crate(r['character'],level)
        if level==50:
            p['bonus_ap']['level50']=10
            p['ap_pool']+=10
    if ('gates50' not in p['bonus_ap'] and
        sum(v['key'].startswith('gate:') for v in p['xp_history'])>=50):
        p['bonus_ap']['gates50']=5
        p['ap_pool']+=5


# Preserve name-keyed historical equipment without changing a signed save.
_OLD_ISSUE = {'Concord riot vest':'Accord riot vest', 'Concord cadet baton':'Accord cadet baton'}


def issue_name(item):
    return _OLD_ISSUE.get(item, item)


def owned(inv):
    return [v if isinstance(v,str) else v.get('name') for v in inv.get('items',[])
            if isinstance(v,str) or isinstance(v,dict) and v.get('qty',1)>0 and v.get('condition',1)>0]


def equipment(p,item):
    if item in p['gear']:
        g=p['gear'][item]
        return g['slot'],g['effect'],g['bonus']
    item = issue_name(item)
    if item in GEAR:
        return GEAR[item]
    entry=REGISTRY.get(item)
    if entry:
        # Either-hand items (sheet EquipSlot either_hand) may equip to
        # main or off; compatible() treats 'either' as both.
        slot='either' if entry.get('off_eligible') else entry['slot']
        return slot,entry['effect'],entry['bonus']
    return None


def compatible(slot,group):
    return slot in SLOTS and (slot == group or (group == 'either' and slot in ('main','off'))
                              or (group in ('ring','utility') and slot.startswith(group)))


def two_handed(item):
    # Only registry entries carry the flag; hardcoded GEAR and per-save
    # crate gear are one-handed. A two-handed weapon occupies both hands:
    # it cannot pair with an off-hand item, and dual wielding means two
    # one-handed weapons in main + off.
    entry=REGISTRY.get(item)
    return bool(entry and entry.get('two_handed'))


def effects(p,inv):
    total={}
    seen=set()
    if isinstance(inv.get('equipped'),dict):
        for slot,item in inv['equipped'].items():
            if not isinstance(item,str) or item in seen or item not in owned(inv):continue
            rule=equipment(p,item)
            if not rule or not compatible('chest' if slot=='body' else slot,rule[0]):continue
            seen.add(item)
            total[rule[1]]=total.get(rule[1],0)+rule[2]
            # Sniper weapons grant aim rather than extra damage. A visor alone cannot fire.
            if rule[1]=='aim' and slot=='main' and REGISTRY.get(item,{}).get('category')=='ranged':
                total.setdefault('blaster',0)
    for name in p['skills_unlocked'].values():
        effect,value=SKILLS[name]
        total[effect]=total.get(effect,0)+value
    return total


def stat(pc,k):
    attrs=pc.get('attributes',{})
    value=attrs.get(k,attrs.get(k.replace('_',' '),50))
    require(number(value,0,100),'Invalid attribute')
    return value


def score(pc,e,domain):
    a,b=CHECKS[domain]
    perks=[x if isinstance(x,str) else x.get('name') for x in pc.get('perks',[]) if isinstance(x,(dict,str))]
    return (stat(pc,a)+stat(pc,b))//2+10*(PERKS[domain] in perks)+e.get(domain,0)


def options(p):
    available=[k for k in SKILLS if k not in p['skills_unlocked'].values()]
    return {str(x['level']):available for x in p['levels']
            if x['level']%10==0 and str(x['level']) not in p['skills_unlocked']}


def summary(r):
    p=r.get('progression') or seed(r)
    f=p['combat']
    return {**{k:p[k] for k in ('level','xp','level_target','ap_pool','total_ap_spent','skills_unlocked')},
            'pending_skills':options(p),'unopened':[int(k) for k,v in p['lootbox_history'].items() if not v['opened_by']],
            'equipped':r['inventory'].get('equipped',{}),'effects':effects(p,r['inventory']),
            'encounter':None if not f else dict(opponent=f['name'],round=f['round'],distance=f['distance'])}


def manage(r,operations,action):
    p,pc,inv=r['progression'],r['character'],r['inventory']
    require(isinstance(operations,list) and 1<=len(operations)<=24 and pc['alive'] and not p['combat']
            and not r['gate_run'].get('active') and r['context_pack'].get('pending_action') is None,
            'Finish the encounter or pending decision first')
    messages=[]
    for op in operations:
        require(isinstance(op,dict),'Invalid management request')
        kind=op.get('op')
        if kind=='spend':
            k,n=op.get('stat'),op.get('amount')
            require(set(op)=={'op','stat','amount'} and k in STATS and number(n,1,100)
                    and n<=p['ap_pool'] and stat(pc,k)+n<=100,'Invalid spend, insufficient AP or attribute cap')
            attrs=pc.setdefault('attributes',{})
            name=k.replace('_',' ') if k not in attrs and k.replace('_',' ') in attrs else k
            attrs[name]=stat(pc,k)+n
            if k in ('endurance','force_sensitivity'):
                pc['max_vitality' if k=='endurance' else 'max_force']+=n
            p['ap_pool']-=n
            p['total_ap_spent']+=n
            beat=BEATS.get(k,'You repeat the familiar motion. This time it takes less effort.')
            p['ap_spends'].append(dict(action=action,stat=k,amount=n,beat=beat))
            messages.append(beat)
        elif kind=='skill':
            level=str(op.get('level'))
            skill=op.get('name')
            require(set(op)=={'op','level','name'} and skill in options(p).get(level,[]),'Unavailable skill')
            p['skills_unlocked'][level]=skill
            messages.append('Learned '+skill)
        elif kind=='open':
            box=p['lootbox_history'].get(str(op.get('level')))
            require(set(op)=={'op','level'} and box and not box['opened_by'],'Missing or already opened crate')
            for item in box['items']:
                name=item['name']
                require(name not in owned(inv) and name not in p['gear'],'Duplicate equipment')
                p['gear'][name]=copy.deepcopy(item)
                inv.setdefault('items',[]).append(name)
                messages.append('Stowed '+name)
            box['opened_by']=action
        elif kind in ('equip','stow'):
            slot=op.get('slot')
            require(slot in SLOTS and inv.get('owner',pc['id'])==pc['id'],'Invalid slot or owner')
            slots=inv.setdefault('equipped',{})
            require(isinstance(slots,dict),'Legacy equipment needs review')
            if slot=='chest' and 'body' in slots:
                require('chest' not in slots,'Conflicting chest slots')
                slots['chest']=slots.pop('body')
            if kind=='equip':
                item=op.get('item')
                require(set(op)=={'op','slot','item'} and item in owned(inv) and item not in slots.values(),
                        'Item missing, unusable or already worn')
                rule=equipment(p,item)
                require(rule and compatible(slot,rule[0]),'Wrong slot or unregistered equipment')
                require(not (two_handed(item) and slots.get('off')),
                        'Two-handed weapon needs both hands; stow the off-hand item first')
                require(not (slot=='off' and two_handed(slots.get('main'))),
                        'Main hand holds a two-handed weapon; stow it before dual wielding')
                slots[slot]=item
                messages.append('Equipped '+item)
            else:
                require(set(op)=={'op','slot'} and slot in slots,'Empty slot')
                messages.append('Stowed '+slots.pop(slot))
            p['equipment_log'].append(dict(action=action,**op))
        else:
            raise ValueError('Unsupported management operation')
    return messages

def duel(r,p,op,action):
    from world_sim import active
    pc,inv=r['character'],r['inventory']
    require(set(op)=={'op','foe','action','bonus','move','reaction'},'Declare all four combat choices')
    who=op['foe']
    require(isinstance(who,str) and who.strip(),'Missing opponent')
    candidates=[n for n in r['npcs'].get('records',[]) if n['id']==who]
    require(len(candidates)==1 and active(candidates[0]),'Missing or inactive opponent')
    npc=candidates[0]
    profile=npc.get('opposition',{})
    require(isinstance(profile,dict) and profile.get('location')==r['context_pack']['loc']
            and number(profile.get('rating'),1,200) and number(profile.get('vitality'),1,500)
            and number(profile.get('attack'),1,100) and profile.get('range') in ('near','far'),
            'Require an established encounter profile at this location')
    f=p['combat']
    foe=p['encounters'].setdefault(who,dict(hp=profile['vitality'],rounds=0,profile=copy.deepcopy(profile)))
    require(foe['profile']==profile and foe['hp']>0,'Opponent changed or already defeated')
    if not f:
        f=p['combat']=dict(foe=who,round=foe['rounds']+1,distance=profile['range'],
                           name=npc.get('public_name') if npc.get('public_name') and npc.get('identity_known') is not False
                           and npc.get('visibility','public') in ('public','player','observed')
                           and (npc.get('public_contact') or {}).get('identified') is not False
                           and not npc.get('private') and not npc.get('hidden') and npc.get('known') is not False
                           else 'Opponent')
    require(f['foe']==who and pc['alive'] and pc['vitality']>0,'Finish the active encounter')
    move,bonus,hit,react=[op[k] for k in ('move','bonus','action','reaction')]
    require(move in ('hold','close','withdraw','cover') and bonus in ('none','aim','evade')
            and react in ('none','dodge','parry') and hit in ('saber','blast','force','strike','guard','escape'),
            'Invalid combat choice')
    e=effects(p,inv)
    near=move=='close' or (move!='withdraw' and f['distance']=='near')
    require((hit not in ('saber','strike') or near) and (hit!='escape' or not near),'Out of range')
    require((hit!='saber' and react!='parry' or e.get('saber')) and (hit!='blast' or 'blaster' in e),
            'Equip the declared weapon first')
    require(hit!='force' or pc['force']>=10,'Insufficient Force')
    f['distance']='near' if near else 'far'
    initiative=stat(pc,'perception')+stat(pc,'agility') >= 2*profile['rating']
    turn=f['round']
    def die(label,sides):
        return draw(pc['id'],who,turn,label)%sides+1
    defense=e.get('armor',0)+(6 if move=='cover' else 0)+(5 if bonus=='evade' else 0)
    if hit=='guard': defense+=12
    if react=='dodge': defense+=stat(pc,'agility')//16
    incoming=max(0,profile['attack']+die('counter',6)-defense)
    if react=='parry': incoming//=2
    damage=cost=0
    if initiative or pc['vitality']>incoming:
        power=score(pc,e,'force' if hit=='force' else 'duel')
        if hit=='force':
            cost=10
            pc['force']-=cost
        if hit=='blast':power=stat(pc,'agility')+e.get('aim',0)
        accuracy=min(96,max(10,74+(power-profile['rating'])//2+(14 if bonus=='aim' else 0)))
        if hit not in ('guard','escape') and die('hit',100)<=accuracy:
            base={'strike':5+stat(pc,'strength')//12,'blast':10+e.get('blaster',0),
                  'force':12+power//10,'saber':14+e.get('saber',0)+stat(pc,'strength')//8}
            damage=min(foe['hp'],max(1,base[hit]+die('damage',8)-profile['rating']//20))
    foe['hp']-=damage
    foe['rounds']+=1
    if initiative and (not foe['hp'] or hit=='escape'): incoming=0
    taken=min(incoming,pc['vitality'])
    pc['vitality']-=taken
    pc['alive']=pc['vitality']>0
    status='defeated' if not pc['alive'] else 'won' if not foe['hp'] else 'escaped' if hit=='escape' else 'active'
    if status=='won':
        npc['status']='defeated'
        strength=(stat(pc,'combat_aptitude')+stat(pc,'reflexes'))//2
        gap=max(0,profile['rating']-strength)
        xp=250+5*profile['rating']+50*gap
        if profile['rating']>=2*max(1,strength):xp*=2
        award(r,p,action,'foe:'+who,min(10000,xp),'Opponent defeated')
    if status!='active': p['combat']=None
    else: f['round']+=1
    return dict(status=status,round=turn,first='player' if initiative else 'opponent',
                damage=damage,taken=taken,force_cost=cost,range=f['distance'])


def run(r,before,action,ops):
    """Resolve a single action plus independently verified quest and Gate transitions."""
    p=copy.deepcopy(before.get('progression') or seed(before))
    r['progression']=p
    require(isinstance(ops,list) and len(ops)<=10,'Invalid resolution list')
    pc=r['character']
    require(pc['id']==p['owner'],'Changing the active character requires a separate migration')
    if p['combat']:
        require(ops and isinstance(ops[0],dict),'Missing combat action')
        require(ops and ops[0].get('op')=='combat','Resolve the active duel before continuing')
    if ops:
        require(before['character']['alive'] and not before['context_pack'].get('pending_action'),
                'Resolve the outstanding action first')
    original=len(p['xp_history'])
    base_ap=p['ap_pool']
    result={}
    for i,op in enumerate(ops):
        require(isinstance(op,dict),'Invalid resolution')
        kind=op.get('op')
        if kind in ('combat','check'):
            require(i==0 and pc==before['character'] and r['inventory']==before['inventory'],
                    'Do not pre-edit the player or inventory for a resolved action')
            if kind=='combat':
                require(not before['gate_run'].get('active') and not r['gate_run'].get('active')
                        and r['context_pack']['loc']==before['context_pack']['loc']
                        and r['npcs']==before['npcs'],'Duel requires an established local encounter')
                result['combat']=duel(r,p,op,action)
                require(result['combat']['status']=='won' or len(ops)==1,'Unresolved duel cannot also claim completion')
            else:
                require(set(op)=={'op','domain','difficulty','objective'},'Unexpected check fields')
                domain,tier,key=op['domain'],op['difficulty'],op['objective']
                require(domain in CHECKS and tier in TIER and isinstance(key,str) and key.strip()==key and 0<len(key)<=120,
                        'Invalid check')
                required,xp=TIER[tier]
                cost=10 if domain=='force' else 0
                require(pc['force']>=cost,'Insufficient Force')
                require(not any(x['key']=='check:'+key for x in p['xp_history']),'Objective already resolved')
                pc['force']-=cost
                value=score(pc,effects(p,r['inventory']),domain)
                passed=value>=required
                p['checks'].append(dict(action=action,**op,success=passed,score=value))
                result['check']=dict(success=passed,domain=domain,force_cost=cost)
                require(passed or len(ops)==1,'A failed check cannot also claim completion')
                if passed:award(r,p,action,'check:'+key,xp,domain.title()+' victory')
        elif kind=='mission':
            require(set(op)=={'op','id'} and isinstance(op['id'],str) and op['id'].strip(),'Invalid mission')
            def lookup(records):
                rows=[x for x in records['missions']['records'] if x.get('id')==op['id']]
                require(len(rows)==1,'Unknown or ambiguous mission')
                return rows[0]
            old,new=lookup(before),lookup(r)
            require(old['status']=='active' and new['status']=='completed','Missing mission completion')
            amount={'main':3000,'faction':1500,'side':750}.get(old.get('kind'),750)
            award(r,p,action,'mission:'+op['id'],amount,'Mission completed')
        elif kind=='gate':
            a,b=before['gate_run'],r['gate_run']
            require(set(op)=={'op'} and a.get('active') and a['current_room']==a['rooms_total']
                    and a.get('rank') in GATE_XP and b.get('id')==a['id'] and b.get('active') is False
                    and b.get('status')=='cleared','Missing final-room Gate clearance')
            award(r,p,action,'gate:'+str(a['id']),GATE_XP[a['rank']],'Gate cleared')
        else:
            raise ValueError('Unknown progression operation')
    if ops:
        result.update(xp=sum(v['xp'] for v in p['xp_history'][original:]),
                      ap=p['ap_pool']-base_ap,level=p['level'])
        r['history']['events'][-1]['resolution']=result
    return result

