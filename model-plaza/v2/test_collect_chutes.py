import json
import tempfile
import unittest
from pathlib import Path

from collect_chutes import MODELS, build


class ChutesTest(unittest.TestCase):
    def fixture(self, mutate=None):
        page = [{'id': key, 'tee': False, 'price': dict(input={'usd': 1.225, 'tao': 99},
                output={'usd': 3.85}, cachedInput={'usd': .245})} for key in MODELS]
        api = [dict(id=key, root=key, owned_by='chutes', confidential_compute=False,
               input_modalities=['text', 'image'], output_modalities=['text'],
               price=dict(input={'usd': 1.225, 'tao': 0.01}, output={'usd': 3.85},
                          input_cache_read={'usd': .245})) for key in MODELS]
        if mutate:
            mutate(page, api)
        text = '<html><body><p>per 1M tokens ' + ' '.join(MODELS) + '</p>'
        text += '<script>self.__next_f.push(' + json.dumps([1,'{"data":{"models":'+json.dumps(page)+'}}']) + ')</script></body></html>'
        with tempfile.TemporaryDirectory() as d:
            html, data = Path(d)/'p.html', Path(d)/'api.json'
            html.write_text(text)
            data.write_text(json.dumps({'data': api}))
            return build(html,data,'2026-12-10 test')

    def test_exact_usd_and_text_output(self):
        rows = self.fixture()['rows']
        self.assertEqual(set(r['modelId'] for r in rows),set(MODELS))
        self.assertTrue(all(r['media']=='text' and r['tiers'][0]['p']==['1.225','3.85','0.245',None] for r in rows))

    def test_cross_source_drift(self):
        with self.assertRaisesRegex(ValueError, 'disagree'):
            self.fixture(lambda p,a:a[0]['price']['input'].__setitem__('usd', 1.23))

    def test_tee_and_custom_discounts_rejected(self):
        for field, value in (('confidential_compute', True),('discount_to_user', 0.1),('output_modalities',['image'])):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'Not a plain'):
                self.fixture(lambda p,a:a[0].__setitem__(field,value))

    def test_tao_never_substitutes_for_usd(self):
        with self.assertRaisesRegex(ValueError, 'USD'):
            self.fixture(lambda p,a:a[0]['price']['input'].pop('usd'))

    def test_exact_id_and_uniqueness(self):
        with self.assertRaisesRegex(ValueError, 'exact model'):
            self.fixture(lambda p,a:a.append(a[0]))
        with self.assertRaisesRegex(ValueError, 'exact model'):
            self.fixture(lambda p,a:a[0].__setitem__('id',a[0]['id']+'-TEE'))
