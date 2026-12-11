import json
import unittest
from collect_cerebras import build, HEADER, MODELS, parse
from collect_sambanova import build as samba, MODELS as SAMBA, PRICE_COLS, CAT_COLS
from test_collect_sambanova import table
T="2026-12-11T16:00:00+08:00"

def wire(rows, section="Developer Tier Pricing"):
    body=[{"style":"h2","children":[{"text":section}]},
          {"_type":"table","rows":[{"_type":"tableRow","cells":r} for r in rows]}]
    data="a:"+json.dumps(body)+"\n"
    return ("<main><h2>Developer Tier Pricing</h2><script>self.__next_f.push("+json.dumps([1,data])+")</script></main>").encode()

class PriceEvidence(unittest.TestCase):
    def setUp(self):
        self.csv=[["Model","Speed","Input","Output"]]+[[k,"3000","$$0.35/M tokens","$$0.75/M tokens"] for k in MODELS]
        self.cat=table(HEADER,[(title,k,"x","x","x") for k,title,_ in MODELS.values()])
        self.price=table(PRICE_COLS,[(k,"0.14 USD" if i==0 else "N/A","2.80 USD","8.80 USD") for i,k in enumerate(SAMBA)])
        self.models=table(CAT_COLS,[(mk,k,"128k",mo,"model") for k,(mk,_,mo) in SAMBA.items()])
        self.api=[dict(id=k,pricing=dict(prompt="0.00000280",completion="0.00000880",**({"input_cache_read":"0.00000014","input_cache_write":"0"} if i==0 else {}))) for i,k in enumerate(SAMBA)]
    def test_exact_developer_quotes(self):
        a=build(wire(self.csv),self.cat,T)
        self.assertEqual([x['modelId'] for x in a['rows']],list(v[0] for v in MODELS.values()))
        self.assertTrue(all(x['tiers'][0]['p']==["0.35","0.75",None,None] for x in a['rows']))
    def test_other_tier_rejected(self):
        with self.assertRaises(ValueError): parse(wire(self.csv,"Enterprise"))
    def test_wrong_unit_rejected(self):
        self.csv[1][-1]="$$0.75 per request"
        with self.assertRaises(ValueError): build(wire(self.csv),self.cat,T)
    def test_duplicate_quote_rejected(self):
        with self.assertRaises(ValueError): parse(wire(self.csv+[self.csv[1]]))
    def test_unknown_sku_rejected(self):
        with self.assertRaises(ValueError): build(wire(self.csv),self.cat.replace(b"qwen-3.8-27b",b"qwen-3.8-27b-plus"),T)
    def sb(self):
        return samba(self.price,self.models,T,json.dumps(dict(data=self.api)))["rows"]
    def test_exact_cache_only(self):
        rows=self.sb()
        self.assertEqual(rows[0]['tiers'][0]['p'],["2.80","8.80","0.14",None])
        self.assertTrue(all(r['tiers'][0]['p'][2:]==[None,None] for r in rows[1:]))
    def test_disagreement_rejected(self):
        self.api[0]['pricing']['input_cache_read']="0.00000015"
        with self.assertRaises(ValueError): self.sb()
    def test_missing_rate_rejected(self):
        self.api[0]['pricing'].pop('input_cache_read')
        with self.assertRaises(ValueError): self.sb()
    def test_wrong_denomination_rejected(self):
        self.api[0]['pricing']['prompt']="2.80"
        with self.assertRaises(ValueError): self.sb()
