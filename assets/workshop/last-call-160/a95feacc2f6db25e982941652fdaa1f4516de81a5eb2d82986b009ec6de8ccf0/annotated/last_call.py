"""Generate an isolated branching playtest with the production social resolver."""
import json
from pathlib import Path
from social import advance, perspective, seed

ROOT = Path(__file__).resolve().parents[1]
CHOICES = [
    ('📡', 'Read the code to Mara over the open line.', 'Every receiver on the quay can hear you.', 'KEPT', 'delivered',
     'You read the four digits twice. A dozen radios repeat them in a ragged chorus. Behind the glass, Mara catches the brake lever with both hands. The ferry stops with its aft ramp still brushing the pier.'),
    ('🔑', 'Slip the code under the station door.', 'Mara gets the key. The guard gets no warning.', 'KEPT', 'failed',
     'Your slip vanishes under the steel door. Four soft clicks. A brake shoe digs into the rail. By the time the guard reaches the station, Mara is feeding your handwriting into the heater.'),
    ('🛡️', 'Give the guard the evidence and refuse to unlock the ferry.', 'You’ll have to break your word to Mara.', 'BROKEN', 'delivered',
     '“I have the code,” you say. “I’m keeping it.” Mara takes her hand off the lever. The guard taps his receiver twice. Down on the pier, a boarding crew uncoils a line.'),
    ('🕯️', 'Cut the transmitter and keep the key.', 'Tell Mara plainly that you’re walking away.', 'BROKEN', 'failed',
     'The transmitter goes dark. You tell Mara the deal is off. She slides the bolt home while you’re still speaking. On the other side of the glass, she starts counting the cash in her coat.'),
    ('🔎', 'Wait for the guard to verify the passenger list.', 'The ferry will cross the line before he answers.', 'EXPIRED', 'delivered',
     'You keep your thumb on the transmit stud and wait. The yellow line disappears under the ferry. Only then does the signal lamp turn green. Somewhere below, a little girl starts banging on a locked cabin door.'),
    ('🧭', 'Run for the manual brake on the pier.', 'Leave both receivers behind and gamble on your legs.', 'EXPIRED', 'failed',
     'The stairs ring like a bell under your boots. You reach the manual brake just as its handle folds flush with the deck. Three meters of black water open between your boots and the ramp.')
]
RESPONSES={
    'RETURN_FAVOR':'Mara folds a second key into your palm. “Service tunnel. My shift ends in eight minutes. That’s how much time I can buy you.”',
    'DEMAND_ASSURANCE':'“Next time you want my help, leave something worth coming back for.” Mara points to the brass flight pin on your coat.',
    'SEEK_ALTERNATIVE':'Mara has already switched frequencies. “Tug Six, I need a pilot who can make the crossing. Double rate.”'
}


def simulate():
    r={'clock_state':{'day':1,'turn':0,'local_time':'23:58'},'character':{'id':'you'},
       'npcs':{'records':[{'id':'mara','agenda_code':'HOLD_FERRY'},{'id':'orr','agenda_code':'WATCH_PIER'}]}}
    state=seed(r)
    r['clock_state'].update(turn=1,local_time='23:59')
    first=advance(r,state,'warning',[
        dict(op='observe',id='seal',code='FALSE_SEAL',text='The outgoing ferry carries a counterfeit evacuation seal.',witnesses=['you']),
        dict(op='promise',id='key',by='you',to='mara',terms='Give Mara the brake code before midnight.',due_turn=2),
        dict(op='report',id='warning',memory='seal',sender='you',recipient='orr',route='Pier receiver'),
        dict(op='motif',id='light',code='MOT_SIGNAL_LAMP',enabled=True)])
    def view(s):
        return dict(status=s['promises']['key']['status'],signal=s['reports']['warning']['status'],
                    mara=perspective(s,'mara'),orr=perspective(s,'orr'))
    r['clock_state'].update(turn=2,day=2,local_time='00:00')
    outcomes=[]
    for i,(icon,title,risk,ending,status,prose) in enumerate(CHOICES):
        ops=[dict(id='signal',op='receipt',report='warning',status=status,acknowledged=True)]
        if ending!='EXPIRED':
            ops.append(dict(op='resolve',id='answer',promise='key',status=ending,reason=title))
        s=advance(r,first,'choice-'+str(i+1),ops)
        data=view(s)
        assert data['status']==ending
        guard=('Orr lifts his receiver. “You say the seal is counterfeit. Show me the original before I pull those people off.”'
               if data['orr']['memories'] else 'Orr is still checking tickets. “Why is everyone running?”')
        outcomes.append(dict(icon=icon,title=title,risk=risk,prose=prose,maraLine=RESPONSES[data['mara']['goal']],
                             guardLine=guard,**data))
    return dict(start=view(first),paths=outcomes)


if __name__=='__main__':
    page=(ROOT/'tools/preview/last-call.html').read_text()
    data=json.dumps(simulate(),ensure_ascii=False).replace('<',r'\u003c')
    (ROOT/'docs/SGR-Last-Call.html').write_text(page.replace('/*BRANCHES*/',data))

# SGR ASSET SKILL 1
# last-call-160@a95feacc2f6db25e982941652fdaa1f4516de81a5eb2d82986b009ec6de8ccf0
# Output SHA-256 9043caed223dd1ba7e6b68612a6fb87201e112a6b7de57e136e100375261121e
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/last_call.py. Resolve each path from an independent copy of the same opening. Keep custom actions pending for a narrator.
# Original source. No parent asset skills.
# Provides [layout] Inline harbor illustration and a local two-perspective inspection panel.
# Provides [mechanics] Six outcomes generated from the social resolver.
# Provides [story] A ferry, an obligation and a warning with uncertain delivery.
# See stamp.json for settings, input order and exact source hashes.
