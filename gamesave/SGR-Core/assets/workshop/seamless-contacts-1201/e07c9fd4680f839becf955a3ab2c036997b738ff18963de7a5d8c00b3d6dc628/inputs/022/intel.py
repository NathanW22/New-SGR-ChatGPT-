"""SGR 1.13 · deterministic local investigations. No mutations outside a turn."""
from pathlib import Path
import copy
import json
import re
from campaign_save import require, digest

BANK = json.loads((Path(__file__).resolve().parents[1]/'assets/intel_cases.json').read_bytes())
PLACES = {
    'Corellia': ('Corellia','LOC034'),
    'Kaelor': ('Kaelor','LOC009','LOC026','Aegis Accord Prison'),
    'Coruscant': ('Coruscant', 'LOC001'),
    'Nar Shaddaa': ('Nar Shaddaa', 'LOC007'),
    'Mandalore': ('Mandalore', 'LOC006'),
    'Naboo': ('Naboo', 'LOC015'),
    'Kamino': ('Kamino', 'LOC014'),
    'Alderaan': ('Alderaan', 'LOC021'),
    'Kashyyyk': ('Kashyyyk', 'LOC020'),
    'Nal Hutta': ('Nal Hutta', 'LOC010'),
    'Raxus Prime': ('Raxus Prime', 'LOC030'),
    'Geonosis': ('Geonosis', 'LOC016'),
    'Jakku': ('Jakku', 'LOC022'),
    'Etti IV': ('Etti IV', 'LOC029'),
    'Tatooine': ('Tatooine', 'LOC002'),
    'Mos Eisley': ('Mos Eisley', 'LOC023'),
    'Mustafar': ('Mustafar', 'LOC003'),
    'Ilum': ('Ilum', 'LOC004'),
    'Dathomir': ('Dathomir', 'LOC005'),
    'Felucia': ('Felucia', 'LOC008'),
    'Centerpoint Station': ('Centerpoint Station', 'LOC013'),
    'Yavin 4': ('Yavin 4', 'LOC017'),
    'Hoth': ('Hoth', 'LOC018'),
    'Endor': ('Endor', 'LOC019'),
    'Outer Rim Fronts': ('Outer Rim Fronts', 'LOC025'),
    'Ahch-To': ('Ahch-To', 'LOC011'),
}
OWNER = 'investigate'
FIELD = 'investigations'
TAG = 'case-1130'
ROUTES = {
    'referred': ('evaluated', 'Attend the evaluator’s review', 12),
    'evaluated': ('warranted', 'Request a live-capture warrant under seal', 8),
    'warranted': ('tracked', 'Compare the dispatch log with the hunter’s sighting', 15),
    'tracked': ('cornered', 'Record a safe surrender offer with the hunter', 8),
    'cornered': ('taken', 'Witness the surrender and have a medic record the handoff', 12),
    'taken': ('remanded', 'Verify the live intake receipt from the Accord transport', 20),
    'remanded': ('closed', 'Reconcile the custody record and close the warrant', 5),
}
RESULT = {
    'referred':'The receiving clerk seals the exhibits. No arrest has been authorized.',
    'evaluated':'The evaluator separates the false entry from the officer who signed it. A referral alone cannot justify a warrant.',
    'warranted':'A signed warrant arrives. Its terms require live capture and an offer of surrender.',
    'tracked':'A hunter confirms the subject is still here. The sighting alone gives no one custody.',
    'cornered':'The hunter switches on the recorder and offers safe surrender. A pair of hands rises into view.',
    'taken':'The subject surrenders alive. The medic signs a condition report before the transport doors close.',
    'remanded':'Intake confirms a living prisoner and a complete custody log. The charge still awaits judgment.',
    'closed':'The warrant is closed. The evidence remains on file for trial.',
}
FOLLOW = ['Ask for the next public hearing date','Find out who tried to delay the file',
          'Check the local departure board','Look for witnesses who still need help',
          'Review the next appointment','Return to the previous assignment']


def local(zone, place):
    return zone == 'any' or any(place == z or place.startswith((z+' · ', z+' — '))
                                for z in PLACES[zone])


def cases(r):
    return r['intelligence'].get(FIELD, {})


def marks(r):
    return [m for m in r['missions'].get('records',[]) if isinstance(m,dict) and
            re.fullmatch(r'intel:[0-9a-f]{16}',str(m.get('id','')))]


