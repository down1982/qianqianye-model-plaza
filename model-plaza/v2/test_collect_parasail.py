import unittest
from html import escape
from collect_parasail import MODELS, build

STAMP="2026-12-12T07:58:39Z"
DAY=STAMP[:10]
RATES=(("2.00","10.00","0.20"),("0.15","0.50","0.03"),("0.15","0.60","0.015"))

def html(a):
    return "".join("<p>"+escape(v)+"</p>" for v in a)

def center():
    a=["Serverless endpoints","Price per 1M tokens","Model","Input","Output","Cache read"]
    for (name,*_),r in zip(MODELS,RATES):
        a.extend([name,*("$"+v for v in r)])
    return html(a+[f"Rates as of {DAY} (UTC).","Elastic Endpoints · New",MODELS[0][0],"$9","$9","$9"])

def cards():
    return {slug:html([label,"Per 1M tokens","Model details",
            f"${r[0]} in · ${r[1]} out · ${r[2]} cache read (as of {DAY} UTC)","Endpoint",ident])
            for (label,slug,ident,_),r in zip(MODELS,RATES)}

class ParasailTests(unittest.TestCase):
    def test_exact_rates_and_output(self):
        x=build(center(),cards(),STAMP)
        self.assertEqual(x["sources"]["parasail"]["models"],3)
        self.assertEqual([r["tiers"][0]["p"] for r in x["rows"]],[list(r)+[None] for r in RATES])
        self.assertTrue(all(r["group"]=="Serverless" and r["media"]=="text" for r in x["rows"]))
    def test_price_table_drift(self):
        with self.assertRaises(ValueError):build(center().replace("$10.00","$11.00"),cards(),STAMP)
    def test_stale_catalog(self):
        with self.assertRaises(ValueError):build(center().replace(DAY,"2026-12-09"),cards(),STAMP)
    def test_stale_model_card(self):
        c=cards(); c["kimi-k31-pro"]=c["kimi-k31-pro"].replace(DAY,"2026-12-09")
        with self.assertRaises(ValueError):build(center(),c,STAMP)
    def test_exact_call_id(self):
        c=cards();c["kimi-k31-pro"]=c["kimi-k31-pro"].replace("parasail-kimi-k31-pro","moonshotai/Kimi-K3")
        with self.assertRaises(ValueError):build(center(),c,STAMP)
    def test_remove_shared_row_elastic_no_fallback(self):
        with self.assertRaises(ValueError):build(center().replace("<p>Kimi K3.1 Pro</p>","<p>Unknown</p>",1),cards(),STAMP)
    def test_per_call_and_incomplete_cache_not_retained(self):
        with self.assertRaises(ValueError):build(center().replace("1M tokens","per request"),cards(),STAMP)
        with self.assertRaises(ValueError):build(center().replace("$0.015","—"),cards(),STAMP)
    def test_duplicate_exact_display_label_rejected(self):
        s=center().replace("<p>Input</p>","<p>Kimi K3.1 Pro</p><p>Input</p>",1)
        with self.assertRaises(ValueError):build(s,cards(),STAMP)
