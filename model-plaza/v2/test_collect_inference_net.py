from copy import deepcopy
import unittest
from collect_inference_net import BASE,MODELS,build

class TestInferenceNet(unittest.TestCase):
 def setUp(self):
  self.stamp="2026-12-12T04:00:00+00:00"
  self.c=dict(schemaVersion="1.0",provider={"url":BASE+"/"},catalogStatus="fresh",currency="USD",pricingUnit="per_1m_tokens",modelCount=3,generatedAt="2026-12-12T03:54:00+00:00",models=[])
  self.h={}
  for ident,slug,maker,_vendor,k in MODELS:
   self.c["models"].append(dict(apiId=ident,slug=slug,maker=maker,url=f"{BASE}/models/{slug}/",requiresApprovedAccess=False,modalities={"input":["text","image"],"output":["text"]},regions=["Global"],pricingUsdPer1M=dict(input=0.1,output=0.28,cachedInput=0.023,cacheSavingsPercent=77)))
   self.h[k]=f'<h2>LIVE API PRICING · PER 1M TOKENS</h2><b>Input</b><b>$0.10</b><b>Cache read</b><b>77</b><b>% off</b><b>$0.023</b><b>Output</b><b>$0.28</b><b>$10 PAYG</b><code>{ident}</code>'
 def test_verified_payg_and_no_cache_write(self):
  x=build(self.c,self.h,self.stamp)
  self.assertEqual(len(x["rows"]),3)
  self.assertEqual(x["rows"][0]["tiers"][0]["p"],["0.1","0.28","0.023",None])
  self.assertTrue(all(r["media"]=="text" and r["currency"]=="USD" for r in x["rows"]))
 def test_incompatible_catalog_fields(self):
  for k,v in {"currency":"CNY","pricingUnit":"per_call","catalogStatus":"stale","modelCount":400,"generatedAt":"2026-12-09T04:00:00+00:00"}.items():
   with self.subTest(k=k), self.assertRaises(ValueError):
    build(dict(self.c,**{k:v}),self.h,self.stamp)
 def test_schema_eligibility_and_modality(self):
  for k,v in {"apiId":"kimi-k3.1-pro-cyber","requiresApprovedAccess":True,"modalities":{"input":["text"],"output":["image"]},"url":"https://elsewhere.invalid","regions":[]}.items():
   with self.subTest(k=k), self.assertRaises(ValueError):
    c=deepcopy(self.c);c["models"][0][k]=v
    build(c,self.h,self.stamp)
 def test_ambiguous_exact_id(self):
  c=deepcopy(self.c);c["models"].append(c["models"][0]);c["modelCount"]+=1
  with self.assertRaises(ValueError): build(c,self.h,self.stamp)
 def test_catalog_hero_mismatch(self):
  with self.assertRaises(ValueError): build(self.c,dict(self.h,glm=self.h["glm"].replace("$0.28","$0.35")),self.stamp)
 def test_static_card_without_exact_term(self):
  with self.assertRaises(ValueError): build(self.c,dict(self.h,pro=self.h["pro"].replace("$10 PAYG","Subscription")),self.stamp)
 def test_invalid_cache_rate(self):
  for v in (True,0,-1,"NaN",0.4):
   with self.subTest(v=v), self.assertRaises(ValueError):
    c=deepcopy(self.c);c["models"][0]["pricingUsdPer1M"]["cachedInput"]=v
    build(c,self.h,self.stamp)
 def test_ignored_unrelated_sku(self):
  c=deepcopy(self.c);c["models"].append(dict(c["models"][0],apiId="kimi-k3.1-pro-cyber"));c["modelCount"]+=1
  self.assertEqual(len(build(c,self.h,self.stamp)["rows"]),3)
