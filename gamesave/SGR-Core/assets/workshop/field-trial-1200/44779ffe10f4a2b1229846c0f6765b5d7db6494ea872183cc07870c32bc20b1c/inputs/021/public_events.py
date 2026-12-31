"""Local public incidents. Publish only witnessed cues, never future branches."""
import copy
from pathlib import Path
import re

from campaign_save import digest, read, require
from world_sim import minute

BANK = Path(__file__).resolve().parents[1]/'assets/public_events.json'
TEXT = ('sign','active','aftermath','option','result')
TIMES = ('warning','duration','trace','minutes')


def index(data):
    require(data.get('schema')=='public_event.v1' and isinstance(data.get('rows'),list)
            and data['rows'], 'Invalid public event catalogue')
    rows = {}
    for r in data['rows']:
        require(isinstance(r,dict) and set(r)=={'id','site','item',*TEXT,*TIMES}
                and re.fullmatch('PE[0-9]{3}',str(r['id'])) and r['id'] not in rows
                and r['site'] in ('market','alley','transit','freight')
                and all(type(r[k]) is int and 0<r[k]<=1440 for k in TIMES)
                and r['minutes']<=r['duration']
                and all(isinstance(r[k],str) and 0<len(r[k].strip())<=320 for k in TEXT)
                and (r['item'] is None or isinstance(r['item'],str) and r['item'].strip()),
                'Invalid public event template')
        rows[r['id']] = r
    return rows


TABLE = index(read(BANK))


