"""Select a player intent. Expand a reviewed outcome inside the campaign lock."""
import copy
import json
import subprocess

from campaign_save import digest, require
from local_host import command
from world_sim import minute


def plan(snapshot, *, host=False, text=None):
    payload = json.dumps(dict(snapshot=snapshot, writeIn=text), ensure_ascii=False).encode()
    raw = subprocess.check_output(command('decision') + (['--host'] if host else []), input=payload)
    result = json.loads(raw)
    require(result['checkpoint'] == snapshot['sha256'], 'Stale action plan')
    return result


def choose(snapshot, slot, text=None):
    require(type(slot) is int and 1 <= slot <= 7, 'Choose 1 through 7')
    if slot == 7:
        require(isinstance(text, str) and text.strip(), 'Write an action for slot 7')
    else:
        require(text is None, 'Use slot 7 for a custom action')
    current = plan(snapshot, text=text)
    require(current['custom_input'], 'Character cannot act')
    if slot == 7:
        selection = current.get('writeIn')
    else:
        selection = next(iter(current['options'][slot-1:slot]), None)
    require(selection is not None, 'Action unavailable. Review the current scene.')
    intent = dict(slot=slot, **selection)
    checkpoint = snapshot['sha256']
    proposal = dict(expected_revision=snapshot['revision'], checkpoint=checkpoint,
                action_id='decision-'+digest([checkpoint, intent]), decision=intent)
    if intent['resolver']=='region':
        from regions import mapped
        return mapped(snapshot,proposal)
    if intent['resolver']=='investigate':
        from intel import mapped
        return mapped(snapshot,proposal)
    return proposal


def narration(scene):
    require(isinstance(scene, dict) and {'prose','objective','choices'} <= set(scene)
            and set(scene) <= {'prose','objective','choices','action_rules','action_requirements','scene_cast','scene_spoke'},
            'Supply scene prose, objective and choices')
    choices = scene['choices']
    require(isinstance(choices, list) and len(choices) >= 6 and
            all(isinstance(v,str) and v.strip() for v in [scene['prose'],scene['objective'],*choices]) and
            len({' '.join(v.split()).casefold().rstrip('.!?') for v in choices}) == len(choices),
            'Supply six distinct next actions and optional substitutes')
    for key in ('action_rules','action_requirements'):
        values = scene.get(key,{})
        require(isinstance(values,dict) and values.keys() <= set(choices), 'Use exact next scene labels')
        if key == 'action_rules':
            require(all(isinstance(v,dict) for v in values.values()), 'Malformed action rule')
        else:
            require(all(isinstance(v,list) and all(isinstance(x,str) and x.strip() for x in v)
                        for v in values.values()), 'Malformed gear list')


def prepare(snapshot, proposal):
    """No caller-supplied record replacements or edits to the reviewed price."""
    intent = proposal['decision']
    require(isinstance(intent,dict), 'Missing decision')
    slot = intent.get('slot')
    expected = choose(snapshot,slot,intent.get('label') if slot == 7 else None)
    require(set(proposal) == set(expected) | {'outcome'} and
            digest({k:proposal[k] for k in expected}) == digest(expected),
            'Regenerate the decision from the current checkpoint')
    owner = intent['resolver']
    require(owner != 'relay', 'Use relay --request with decision.relay and review before confirming')
    require(owner not in ('inspect','pending','gate','review'), 'Review the outstanding decision with its host')
    outcome = proposal['outcome']
    if owner=='region' or isinstance(outcome,dict) and 'region' in outcome:
        require(owner in ('story','region') and set(outcome)=={'scene','region'},'Separate the relief operation')
        from regions import prepare as relief
        return relief(snapshot,proposal)
    case_action = isinstance(outcome,dict) and 'investigation' in outcome
    if owner=='investigate':
        require(case_action,'Required investigation outcome missing')
    if case_action:
        require(owner in ('story','investigate') and set(outcome)=={'scene','investigation'},
                'Resolve a case separately')
    allowed = {'investigation','scene','progression_updates','world_updates','social_updates','faction_exchange','appearance_updates'}
    require(isinstance(outcome,dict) and set(outcome) <= allowed, 'Use only reviewed outcome fields')
    scene = outcome.get('scene')
    narration(scene)
    result = {k:expected[k] for k in ('action_id','checkpoint','expected_revision')}
    if owner == 'flight':
        require(set(outcome) == {'scene'}, 'Settle a flight separately')
        return dict(**result,flight=intent['flight'],scene=scene)
    ops = outcome.get('progression_updates',[])
    if owner in ('combat','check'):
        require(isinstance(ops,list) and ops and isinstance(ops[0],dict) and ops[0].get('op') == owner,
                'Supply the matching progression operation')
    if owner == 'combat' and 'maneuver' in intent:
        require(all(ops[0].get(k)==v for k,v in intent['maneuver'].items()), 'Review the chosen maneuver')
    if owner == 'faction':
        require('faction_exchange' in outcome, 'Supply verified exchange terms')
    if owner == 'social':
        require(outcome.get('social_updates'), 'Supply a witnessed social operation')
    result.update({k:v for k,v in outcome.items() if k not in ('scene','investigation')})
    changes = {k:copy.deepcopy(snapshot['records'][k])
               for k in ('clock_state','context_pack','character','history')}
    clock, context = changes['clock_state'], changes['context_pack']
    clock['turn'] += 1
    elapse(clock,intent['minutes'])
    changes['character']['credits'] -= intent['credits']
    for key in ('action_rules','action_requirements'):
        context.pop(key,None)
    context.update({k:v for k,v in clock.items() if k in ('day','turn','local_time','o66')})
    context.pop('scene_spoke',None)
    require('scene_spoke' not in scene or 'scene_cast' in scene, 'Direct exchange needs a present participant')
    context.update(scene,prose_turn=clock['turn'])
    if 'scene_cast' in scene:
        cast=scene['scene_cast']
        from world_sim import active
        require(isinstance(cast,list) and all(isinstance(k,str) for k in cast)
                and len(cast)==len(set(cast)) and set(cast)<={p['id'] for p in snapshot['records']['npcs']['records'] if active(p)},
                'Use distinct, existing participants')
        context['cast_turn']=clock['turn']
    changes['history']['events'].append(dict(action_id=result['action_id'],action=intent['label'],
        turn=clock['turn'],day=clock['day'],time=clock.get('local_time'),event=scene['prose'],
        minutes=intent['minutes'],credits_spent=intent['credits']))
    if case_action:
        from intel import resolve
        result['progression_updates']=resolve(snapshot,proposal,changes)
    return dict(**result,records=changes)


def elapse(clock,minutes):
    if minutes:
        day, at = divmod(minute(clock)+minutes,1440)
        if type(clock.get('o66')) is int and clock['o66']>0:
            clock['o66'] -= day-clock['day']
            require(clock['o66']>0,'Resolve the campaign deadline first')
        clock.update(day=day,local_time=f'{at//60:02d}:{at%60:02d}')
