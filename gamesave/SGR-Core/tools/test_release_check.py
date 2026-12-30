import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import release_check as check


class MergeTests(unittest.TestCase):
    def test_changed_commit_or_tree(self):
        check.verify_merge('a','b',['a','b'],'tree','tree')
        for parents in (['a'],['b','a'],['a','moved'],['new','b']):
            with self.assertRaises(ValueError):
                check.verify_merge('a','b',parents,'tree','tree')
        with self.assertRaises(ValueError):
            check.verify_merge('a','b',['a','b'],'changed','tree')

    @patch('release_check.git')
    def test_pull_request_and_push(self,git):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'event.json'
            env=dict(GITHUB_SHA='merged',GITHUB_EVENT_PATH=str(p),GITHUB_REF='refs/heads/main')
            for event,data in [('pull_request',dict(pull_request=dict(base=dict(ref='main',sha='a'),head=dict(sha='b')))),
                               ('push',dict(before='a',after='merged'))]:
                git.side_effect=['merged','tree t\nparent a\nparent b\n\nmessage','t','t']
                p.write_text(json.dumps(data))
                self.assertEqual(check.event_base(dict(env,GITHUB_EVENT_NAME=event)),'a')
        self.assertIsNone(check.event_base(dict(GITHUB_EVENT_NAME='push',GITHUB_REF='refs/heads/dev')))

    @patch('release_check.subprocess.check_output')
    @patch('release_check.git')
    def test_closeout_rejects_unfinished_work(self,git,api):
        a,b,c=('1'*40,'2'*40,'3'*40)
        def success(sha):
            return json.dumps(dict(workflow_runs=[dict(head_sha=sha,conclusion='success')]))
        for response in ([success(b),success(c),'[{"number":45}]'],
                         [success(b),success(c),'[]','{"commit":{"sha":"moved"}}'],
                         [success(c)],[success(b),'{"workflow_runs":[]}']):
            git.side_effect=[c,'tree t\nparent '+a+'\nparent '+b,'t','t']
            api.side_effect=response
            with self.assertRaises(ValueError):
                check.closeout(a,b,c)
