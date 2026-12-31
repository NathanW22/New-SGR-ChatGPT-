"""Build Last Light from actual turn previews. No player save is opened."""
import json
from pathlib import Path
import tempfile
from campaign_save import atomic, commit, envelope, load
from demo_campaign import create
from flight import inspect, seed

ROOT=Path(__file__).resolve().parents[1]
SHIP='Modified light freighter'
PORT='Nar Shaddaa · Lift Nine'
CREW={'pilot':('Ena Vos',120),'engineer':('Tarr Leth',90),'navigator':('Orr Vale',110)}
ARRIVAL=['Ask for the receiving officer','Check the seal on the case','Request a berth under cover',
         'Find the sender of the warning','Inspect the engine room','Stay aboard and watch the dock']


def setup(root,team=True):
    create(root)
    r=load(root)['records']
    r['character']['credits']=6000
    r['inventory']['assets']=[SHIP]
    r['context_pack'].update(loc=PORT,flight_board=dict(ship=SHIP,port=PORT,
                              routes={'Kamino':'region','Kashyyyk':'region'}))
    for role,(name,pay) in CREW.items():
        r['npcs']['records'].append(dict(id='deck-'+role,name=name,public_name=name,
           location=PORT,age=32,credits=0,crew_offer=dict(accepted=True,roles=[role],pay=pay)))
    from social import seed as social
    r['social']=social(r)
    r['world_sim']['threads']={}
    r['flight']=seed(r)
    atomic(root/'campaign_state.json',envelope(r,0,{}))
    if team:
        for role in CREW:
            submit(root,dict(op='hire',npc='deck-'+role,role=role))
    return load(root)


def plan(snapshot,op):
    return dict(checkpoint=snapshot['sha256'],expected_revision=snapshot['revision'],
                action_id='deck-'+str(snapshot['revision']+1),flight=op,
                scene=dict(prose='The panel flickers back to life.',objective='Deliver the sealed case.',choices=ARRIVAL))


def submit(root,op,preview=False):
    return commit(root,plan(load(root),op),preview=preview)


def state(snap):
    r=snap['records']
    clock=r['clock_state']
    return dict(**inspect(r),day=clock['day'],time=clock['local_time'],credits=r['character']['credits'],
                story=r['context_pack']['prose'],location=r['context_pack']['loc'])


def build():
    scenarios=[]
    with tempfile.TemporaryDirectory() as temp:
        for team in [True,False]:
            launch=state(setup(Path(temp)/str(team),team))
            paths=[]
            for i,route in enumerate(launch['routes']):
                root=Path(temp)/(str(team)+str(i))
                setup(root,team)
                op=dict(op='depart',lane=route['lane'],to=route['to'])
                after=state(submit(root,op))
                decisions=[]
                for choice,price in after.get('responses',{}).items():
                    end=state(submit(root,dict(op='respond',choice=choice),True))
                    decisions.append(dict(**price,after=end))
                paths.append(dict(**route,after=after,decisions=decisions))
            scenarios.append(dict(start=launch,paths=paths))
    base=(ROOT/'tools/preview/ninth-berth.html').read_text()
    template=(ROOT/'tools/preview/flight-deck.html').read_text()
    css=base.split('<style>')[1].split('</style>')[0]
    data=json.dumps(scenarios,ensure_ascii=False).replace('<',r'\u003c')
    (ROOT/'docs/SGR-Flight-Deck.html').write_text(template.replace('/*STYLE*/',css).replace('/*DATA*/',data))


if __name__=='__main__':
    build()

# SGR ASSET SKILL 1
# flight-deck-1161@41b0d008ba67e278b6543a9ac7c7eb95b54ae3e40ad6554037e7c4a5f9d4c726
# Output SHA-256 d352bd34ad9956dbcaba4bf4361e2017af97536f0cb3728cb3fa193e283604b5
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/flight_deck.py to assemble both crews, six routes and every interception branch from isolated previews.
# Use ninth-berth-1161@de2f2555cfba0b3905d9746a6fad187e5347e88830d56e71344fa0874e6b0969 [layout] Reuse the offline deck layout.
# Use field-trial-1161@974ebbc1fdce0ac097b171124c189e48cebe9d5187532d232a6a27cce24a7774 [mechanics] Preview each decision on isolated state.
# Provides [mechanics] Verified voyage quotes, incidents and settlements.
# Provides [story] Last Light delivery exercise.
# See stamp.json for settings, input order and exact source hashes.
