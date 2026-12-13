import unittest
from collect_baseten import MARK, PICKS, parse

def row(name):
    def cell(role,label,value):
        return f'<div role="{role}"><span>{label}</span><span>{value}</span></div>'
    return '<div role="row">' + cell("rowheader","Model",name) + cell("cell","Input","$0.30") + cell("cell","Cache input","$0.007") + cell("cell","Output","$1.20")+'</div>'

class BasetenTests(unittest.TestCase):
    def setUp(self):
        self.p = f'<h3>{MARK}</h3>' + ''.join(row(p[0]) for p in PICKS) + '<h3>Training</h3>' + row(PICKS[0][0])
        self.e = {file: mid for _,mid,_,file,_ in PICKS}
        self.e["deepseek"] += ' Output modalities Text Input $0.30 Cache input $0.007 Output $1.20'
        self.stamp = "2026-12-13T07:57:00+00:00"

    def test_order_precision_and_missing_write(self):
        result=parse(self.p,self.e,self.stamp)
        self.assertEqual(result["sources"]["baseten"]["models"], 4)
        self.assertEqual(result["rows"][0]["tiers"][0]["p"], ["0.30","1.20","0.007",None])

    def test_duplicate_price_blocks(self):
        with self.assertRaises(ValueError):
            parse(self.p.replace("<h3>Training",row(PICKS[0][0])+"<h3>Training"),self.e,self.stamp)

    def test_wrong_exact_route_or_detail_rate_blocks(self):
        self.e["glm54"] += "-Fast"
        with self.assertRaises(ValueError):
            parse(self.p,self.e,self.stamp)
        self.e["glm54"] = PICKS[0][1]
        self.e["deepseek"] = self.e["deepseek"].replace("$0.007","$0.014")
        with self.assertRaises(ValueError):
            parse(self.p,self.e,self.stamp)
