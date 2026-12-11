import unittest
from collect_groq import catalog,card,build,MODELS

def price_table(heading="Production Models",price="$0.33 input $0.71 output",duplicate=False):
    head=['MODEL ID','SPEED (T/SEC)','PRICE PER 1M TOKENS','RATE LIMITS (DEVELOPER PLAN)']
    row=f"<tr><td><code>openai/gpt-oss-120b</code></td><td>500</td><td>{price}</td></tr>"
    row2="<tr><td><code>openai/gpt-oss-20b</code></td><td>1000</td><td>$0.17 input $0.36 output</td></tr>"
    return f"<h2>{heading}</h2><table><thead><tr>"+''.join(f'<th>{x}</th>' for x in head)+"</tr></thead><tbody>"+row+row2+(row if duplicate else '')+"</tbody></table>"

def model_card(ident, vals):
    price=''.join(f'<div><span>{k}</span><span>${v}</span><span>4M</span><span>/ $1</span></div>' for k,v in vals.items())
    return f"<code>{ident}</code><section><h3>PRICING</h3><div>{price}</div></section>"
class GroqTest(unittest.TestCase):
    def setUp(self):
        self.cards={k:model_card(k,v) for k,v in zip(MODELS,[dict(Input="0.33",Output="0.71",**{"Cached Input":"0.17"}),dict(Input="0.17",Output="0.36",**{"Cached Input":"0.09"})])}
        self.ts="2026-12-11T19:01:00+08:00"
    def test_exact_prices(self):
        rows=build(price_table(),self.cards,self.ts)["rows"]
        self.assertEqual([x["tiers"][0]["p"] for x in rows],[["0.33","0.71","0.17",None],["0.17","0.36","0.09",None]])
    def test_price_conflict(self):
        with self.assertRaises(ValueError): build(price_table(price="$0.15 input $0.60 output"),self.cards,self.ts)
    def test_wrong_scope(self):
        with self.assertRaises(ValueError): build(price_table(heading="Preview Models"),self.cards,self.ts)
    def test_duplicated_row(self):
        with self.assertRaises(ValueError): build(price_table(duplicate=True),self.cards,self.ts)
    def test_wrong_id_on_card(self):
        with self.assertRaises(ValueError): card(self.cards["openai/gpt-oss-120b"],"openai/gpt-oss-20b",True)
    def test_cache_missing(self):
        with self.assertRaises(ValueError): card(model_card("openai/gpt-oss-120b",{"Input":"0.33","Output":"0.71"}),"openai/gpt-oss-120b",True)
    def test_wrong_units(self):
        with self.assertRaises(ValueError): catalog(price_table(price="$0.33 per request"),"openai/gpt-oss-120b")
