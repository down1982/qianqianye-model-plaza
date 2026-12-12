import unittest
from collect_cloudflare import build
def card(i,p,tail):
    return f"Text Generation • test\n\nModel ID\n\n`{i}` Copy\n\n## Providers\n\n"+p+"\n\nToken prices are in USD per 1M tokens.\n\n## Usage\n"+tail
def fixtures():
    policy="A 5% fee is applied to all credits purchased through Unified Billing. Inference pricing from providers is passed through with no markup. Anthropic Google Vertex AI OpenAI"
    h="| Provider | ID | Input | Cached input | "
    s='<ul>'+''.join('<li>'+tier+' '+name+': $'+val+' per 1M tokens</li>' for tier,values in [('Short-context',('2.00','10.00','0.10','2.50')),('Long-context',('4.00','15.00','0.20','5.00'))] for name,val in zip(('input','output','cached input','cache write'),values))+'</ul>'
    return {'billing':policy,
        'fable':card('anthropic/claude-fable-5.2', h+"Cache write | Output |\n| Anthropic | `anthropic` | $8.00 | $0.20 | $10.00 | $40.00 |",""),
        'neon':card('google/gemini-4-neon',h+"Output |\n| Vertex | `google-vertex-ai` | $3.00 | $0.15 | $15.00 |",""),
        'sol':card('openai/gpt-6.2-sol',"| Provider | ID | Pricing |\n| OpenAI | `openai` | "+s+" |",""),
        'sol-official':"gpt-6.2-sol. For requests with more than 272K input tokens, input and cache rates double and output costs 1.5 times the short-context rate for the full request."}
class CloudflareTest(unittest.TestCase):
    def test_rates(self):
        x=build(fixtures(),"2026-12-12T09:00:00+08:00")
        self.assertIn("另收 5%",x['sources']['cloudflare']['note'])
        self.assertEqual([[t['p'] for t in r['tiers']] for r in x['rows']],[[['8.00','40.00','0.20','10.00']],[['3.00','15.00','0.15',None]],[['2.00','10.00','0.10','2.50'],['4.00','15.00','0.20','5.00']]])
    def test_rejects_unverified(self):
        for k,a,b in [('billing','5%','6%'),('fable','fable-5.2','fable-5.1'),('fable','USD per 1M','USD per 1K'),('fable','40.00','0.00'),('neon','google-vertex-ai','google-ai-studio'),('sol','Long-context output','Short-context output'),('sol-official','272K','270K')]:
            with self.subTest(k=k,a=a):
                d=fixtures();d[k]=d[k].replace(a,b)
                with self.assertRaises(ValueError):build(d,"2026-12-12T09:00:00+08:00")