def schedule(r, site, action):
    # One confirmed public setting per turn. Pin text and timing for future upgrades.
    world = r['world_sim']
    loc = r['context_pack']['loc']
    at = world['cursor']
    choices = sorted(k for k,v in TABLE.items() if v['site']==site)
    require(choices and not blocked(r), 'Public setting unavailable')
    book = world.setdefault('incidents', {})
    require(not any(e['location']==loc and (e['phase']!='closed' or
                    e['created']//1440==at//1440) for e in book.values()),
            'Incident already scheduled at this site')
    key = digest([r['character']['id'],loc,at//1440,site])
    row = TABLE[choices[int(key[:8],16)%len(choices)]]
    start = at + int(key[8:16],16)%row['warning']
    book[key] = dict(location=loc, created=at, start=start, template=copy.deepcopy(row),
                     phase='pending', origin=action)
    return key


def blocked(r):
    return (not r['character']['alive'] or r['context_pack'].get('pending_action') is not None
            or r['gate_run']['active'] or r.get('progression',{}).get('combat') is not None)


def boundaries(e):
    t = e['template']
    start = e['start']+e.get('pause',0)
    active = start+t['warning']
    finish = active+t['duration']
    end = e['finish']+e.get('pause',0)-e['paused_at_finish'] if 'finish' in e else finish
    return [('sign',start), ('active',active),
            ('result' if 'helped' in e else 'aftermath',end),
            ('closed',end+t['trace'])]


def phase(e, now):
    return next((k for k,at in reversed(boundaries(e)) if at<=now),'pending')


def view(r):
    from progression import owned
    if blocked(r):
        return []
    w = r.get('world_sim',{})
    items = []
    for key,e in sorted(w.get('incidents',{}).items()):
        if e['location']!=r['context_pack']['loc'] or e['phase'] in ('pending','closed'):
            continue
        t = e['template']
        public = dict(cue=t[e['phase']])
        if e['phase']=='active' and w['cursor']+t['minutes']<=boundaries(e)[2][1]:
            if t['item'] is None or t['item'] in owned(r['inventory']):
                public.update(response=t['option'], minutes=t['minutes'], handle=key)
        items.append(public)
    return items


def advance(r, old, action, seeds, response):
    w = r['world_sim']
    now = w['cursor']
    if old['clock_state'].get('local_time'):
        start = minute(old['clock_state'])
        gap = start-old.get('world_sim',{}).get('cursor',start)
        if gap:
            for e in w.get('incidents',{}).values():
                if e['phase']!='closed':
                    e['pause'] = e.get('pause',0)+gap
    require(isinstance(seeds,list) and len(seeds)<=1, 'Choose at most one public setting')
    for site in seeds:
        schedule(r,site,action)
    pending = []
    for k,e in w.get('incidents',{}).items():
        if e['phase']=='closed':
            continue
        if k==response:
            e.update(helped=action,finish=now,paused_at_finish=e.get('pause',0))
        order = ['pending','sign','active','aftermath','result','closed']
        for step,at in boundaries(e):
            if at<=now and order.index(step)>order.index(e['phase']):
                pending.append((at,k,step))
        e['phase']=phase(e,now)
    for at,k,step in sorted(pending):
        w['events'].append(dict(kind='incident',id=k,minute=at,result=step,action=action))
    w.pop('localEvents',None)
    cues = [v['cue'] for v in view(r)]
    if cues:
        w['localEvents']=dict(minute=now,site=r['context_pack']['loc'],cues=cues)


def draft(snapshot, key):
    offer = next((q for q in view(snapshot['records']) if q.get('handle')==key and key),None)
    require(offer is not None,'No available public response')
    return dict(intervene=key,expected_revision=snapshot['revision'],checkpoint=snapshot['sha256'],
                action_id='incident-'+digest([snapshot['sha256'],key]),quote=offer)


def prepare(snapshot, p):
    from decision import elapse
    key = p['intervene']
    require(digest(p)==digest(draft(snapshot,key)),'Public response changed since preview')
    r = snapshot['records']
    changes = {k:copy.deepcopy(r[k]) for k in ('history','clock_state','context_pack')}
    ctx = changes['context_pack']
    clock = changes['clock_state']
    elapse(clock,p['quote']['minutes'])
    clock['turn']+=1
    message = r['world_sim']['incidents'][key]['template']['result']
    ctx.update({k:clock[k] for k in ('day','local_time','turn','o66') if k in clock})
    ctx.update(prose=message,prose_turn=clock['turn'])
    changes['history']['events'].append(dict(action_id=p['action_id'],event=message,
        action=p['quote']['response'],minutes=p['quote']['minutes'],turn=clock['turn'],
        day=clock['day'],time=clock['local_time']))
    return dict(records=changes,action_id=p['action_id'],incident_response=key)


def validate(r):
    w = r['world_sim']
    for k,e in w.get('incidents',{}).items():
        t = e['template']
        index({'schema':'public_event.v1','rows':[t]})
        require(k==digest([r['character']['id'],e['location'],e['created']//1440,t['site']])
                and e['created']<=e['start']<e['created']+t['warning']
                and e['phase']==phase(e,w['cursor'])
                and ('finish' in e)==('helped' in e), 'Invalid public event history')
        if 'finish' in e:
            opening = e['start']+e['paused_at_finish']+t['warning']
            require(opening+t['minutes']<=e['finish']<=opening+t['duration']
                    and e['finish']<=w['cursor'], 'Invalid public response time')
    if 'localEvents' in w:
        require(w['localEvents']==dict(minute=w['cursor'],site=r['context_pack']['loc'],
                cues=[q['cue'] for q in view(r)]), 'Stale public event cues')



def demo(site='freight'):
    """Two disposable runs. No pending operation, equipment or flag enters the real save."""
    from tempfile import TemporaryDirectory
    from campaign_save import load, commit
    from demo_campaign import create
    from ninth_berth import proposal
    from decision import elapse
    with TemporaryDirectory() as tmp:
        root = Path(tmp)/'demo'
        create(root)
        intro = proposal(load(root),'visit','The shift changes.')
        intro['records']['context_pack']['loc']='Port concourse'
        intro['world_updates']={'incidents':[site]}
        start = commit(root,intro)
        event, = start['records']['world_sim']['incidents'].values()

        def visit(s, at, name):
            move = proposal(s,name,'The concourse clock ticks over.')
            elapsed = at-minute(s['records']['clock_state'])
            for key in ('clock_state','context_pack'):
                elapse(move['records'][key],elapsed)
            return commit(root,move,preview=True)

        active = visit(start,boundaries(event)[1][1],'arrive')
        late = visit(start,boundaries(event)[2][1],'pass')
        offer, = view(active['records'])
        move = proposal(start,'arrive','The concourse clock ticks over.')
        for key in ('clock_state','context_pack'):
            elapse(move['records'][key],boundaries(event)[1][1]-event['created'])
        require(commit(root,move)==active,'Public response changed since preview')
        helped = commit(root,draft(active,offer['handle']))
        return dict(exercise=site, arrival=offer['cue'], choice=offer['response'],
                    minutes=offer['minutes'], assisted=view(helped['records'])[0]['cue'],
                    unattended=view(late['records'])[0]['cue'])
