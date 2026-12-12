import unittest
from collect_hyperbolic import build
import html

STAMP='2026-12-12T11:06:13Z'
def tags(*parts): return ''.join('<div>'+html.escape(p)+'</div>' for p in parts)
CAT=tags('Model','Input','Output','Cached input','GLM 5.3 Flash','glm-5.3-flash','Z.ai · 1M context · Text','$0.15','$0.50','$0.03','Prices in USD per 1M tokens.')
DOC=tags('Inference requires a Pro account or an Organization with prepaid credits.','https://api.hyperbolic.ai/inference/v1','as the client base URL and','glm-5.3-flash','as the model ID.')

class HyperbolicTest(unittest.TestCase):
    def test_exact(self):
        row=build(CAT,DOC,STAMP)['rows'][0]
        self.assertEqual(row['tiers'][0]['p'],['0.15','0.50','0.03',None])
        self.assertEqual(row['group'],'Flux')
    def test_not_old_api(self):
        with self.assertRaises(ValueError): build(CAT,DOC.replace('/inference/v1','/v1'),STAMP)
    def test_no_sku_drift(self):
        with self.assertRaises(ValueError): build(CAT,DOC.replace('glm-5.3-flash','glm-5.3'),STAMP)
    def test_no_inferred_currency(self):
        with self.assertRaises(ValueError): build(CAT.replace('USD','CNY'),DOC,STAMP)
    def test_reject_cache_above_input(self):
        with self.assertRaises(ValueError): build(CAT.replace('$0.03','$0.30'),DOC,STAMP)
    def test_reject_duplicate_sku(self):
        with self.assertRaises(ValueError): build(CAT.replace('glm-5.3-flash','glm-5.3-flash</div><div>glm-5.3-flash'),DOC,STAMP)
