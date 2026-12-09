from decimal import Decimal
from unittest import TestCase
from collect_requesty_novita import estimate, nonempty_pair, pinned, policy

MID='openai/gpt-6.2-sol'
R='per 1M tokens Requesty adds 5% Model ID '+MID+' This ID calls one deployment. '
PIN=MID+' this endpoint Region Global Context 1.1M Max output 128K Quantization not listed Input / output $2.00 / $10.00 Cache read / write $0.10 / $2.50 Above 272K prompt $4.00 / $15.00 Data '
N='zai-org/glm-5.3-flash'
NOV='Providers Provider Model ID Terms Novita Novita-Hosted '+N+' Terms of Service Z.ai Third-Party API '+N+'-z-ai Terms of Service Input price $0.15 / M tokens Output price $0.50 / M tokens Available Serverless pay only for usage Try Now Input $0.15 / M Tokens Cache Read $0.03 / M Tokens Output $0.5 / M Tokens API Usage'
class Pricing(TestCase):
    def test_two_tiers_keep_cache_unknown(self):
        raw=pinned(R+PIN+PIN,MID); self.assertEqual(raw[0]['p'],['2.00','10.00','0.10','2.50'])
        result=estimate(raw,Decimal('5')); self.assertEqual(result[0]['p'],['2.1','10.5','0.105','2.625'])
        self.assertEqual(result[1]['p'],['4.2','15.75',None,None])
    def test_conflicting_pinned(self):
        with self.assertRaises(ValueError):pinned(R+PIN+PIN.replace('$4.00','$4.20'),MID)
    def test_wrong_region(self):
        with self.assertRaises(ValueError):pinned(R+PIN.replace('Region Global','Region US'),MID)
    def test_rate_change(self):
        with self.assertRaises(ValueError):policy('Pay as you go 7% markup',['https://www.requesty.ai/pricing'])
    def test_novita_hosted_not_alias(self):
        self.assertEqual(nonempty_pair(NOV,N)[0]['p'],['0.15','0.5','0.03',None])
        with self.assertRaises(ValueError):nonempty_pair(NOV,N+'-z-ai')
    def test_summary_disagreement(self):
        with self.assertRaises(ValueError):nonempty_pair(NOV.replace('Output price $0.50','Output price $0.51'),N)
