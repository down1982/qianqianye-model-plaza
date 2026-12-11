import unittest
from collect_sambanova import PRICE_COLS, CAT_COLS, MODELS, build

def table(header, data):
    def tr(kind, cells):
        return "<tr>" + "".join(f"<{kind}>{s}</{kind}>" for s in cells) + "</tr>"
    return ("<table>" + tr("th", header) + "".join(tr("td", r) for r in data) + "</table>").encode()

class SambaTests(unittest.TestCase):
    def setUp(self):
        self.p = [(m, "0.14 USD" if i==0 else "N/A", "2.80 USD", "8.80 USD") for i,m in enumerate(MODELS)]
        self.c = [(maker,m,"128k",modes,"model") for m,(maker,_,modes) in MODELS.items()]
    def get(self, p=None, c=None, hdr=PRICE_COLS, stamp="2026-12-11T12:00:00+08:00"):
        return build(table(hdr,self.p if p is None else p),table(CAT_COLS,self.c if c is None else c),stamp)
    def test_preserves_exact_model_and_token_unit(self):
        r=self.get()["rows"]
        self.assertEqual([a["modelId"] for a in r],list(MODELS))
        self.assertTrue(all(a["basis"]=="百万 Token" and a["media"]=="text" for a in r))
    def test_missing_and_unit_unverified_cache_is_null(self):
        for r in self.get()["rows"]:
            self.assertEqual(r["tiers"][0]["p"],["2.80","8.80",None,None])
    def test_duplicate_prices(self):
        with self.assertRaises(ValueError):
            self.get(p=self.p+[self.p[0]])
    def test_wrong_currency(self):
        with self.assertRaises(ValueError):
            self.get(p=[(*self.p[0][:-1],"8.80 CNY")]+self.p[1:])
    def test_missing_token_unit(self):
        with self.assertRaises(ValueError):
            self.get(hdr=(*PRICE_COLS[:-1],"Output / request"))
    def test_unsupported_catalog_id(self):
        with self.assertRaises(ValueError):
            self.get(c=self.c[1:])
    def test_modality_changed(self):
        with self.assertRaises(ValueError):
            self.get(c=[(*self.c[0][:3],"Image","model")]+self.c[1:])
    def test_stamp_requires_timezone(self):
        with self.assertRaises(ValueError):
            self.get(stamp="2026-12-11T12:00:00")
