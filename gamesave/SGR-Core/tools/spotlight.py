"""Local scene preparation. Never forward host notes as dialogue or player knowledge."""
import json
import subprocess
from campaign_save import require
from consequences import cues
from journeys import outlook
from local_host import command
from social import perspective
from social_life import shift
from world_sim import active, minute


def text(value):
    return value.strip() if isinstance(value,str) and 0<len(value.strip())<=240 else None


def notes(r,ids):
    """Index affected participants only. No traversal to unrelated acquaintances."""
    s=r['social']
    c=r['clock_state']
    pc=r['character']['id']
    now=minute(c) if c.get('local_time') else None
    people={n['id']:n for n in r['npcs']['records'] if n['id'] in ids}
    require(len(people)==len(ids),'Use existing distinct NPC IDs')
    out={}
    valid=set()
    trait_bank=None
    for who in ids:
        n=people[who]
        if not active(n) or n.get('available') is False:
            out[who]=dict(status='unavailable')
            continue
        card=n.get('public_contact') or {}
        if (n.get('identity_known') is False or card.get('identified') is False or
                not (n.get('name') or n.get('public_name') or card.get('name'))):
            out[who]=dict(status='unidentified')
            continue
        valid.add(who)
        d=n.get('dossier') or {}
        actor=perspective(s,who)
        role=(d.get('Progression') or {}).get('class')
        goal=text(actor['objective']) or text((d.get('Psychology') or {}).get('ambition'))
        from encounters import recall
        brief=dict(intent=actor['goal'])
        encounter=recall(r,who)
        if encounter:
            away=encounter.get('changesWhileAway')
            if away and 'accolades' in away:
                away['accolades']=away['accolades'][-2:]
            brief['encounter']=encounter
        from impressions import view as impression
        from pursuits import hook
        lead=hook(r,who)
        returning=bool(lead and lead['status']=='met')
        belief=impression(s,who)
        if belief:
            brief['impression']=dict(belief)
            if returning and r.get('world_sim',{}).get('journeys',{}).get(who):
                if trait_bank is None:
                    from trait_lab import read as read_traits
                    trait_bank=read_traits()
                cue=trait_bank.spotlight(r,who,belief)
                if cue:
                    brief['earnedApproach']=cue
            previous=encounter.get('beforeEntry') if encounter else None
            if previous:
                brief['impression']['newSinceMeeting']=belief['evidence']['learned']>previous['turn']
        if returning:
            brief['reunionLead']=lead
        if goal:
            brief['longTermAim']=goal
        if text(role):
            brief['profession']=role
        if now is not None:
            activity=shift(n,now).get('activity')
            if activity:
                brief['scheduleOnly']=activity
        voice=text((d.get('Appearance') or {}).get('voice'))
        if voice:
            brief['voice']=voice
        journey=outlook(r,who)
        if journey:
            brief['pursuit']={k:journey[k] for k in ('project','completed_projects','accolades','plan')}
            brief['pursuit']['accolades']=journey['accolades'][-2:]
        impacts=cues(s,who)
        if impacts:
            brief['reaction']=impacts[-1]
        ties=[text(p['terms']) for p in actor['open'] if {p['by'],p['to']} & ({pc}|set(ids)-{who})]
        if any(ties):
            brief['commitments']=[t for t in ties if t][:2]
        brief['recalls']=[dict(basis=m['basis'],account=text(m['text'])) for m in actor['memories']
                          if text(m['text'])][:2]
        out[who]=brief
    shared=[]
    for key,e in s['events'].items():
        present=valid.intersection(e.get('witnesses',[]))
        if len(present)<2 or e.get('kind') not in ('observe','promise','resolve') or not text(e.get('text')):
            continue
        shared.append((e['turn'],key,dict(participants=sorted(present),account=e['text'],
                       knownToPlayer=pc in e['witnesses'] and e.get('shared',False))))
    from ambitions import connections
    links=list(connections(r.get('world_sim',{'threads':{}}),valid,s))
    for who in sorted(valid):
        known=(people[who].get('public_contact') or {}).get('connections',[])
        for other in sorted(valid.intersection(known)-{who}):
            links.append(dict(source=who,contact=other,basis='saved contact'))
    for job in r.get('world_sim',{}).get('threads',{}).values():
        if (job['kind']=='job' and job['status']=='completed' and
                {job['payer'],job['worker']}<=valid):
            link=dict(source=job['payer'],contact=job['worker'],basis='completed work')
            if link not in links:
                links.append(link)
    return dict(actors=out,links=links[:8],sharedMoments=[x[-1] for x in sorted(shared)[-3:]])


def focus(root,snap,args):
    host=args[:1]==['--host']
    args=args[1:] if host else args
    require(1<=len(args)<=7 and args[0].strip(),'Use spotlight [--host] "player action" [up to six NPC IDs]')
    r=snap['records']
    ctx=r['context_pack']
    present=ctx.get('scene_cast',[]) if ctx.get('cast_turn')==ctx['turn'] else []
    ids=list(dict.fromkeys([*args[1:],*present]))[:6]
    require(set(ids)<={n['id'] for n in r['npcs']['records']},'Register the NPC before scene entry')
    output=json.loads(subprocess.check_output(command('brief')+[str(root),'--story',*args]))
    require(output['checkpoint']==snap['sha256'],'Refresh scene after checkpoint change')
    from public_events import view
    nearby=[item['cue'] for item in view(r)]
    if nearby:
        output['nearby']=nearby[:2]
    if host:
        output['hostOnly']=notes(r,ids)
        from pursuits import opportunities
        windows=opportunities(r)
        if windows:
            output['hostOnly']['openings']=windows
    return output
