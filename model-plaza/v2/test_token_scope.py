import unittest
from copy import deepcopy
from token_scope import build_image_rows, qualified

class TokenScopeTest(unittest.TestCase):
    def setUp(self):
        self.m='google/gemini-example'
        self.doc={'id':self.m,'endpoints':[dict(provider_name='Google',provider_slug='vertex',
            output_modalities=[{'type':'image'}],
            pricing=[dict(billable='output_image',unit='token',cost_usd=0.00006)])]}
    def rows(self,d=None):
        return build_image_rows(d or self.doc,self.m,'fixture')
    def test_image_only_output_and_missing_input(self):
        r=self.rows()[0]
        self.assertIsNone(r['tiers'][0]['p'][0])
        self.assertEqual(float(r['tiers'][0]['p'][1]),60)
        self.assertTrue(qualified(r))
    def test_image_input_alone_not_generation(self):
        self.doc['endpoints'][0]['output_modalities']=[{'type':'text'}]
        self.assertFalse(self.rows())
    def test_mixed_billing_excluded(self):
        self.doc['endpoints'][0]['pricing'].append(dict(billable='input_image',unit='image',cost_usd=0.02))
        self.assertFalse(self.rows())
    def test_unknown_and_negative_costs(self):
        for cost in (None,'NaN',-0.01):
            d=deepcopy(self.doc);d['endpoints'][0]['pricing'][0]['cost_usd']=cost
            self.assertFalse(self.rows(d))
    def test_no_reference_only_no_embedding(self):
        r=dict(kind='token',id='qwen3-embedding',basis='百万 Token',tiers=[{'p':[1,2]}])
        self.assertFalse(qualified(r))
        r['id']='gpt-example';self.assertTrue(qualified(r));r['ref']='官方价格';self.assertFalse(qualified(r))
    def test_wrong_id(self):
        self.doc['id']='google/different'
        with self.assertRaises(ValueError):self.rows()
