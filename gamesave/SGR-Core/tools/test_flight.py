"""End-to-end voyage checks against a disposable save."""
import tempfile
import unittest
from pathlib import Path
from backfill import migrate
from campaign_save import commit, envelope, load
from flight_deck import setup, plan, submit
from flight import inspect

class FlightTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'demo'

    def test_upgrade_old_ship(self):
        r=setup(self.root,False)['records']
        r.pop('flight')
        snap,changes=migrate(envelope(r,0,{}))
        ship=snap['records']['flight']['ship']
        self.assertTrue(changes)
        self.assertIsNone(ship['berth'])
        self.assertEqual({},ship['crew'])
        self.assertEqual((snap,[]),migrate(snap))

    def test_interception_replay_and_wages(self):
        start=setup(self.root)
        self.assertEqual(6,len(inspect(start['records'])['routes']))
        action=plan(start,dict(op='depart',to='Kamino',lane='standard'))
        expected=commit(self.root,action,preview=True)
        self.assertEqual(start,load(self.root))
        self.assertEqual(expected,commit(self.root,action))
        self.assertEqual(expected,commit(self.root,action))
        r=expected['records']
        self.assertEqual('Pirates',r['flight']['ship']['pending']['incident'])
        self.assertEqual(6,len(r['context_pack']['choices']))
        self.assertEqual(5400,r['character']['credits'])
        wallets={n['id']:n.get('credits') for n in r['npcs']['records']}
        self.assertEqual(120,wallets['deck-pilot'])
        with self.assertRaises(ValueError):
            submit(self.root,dict(op='release',role='pilot'))
        for response in inspect(r)['responses']:
            end=submit(self.root,dict(op='respond',choice=response),True)
            self.assertEqual('Kamino',end['records']['context_pack']['loc'])
        self.assertEqual(expected,load(self.root))
        end=submit(self.root,dict(op='respond',choice='wait'))
        self.assertEqual(5400,end['records']['character']['credits'])
        self.assertIsNone(end['records']['flight']['ship']['pending'])

    def test_bounds_and_stale_plans(self):
        start=setup(self.root,False)
        for op in [dict(op='hire',role='engineer',npc='deck-pilot'),dict(op='refuel'),
                   dict(op='depart',lane='express',to='Unknown'),dict(op='repair')]:
            with self.assertRaises(ValueError):
                submit(self.root,op)
        self.assertEqual(start,load(self.root))
        fitted=submit(self.root,dict(op='upgrade',part='drive'))
        self.assertEqual(3,fitted['records']['flight']['ship']['drive'])
        with self.assertRaises(ValueError):
            submit(self.root,dict(op='upgrade',part='drive'))
        stale=plan(start,dict(op='upgrade',part='tank'))
        stale['action_id']='different'
        with self.assertRaises(ValueError):
            commit(self.root,stale)
        self.assertEqual(fitted,load(self.root))

    def test_tank_and_arrival(self):
        setup(self.root)
        submit(self.root,dict(op='upgrade',part='tank'))
        ready=submit(self.root,dict(op='refuel'))
        self.assertEqual(125,ready['records']['flight']['ship']['fuel'])
        result=submit(self.root,dict(op='depart',lane='standard',to='Kashyyyk'))
        self.assertEqual('Kashyyyk',result['records']['flight']['ship']['berth'])
        self.assertEqual([],inspect(result['records'])['routes'])

