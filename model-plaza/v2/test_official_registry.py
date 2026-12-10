from copy import deepcopy
import unittest
import json
from pathlib import Path
from official_registry import parse, read


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.source = json.loads(Path('official-prices.json').read_text())

    def test_standard_prices_and_explicit_alias(self):
        actual = read()['exact']['Google']
        for name, standard in [('gemini-4-carbon', ['$4.00','$20.00','$0.20']),
                               ('gemini-4-neon', ['$3.00','$15.00','$0.15'])]:
            self.assertEqual(actual[name], actual['google/'+name])
            self.assertEqual([n for _,n in actual[name]['lines']],standard)
            self.assertTrue(actual[name]['url'].endswith('#'+name))
            for alias in ('vertex/'+name, name+'-latest', name+'-high', name+'-c'):
                self.assertNotIn(alias, actual)

    def test_do_not_silently_overwrite_alias(self):
        bad = deepcopy(self.source)
        bad['exact']['Google']['gemini-4-carbon']['aliases'].append('gemini-4-neon')
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            parse(bad)

    def test_wrong_billing_scope(self):
        for field,value in [('unit','美元 / 次'),('lines',[['输入','¥5'],['输出','$1']]),
                            ('media','image'),('url','http://google.com/')]:
            bad = deepcopy(self.source)
            bad['exact']['Google']['gemini-4-neon'][field]=value
            with self.subTest(field=field), self.assertRaises(ValueError):
                parse(bad)
