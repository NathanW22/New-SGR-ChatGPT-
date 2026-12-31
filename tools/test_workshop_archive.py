import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from workshop_archive import FORMAT, aliases, check_sizes, expand, restore
from update_game import digest


class SharedWorkshop(unittest.TestCase):
    def setUp(self):
        self.a, self.b = ['assets/workshop/'+n+'/source/a.py' for n in ['first','second']]
        self.meta = dict(workshop=FORMAT,files={self.b:digest(b'x'),self.a:digest(b'x')})

    def test_rehydrate_and_repeat(self):
        links = aliases(self.meta)
        self.assertEqual(links,{self.b:self.a})
        data = {self.a:b'x'}
        expand(data,self.meta)
        self.assertEqual(data[self.a],data[self.b])
        self.assertEqual(aliases({'files':self.meta['files']}),{})
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            (root/'sgr-update.json').write_text('{}')
            (root/self.a).parent.mkdir(parents=True)
            (root/self.a).write_bytes(b'x')
            restore(root,self.meta)
            self.assertEqual((root/self.b).read_bytes(),b'x')
            (root/self.b).write_bytes(b'changed')
            restore(root,self.meta)
            self.assertEqual((root/self.b).read_bytes(),b'changed')
            self.assertEqual((root/self.a).read_bytes(),b'x')

    def test_limits_and_sources(self):
        links=aliases(self.meta)
        for sizes in ({},{self.a:1,self.b:1}):
            with self.assertRaises(ValueError):
                check_sizes(sizes,links)
        with patch('workshop_archive.MAX_INSTALLED',1),self.assertRaises(ValueError):
            check_sizes({self.a:1},links)
        with self.assertRaises(ValueError):
            aliases(dict(workshop=FORMAT,files={'assets/workshop/../test':digest(b'x')}))