def themes(r):
    place = r['context_pack']['loc']
    return [k for k,v in BANK['cases'].items() if local(v['zone'],place)
            and key_for(k,place) not in cases(r)]


def key_for(theme,place):
    return 'intel:'+digest([theme,place])[:16]


def generate(r, seed, theme=None):
    require(isinstance(seed,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',seed),'Use a short case seed')
    place = r['context_pack']['loc']
    options = themes(r)
    require(options and (theme is None or theme in options),'Unavailable case or wrong location')
    h = int(digest([TAG,place,seed]),16)
    preferred = [k for k in options if BANK['cases'][k]['zone']!='any'] or options
    theme = theme or preferred[h%len(preferred)]
    job = BANK['cases'][theme]
    n = int(digest([seed,place,theme]),16)
    return dict(recipe=TAG, seed=seed, theme=theme, id=key_for(theme,place), location=place,
                serial=f'{n%90+10}-{chr(65+n//100%26)}', gap=2+n//16%8,
                finding=['forgery','clock','forgery','clerical'][n%4],
                hunter=['AEGI013','AEGI014'][n//4%2], **job)


def fresh(job):
    return dict(id=job['id'], title=job['title'], location=job['location'], serial=job['serial'],
                status='active', stage='open', evidence={}, disputes=[], warrant=[], notes=[])


def row(book):
    v=book['public']
    return {k:v[k] for k in ['id','title','location','status']} | dict(kind='investigation')


def proof(v):
    e=v['evidence']
    # Copies share the same origin. A correction needs two genuinely independent records.
    return 'trace' in e and ('original' in e or {'recording','witness'}<=e.keys())


def actions(j,v):
    """Every fixed option has an explicit cost and is checked again under the save lock."""
    if v['status']!='active':
        return {}
    e=v['evidence']
    menu={}
    def add(code,label,minutes):
        menu[code]=(label,minutes)
    if v['stage']=='open':
        if 'witness' not in e:
            add('witness',f"Take a statement from the {j['witness']}",4)
        if 'recording' not in e:
            add('recording',f"Obtain a playback of the {j['record']}",2)
        if 'original' not in e:
            add('original',f"Sign out the original {j['record']} in person",11)
        if 'trace' not in e:
            add('trace',f"Read the independent {j['trace']}",7)
        if 'copy' not in e and 'recording' in e:
            add('copy','Seal a duplicate playback for the archive',2)
        if 'review' not in e and proof(v):
            add('review','Reconcile the timestamps against the shift bell',6)
        if 'review' in e:
            add('report','Submit a documented correction to the public docket',5)
            add('refer','Refer the exhibits to the Aegis Accord under seal',8)
        if 'original' in e and e['original']['holder']=='Player':
            add('return','Return the original against a signed receipt',3)
    else:
        target,label,time=ROUTES[v['stage']]
        if target=='warranted' and j['finding']!='forgery':
            add('clear','Have the evaluator withdraw the unsupported accusation',3)
        else:
            add(target,label,time)
    # Off-ramps pass control back to the ordinary narrator, including free text.
    add('pause','Set the case aside and return to the scene',0)
    return menu


def apply(j,v,code,turn):
    e=v['evidence']
    stamp=f"#{j['serial']}"
    before=f"{j['gap']} minutes before the bell"
    after=f"{j['gap']} minutes after the bell"
    def clue(key,source,medium,confidence,claim,holder='Player',parent=None):
        e[key]=dict(source=source, form=medium, reliability=confidence, claim=claim,
                    holder=holder, parent=parent, turn=turn,
                    custody=[dict(turn=turn,holder=holder)])
        return claim
    def transfer(key,holder):
        e[key]['holder']=holder
        e[key]['custody'].append(dict(turn=turn,holder=holder))
    if code=='witness':
        text=clue(code,j['witness'],'statement','unverified',
                  f"“I heard the bell first. The entry for {stamp} came later.”")
    elif code in ('recording','original'):
        original=code=='original'
        text=clue(code,j['record'],'original' if original else 'recording',
                  'authenticated object' if original else 'unverified playback',
                  f"The {j['record']} dates {j['entry']} {before}. The reference is {stamp}.")
        if original:
            text+=' The registrar signs the original into your care.'
        else:
            text+=' The playback captures the entry but carries no physical seal.'
    elif code=='trace':
        text=clue(code,j['trace'],'independent log','direct reading',
                  f"The {j['trace']} registers {stamp} {after}.")
    elif code=='copy':
        text=clue(code,j['record'],'duplicate','same source',e['recording']['claim'],
                  'Archive','recording')+' The archive has a duplicate. It adds no independent support.'
    elif code=='return':
        transfer('original','Registrar')
        text='The registrar countersigns the return. Your notes remain in the file.'
    elif code=='review':
        finding={
            'clock':f"The shift bell reset the {j['record']} clock. Both entries describe the same event. No one backdated it.",
            'clerical':f"The indexer attached the prior shift’s time to {stamp}. The second entry corrects the first.",
            'forgery':f"The clocks agree. The signing log shows the {j['subject']} deliberately backdated {stamp} after the bell."
        }[j['finding']]
        text=clue(code,'shift bell and signing log','reconciliation','cross-checked',finding)
    elif code=='pause':
        return 'The case stays open. Your evidence remains where you left it.'
    elif code=='report':
        text='The clerk posts the corrected timeline. '+e['review']['claim']
        v.update(status='completed',stage='reported')
    else:
        target={'refer':'referred','clear':'cleared'}.get(code,code)
        if code=='refer':
            for key in ('recording','original','trace','review','witness'):
                if key in e and e[key]['holder']=='Player':
                    transfer(key,'Accord registry')
        officer=BANK['officers'].get(target,'AEGI011')
        if officer=='assigned hunter':
            officer=j['hunter']
        v['stage']=target
        v['warrant'].append(dict(stage=target,turn=turn,officer=officer))
        text=(RESULT.get(target) or 'The evaluator returns the case. No warrant is issued.')
        if target in ('closed','cleared'):
            v['status']='completed'
    # Keep contradictions and their disposition even when later testimony settles them.
    v['disputes']=[dict(sources=[a,b],issue='Which side of the bell?',resolved_by='review' if 'review' in e else None)
                   for a in ('witness','trace') for b in ('recording','original') if a in e and b in e]
    v['notes'].append(dict(turn=turn,text=text))
    return text


def next_scene(j,v,text):
    if v['status']=='completed':
        return dict(prose=text,objective='Follow up on the outcome or resume your other work.',choices=FOLLOW)
    steps=actions(j,v)
    labels=[x[0] for x in steps.values()]
    extras=['Check whether a witness needs protection','Ask who stands to gain from a delay',
            'Examine the room for signs of a recent visitor','Follow a competing lead nearby',
            'Check the time left before the next meeting']
    rules={label:dict(resolver=OWNER,location=j['location'],mission_id=j['id'],minutes=minutes)
           for label,minutes in steps.values()}
    goal=(f"Establish the order of events for {j['entry']}." if v['stage']=='open'
          else 'Follow the referral without assuming guilt.')
    return dict(prose=text,objective=goal,choices=(labels+extras)[:6],
                action_rules={k:rules[k] for k in labels[:6]})


def advance(r, request, turn):
    """Pure simulation against a snapshot. A draft never creates records on disk."""
    ledger=copy.deepcopy(cases(r))
    op=request['op']
    place=r['context_pack']['loc']
    if op=='open':
        j=generate(r,request['seed'],request['theme'])
        key=j['id']
        book=ledger[key]=dict(job=j, public=fresh(j), log=[])
        text=j['hook']+f" The disputed file is #{j['serial']}."
    else:
        key=request['id']
        require(key in ledger,'Unknown case')
        book=ledger[key]
        j=book['job']
        require(place==j['location'] and book['public']['status']=='active','Case is closed or elsewhere')
        if op=='resume':
            text='You reopen the file. '+(book['public']['notes'] or [dict(text=j['hook'])])[-1]['text']
        else:
            require(op in actions(j,book['public']),'Lead unavailable')
            text=apply(j,book['public'],op,turn)
    book['log'].append(dict(op=op,turn=turn))
    scene=next_scene(j,book['public'],text)
    if op=='pause':
        scene=dict(prose=text,objective='Resume your other work.',choices=FOLLOW)
    return ledger, row(book), scene


def validate(r):
    ledger=cases(r)
    require(isinstance(ledger,dict),'Invalid case ledger')
    expected=[]
    logged=[]
    for key,book in ledger.items():
        j=book['job']
        base=dict(context_pack=dict(loc=j['location']),intelligence={})
        require(j==generate(base,j['seed'],j['theme']) and j['id']==key,'Invalid case recipe')
        current=fresh(j)
        last=-1
        require(book['log'] and book['log'][0]['op']=='open','Missing intake')
        for i,step in enumerate(book['log']):
            op,turn=step['op'],step['turn']
            require(type(turn) is int and last<turn<=r['clock_state']['turn'],'Invalid case chronology')
            last=turn
            logged.append((turn,key,op))
            if i:
                require(current['status']=='active' and (op=='resume' or op in actions(j,current)),
                        'Invalid investigation transition')
                if op!='resume':
                    apply(j,current,op,turn)
        require(current==book['public'],'Evidence, warrant or custody mismatch')
        expected.append(row(book))
    history=[(e.get('turn'),e['case_entry'].get('id'),e['case_entry'].get('op'))
             for e in r['history']['events'] if isinstance(e,dict) and isinstance(e.get('case_entry'),dict)]
    require(history==sorted(logged),'Case history differs from the turn ledger')
    require(sorted(marks(r),key=lambda m:m['id'])==sorted(expected,key=lambda m:m['id']),
            'Investigation and mission disagree')


def view(r):
    intel=r['intelligence']
    return dict(custody=intel.get('evidence_custody'), observed=[s for s in intel.get('observed',[]) if isinstance(s,str)],
                unanswered=[s for s in intel.get('unresolved',[]) if isinstance(s,str)],
                cases=[copy.deepcopy(b['public']) for _,b in sorted(cases(r).items())])


def attach(snapshot,proposal,request):
    r=snapshot['records']
    _,_,scene=advance(r,request,r['clock_state']['turn']+1)
    return dict(proposal,outcome=dict(scene=scene,investigation=request))


def draft(snapshot,seed,theme=None):
    from decision import choose
    r=snapshot['records']
    if seed.startswith('intel:'):
        require(theme is None and seed in cases(r),'Unknown case')
        job=cases(r)[seed]['job']
        request=dict(op='resume',id=seed)
        label='Reopen the file · '+job['title']
    else:
        job=generate(r,seed,theme)
        request=dict(op='open',seed=seed,theme=job['theme'])
        label='Take the local lead · '+job['title']
    proposal=choose(snapshot,7,label)
    require(proposal['decision']['resolver']=='story','Finish the existing encounter first')
    return attach(snapshot,proposal,request)


def mapped(snapshot,p):
    r=snapshot['records']
    decision=p['decision']
    label=decision['label'].strip()
    def norm(s):
        return ' '.join(s.lower().split()).rstrip('.!?')
    rule=next((rule for k,rule in r['context_pack'].get('action_rules',{}).items() if norm(k)==norm(label)),{})
    key=rule.get('mission_id')
    require(key in cases(r),'No active case for this option')
    book=cases(r)[key]
    for op,(name,minutes) in actions(book['job'],book['public']).items():
        if norm(name)==norm(label) and decision['minutes']==minutes and decision['credits']==0:
            return attach(snapshot,p,dict(op=op,id=key))
    raise ValueError('That lead is no longer available')


def resolve(snapshot, proposal, changes):
    r=snapshot['records']
    req=proposal['outcome']['investigation']
    require(isinstance(req,dict),'Invalid lead')
    op=req.get('op')
    if op in ('open','resume'):
        expected=draft(snapshot,req.get('seed','') if op=='open' else req.get('id',''),req.get('theme'))
        require(digest(expected)==digest(proposal),'Use the generated case proposal')
    else:
        require(proposal['decision']['resolver']==OWNER,'Select a real case action')
    ledger,mission,scene=advance(r,req,changes['clock_state']['turn'])
    require(scene==proposal['outcome']['scene'],'Changed case result')
    changes['intelligence']=dict(r['intelligence'],investigations=ledger)
    missions=copy.deepcopy(r['missions'])
    rows=missions['records']
    if op=='open':
        require(not any(m.get('id')==mission['id'] for m in rows),'Duplicate mission')
        rows.append(mission)
    else:
        rows[rows.index(next(m for m in rows if m.get('id')==mission['id']))]=mission
    changes['missions']=missions
    changes['history']['events'][-1]['case_entry']=dict(id=mission['id'],op=op)
    return [dict(op='mission',id=mission['id'])] if mission['status']=='completed' else []
