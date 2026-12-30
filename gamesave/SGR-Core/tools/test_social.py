"""Gameplay, persistence and isolation tests on disposable Night Freight branches."""
import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from campaign_save import load, commit, atomic, envelope
from campaign_handoff import resume, export
from demo_campaign import create
from seamless_contacts import project
from social import advance, seed, perspective, validate
from update_game import files
from zipfile import ZipFile

P = 'pilot'
A = 'dispatcher'
B = 'runner'


def observe(key='obs', actor=A, code='TOWER_SIGNAL'):
    return dict(id=key, op='observe', code=code, witnesses=[actor], text='The tower shows a green lamp.')


def promise(due=3):
    return {'id':'call','op':'promise','by':P,'to':A,'terms':'Call before launch','due_turn':due}


def report(sender=A, target=B, key='report', memory='obs'):
    return dict(id=key,op='report',sender=sender,recipient=target,memory=memory,route='Desk')


def receipt(status='delivered',ref='report'):
    return dict(id=ref+'-receipt',op='receipt',report=ref,status=status)


class SocialTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.save=self.base/'branch'
        create(self.save)
        r=load(self.save)['records']
        r['npcs']['records'].append(dict(id=B,public_name='Ora',name='Ora'))
        r['npcs']['records'][0]['public_contact']={'channel':'Dispatch'}
        r['social']=seed(r)
        atomic(self.save/'campaign_state.json',envelope(r,0,{}))
        self.r=r

    def proposal(self,*ops,at=None):
        old=load(self.save)
        r=old['records']
        action='turn-'+str(old['revision']+1)
        changes={k:r[k] for k in ('clock_state','context_pack','history')}
        for k in ('clock_state','context_pack'):
            changes[k]['turn']+=1
            if at:
                changes[k].update(day=at[0],local_time=at[1])
        changes['history']['events'].append(dict(action_id=action,event='The lift stops.'))
        return dict(action_id=action,expected_revision=old['revision'],records=changes,social_updates=list(ops))

    def turn(self,*ops,**kw):
        return commit(self.save,self.proposal(*ops,**kw))['records']['social']

    def test_report_requires_real_source_and_later_receipt(self):
        with self.assertRaises(ValueError):
            self.turn(observe(),report(B,A))
        with self.assertRaises(ValueError):
            self.turn(observe(),report(),receipt())
        s=self.turn(observe(),report())
        self.assertFalse(perspective(s,B)['memories'])
        s=self.turn(receipt(),report(B,P,'sent','report-receipt'))
        self.assertFalse(perspective(s,P)['memories'])
        self.assertEqual(perspective(s,B)['memories'][0]['basis'],'reported')
        s=self.turn(receipt(ref='sent'))
        received=perspective(s,P)['memories'][0]
        self.assertEqual((received['source'],received['basis']),(B,'reported'))
        self.assertEqual(s['events']['sent-receipt']['root'],'obs')
        self.assertEqual(project(self.save)['contacts'][1]['leads'][0]['label'],'Reported to you')
        with self.assertRaises(ValueError):
            self.turn(dict(receipt(),id='again'))

    def test_failure_and_private_views(self):
        self.turn(observe(),report())
        s=self.turn(receipt('failed'))
        self.assertFalse(perspective(s,B)['memories'])
        for view in [project(self.save),resume(self.save)]:
            self.assertNotIn('green lamp',json.dumps(view))
        with self.assertRaises(ValueError):
            self.turn(dict(id='bad',op='agenda',actor=B,because='obs',goal='GUARD'))

    def test_deadline_retry_and_reopen(self):
        self.turn(promise(2))
        p=self.proposal(dict(op='resolve',id='kept',promise='call',status='KEPT',reason='He called.'))
        before=files(self.save)
        preview=commit(self.save,p,preview=True)
        self.assertEqual(before,files(self.save))
        actual=commit(self.save,p)
        self.assertEqual(preview,actual)
        self.assertEqual(commit(self.save,p),actual)
        s=actual['records']['social']
        self.assertEqual(perspective(s,A)['goal'],'RETURN_FAVOR')
        self.assertEqual(perspective(s,A)['reliability'][P],1)
        self.assertEqual(perspective(s,P)['goal'],'NO_AGENDA')
        self.assertFalse(perspective(s,B)['memories'])
        with self.assertRaises(ValueError):
            self.turn(dict(op='resolve',id='again',promise='call',status='BROKEN',reason='Changed story'))
        export(self.save,self.base/'save.zip')
        with ZipFile(self.base/'save.zip') as z:
            z.extractall(self.base/'restored')
        restored=self.base/'restored/gamesave'
        self.assertEqual(load(restored),actual)
        self.assertEqual(json.loads((restored/'social.json').read_text()),s)

    def test_expire_on_turn_and_midnight(self):
        self.turn(dict(promise(12),due_at=dict(day=2,local_time='00:00')))
        s=self.turn(at=(1,'23:59'))
        self.assertEqual(s['promises']['call']['status'],'OPEN')
        s=self.turn(at=(2,'00:00'))
        self.assertEqual(s['promises']['call']['status'],'EXPIRED')
        self.assertEqual(s['actors'][A]['goal'],'SEEK_ALTERNATIVE')
        self.assertEqual(self.turn()['actors'][A]['reliability'][P],-1)

    def test_lru_and_motifs(self):
        events=[observe('x'+str(i),code='OBS_'+str(i)) for i in range(32)]
        s=self.turn(*events,dict(id='touch',op='recall',actor=A,memory='x0'),
                    observe('extra'),dict(id='m',op='motif',code='MOT_LAMP',enabled=True))
        entries=[m['ref'] for m in perspective(s,A)['memories']]
        self.assertEqual(len(entries),32)
        self.assertIn('x0',entries)
        self.assertNotIn('x1',entries)
        self.assertIn('x1',s['events'])
        with self.assertRaises(ValueError):
            self.turn(report(memory='x1'))
        self.assertEqual(self.turn(dict(op='motif',id='off',code='MOT_LAMP',enabled=False))['motifs'],[])

    def test_bad_event_rolls_back_everything(self):
        snapshot=files(self.save)
        for batch in [(observe(),observe()),(observe(actor='missing'),),(promise(1),),
                      (dict(op='report',id='x'),),(dict(observe(),witnesses=[A,A]),)]:
            with self.assertRaises(ValueError):
                self.turn(*batch)
            self.assertEqual(files(self.save),snapshot)
        s=self.turn(observe())
        s['actors'][B]['memory']=copy.deepcopy(s['actors'][A]['memory'])
        with self.assertRaises(ValueError):
            validate(s,1)

    def test_native_relay_expires_once_and_shares_views(self):
        old=self.turn(promise(2),dict(observe(),witnesses=[P,A],shared=True))
        book=project(self.save,False)
        req=dict(type='sgr-relay-1',checkpoint=book['checkpoint'],index=0,
                 recipient='Rin',channel='Dispatch',mode='Send a message',message='Are you clear?')
        path=self.base/'relay.json'
        path.write_text(json.dumps(req))
        result=json.loads(subprocess.check_output(['dart','tools/relay.dart','--save',str(self.save),
                                                   '--request',str(path),'--commit']))
        r=load(self.save)['records']
        actual=r['social']
        self.assertEqual(len(actual['reports']),1)
        self.assertEqual(next(iter(actual['reports'].values()))['status'],result['status'])
        self.assertNotIn('Are you clear?',json.dumps(perspective(actual,A)))
        expected=advance(r,old,r['history']['events'][-1]['action_id'],[])
        self.assertEqual(expected['actors'],actual['actors'])
        self.assertEqual(expected['promises'],actual['promises'])
        self.assertEqual(expected['events']['expiry:call'],actual['events']['expiry:call'])
        native=json.loads(subprocess.check_output(['dart','tools/contacts.dart','--save',str(self.save)]))
        self.assertEqual(native,project(self.save,False))

    def test_guarded_story_forge(self):
        self.turn(observe(),dict(id='watch',op='agenda',actor=A,because='obs',goal='HOLD_LIFT'))
        args=['dart','tools/story_forge.dart','--save',str(self.save)]
        private=json.loads(subprocess.check_output(args+['--host','--actor',A],input=b'{"seed":"lamp"}'))
        self.assertEqual(private['private']['perspective']['goal'],'HOLD_LIFT')
        self.assertNotIn('green lamp',json.dumps(private['preview']))
        self.assertNotIn('green lamp',subprocess.check_output(args,input=b'{"seed":"lamp"}').decode())


    def test_private_witness_and_silent_acknowledgement(self):
        self.turn(dict(observe(),witnesses=[P,A]),report(P,A))
        s=self.turn(receipt())
        self.assertEqual(perspective(s,A)['memories'][0]['basis'],'reported')
        self.assertNotIn('green lamp',json.dumps(project(self.save)))
        self.assertEqual(perspective(s,'unknown')['goal'],'NO_AGENDA')

    def test_hostile_motive_and_void(self):
        self.turn(promise(4),observe(code='PC_BETRAYED_ME'))
        s=self.turn(dict(op='resolve',id='release',promise='call',status='VOIDED',reason='Mutually released'))
        self.assertEqual(perspective(s,A)['goal'],'VERIFY_CLAIMS')
        self.assertFalse(perspective(s,A)['reliability'])

    def test_last_call_independent_outcomes(self):
        from last_call import simulate
        result=simulate()
        self.assertEqual(result,simulate())
        self.assertEqual(len({(p['status'],p['signal']) for p in result['paths']}),6)
        self.assertFalse(result['start']['orr']['memories'])
        self.assertEqual(result['start']['status'],'OPEN')

if __name__ == '__main__':
    unittest.main()
