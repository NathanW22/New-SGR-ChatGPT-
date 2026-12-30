"""Create a separate playable test campaign. Never initialize over a save."""
from pathlib import Path
import sys
from campaign_save import atomic, initialize
from ui_edit import init


def create(root):
    root.mkdir(parents=True,exist_ok=False)
    time={'day':1,'turn':0,'local_time':'23:57','o66':100}
    prose=('The freight lift stops one deck below the customs floor. A voice on the emergency line reads out the serial number of a crate beside your boot. “I need you to check the seal.”\n\n'
           'Through the wire mesh you can see both ends of the lift cable. Someone has cut the upper one. The car is still rising.\n\n'
           'The crate gives three soft knocks. On the other end of the line, the dispatcher whispers, “That was supposed to be empty.”')
    options=['Ask who sealed the crate before it left the quay',
             'Signal back with three knocks and wait for an answer',
             'Inspect the underside of the car through the mesh',
             'Check the emergency brake for a manual release',
             'Read the cargo label into the emergency recorder',
             'Ask the dispatcher to clear the customs floor']
    records={
        'character':{'id':'pilot','name':'Tala Verin','age':32,'species':'Human',
                     'character_class':'Freight pilot','alive':True,'force':12,'max_force':12,
                     'vitality':100,'max_vitality':100,'credits':140},
        'inventory':{'owner':'pilot','items':['Repair kit','Comlink','Flight jacket'],'equipped':{'body':'Flight jacket'}},
        'missions':{'records':[{'id':'lift','status':'active','objective':'Find out what is lifting the car.'}]},
        'npcs':{'records':[{'id':'dispatcher','name':'Rin','public_name':'Rin','public_role':'Dispatcher','age':37}]},
        'intelligence':{'observed':['The upper lift cable is severed.','Three knocks came from a sealed crate.']},
        'history':{'events':[{'event':prose,'time':'23:57'}]},
        'clock_state':time,'gate_run':{'active':False},
        'context_pack':{**time,'character':'pilot','loc':'Nar Shaddaa — Customs lift 6',
                        'chapter':'Night Freight','prose':prose,'prose_turn':0,'objective':'Identify what is lifting the car.',
                        'pending_action':None,'choices':options,'gate':{'active':False}},
        'save_metadata':{'format':'SGR folder campaign','origin':'Night Freight demo','menu_policy':'Read only'},
        'pending_save_flush':[]}
    for name,obj in records.items():
        atomic(root/(name+'.json'),obj)
    initialize(root,{'register':[
        {'id':'customs','kind':'operation','location':records['context_pack']['loc'],
         'interval':3,'faction':'Customs detail','stages':[
           'The landing display switches from ARRIVALS to MAINTENANCE.',
           'Someone has sealed the public exit with a customs override.',
           'The emergency line goes quiet. A second receiver is still connected.']},
        {'id':'quay','kind':'rumor','source':'Quay night shift','location':'Cargo quay',
         'route':[records['context_pack']['loc'],'Evidence bay'],'interval':2,'ttl':18,
         'claim':'The day crew pulled a second, empty lift out of service under the same serial number.'}]})
    init(root/'ui')


if __name__=='__main__':
    create(Path(sys.argv[1]))


# SGR ASSET SKILL 1
# freight-opening@f5025e1fd9ab42a4d25a3c5bf0be90ee1217623abc6cc8873eec648c406b7d58
# Output SHA-256 ec4dbd2ba1171b99d9b3d0e9cd959eefe1741a043e8d0a9dce1a6577cad4114f
# Tool Python 3.11+
# Source status source
# How Create the independent Night Freight demo. Keep only the opening the player can see.
# Original source. No parent asset skills.
# Provides [prop] A sealed freight crate. The source of the knocks stays out of sight.
# Provides [setting] A wire-mesh cargo lift below customs. The severed upper cable hangs in two pieces.
# Provides [story] The freight lift stops one deck below the customs floor. A voice on the emergency line reads out the serial number of a crate beside your boot. “I need you to check the seal.” Through the wire mesh you can see both ends of the lift cable. Someone has cut the upper one. The car is still rising. The crate gives three soft knocks. On the other end of the line, the dispatcher whispers, “That was supposed to be empty.”
# See stamp.json for settings, input order and exact source hashes.
