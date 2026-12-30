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
# flight-deck-191@640316d48d6ed3f8f9c7a3576c5e1a47039d21106313b1bc222dd717e1f514ca
# Output SHA-256 91015a8ac9cc81f616106e2d3a17ac178bda49f70bb6240246c6390e27e71c12
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/flight_deck.py to assemble both crews, six routes and every interception branch from isolated previews.
# Use ninth-berth-191@a70ccba5f4857ff3d035514b3ef70c3800ac157ed568e7a24998ce72a958b7b3 [layout] Reuse the offline deck layout.
# Use field-trial-191@6baf3ba39a3e654e3a32307bc61d86c39d9a070e133499eee0e09791197ba95a [mechanics] Preview each decision on isolated state.
# Provides [mechanics] Verified voyage quotes, incidents and settlements.
# Provides [story] Last Light delivery exercise.
# See stamp.json for settings, input order and exact source hashes.
