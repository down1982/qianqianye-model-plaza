import tempfile
import unittest
from pathlib import Path
from lxml import html
from collect_fireworks import build, detail_rate, standard_rate
from decimal import Decimal

HEADER = ('<table><caption>Highlighted Serverless rates, Standard and Priority '
          '(USD per 1M tokens)</caption><thead><tr><th>Model</th><th>Input</th>'
          '<th>Cached input</th><th>Output</th><th>Priority (input / cached / output)</th>'
          '</tr></thead><tbody>')
KIMI = '<tr><td>Kimi K3.1 Pro</td><td>$2.00</td><td>$0.20</td><td>$10.00</td><td>$3 / $0.30 / $15</td></tr>'
GLM = '<tr><td>GLM 5.3 Flash</td><td>$0.15</td><td>$0.03</td><td>$0.50</td><td>$0.1875 / $0.0375 / $0.625</td></tr>'


def page(heading, slug, provider, base, rates):
    href = 'https://fireworks.ai/models/fireworks/'+slug
    return (f'<html><head><link rel="canonical" href="{href}"></head>'
            f'<body><h1>{heading}</h1><p>model path: accounts/fireworks/models/{slug} </p>'
            f'<p>Available Serverless {rates} Per 1M Tokens (input/cached input/output)</p>'
            f'<p>Provider {provider} Hugging Face {base} Serverless Supported</p></body></html>')


def catalog(*rows):
    return ('<link rel="canonical" href="https://fireworks.ai/pricing">'
            + HEADER + ''.join(rows) + '</tbody></table>')


class FireworksTests(unittest.TestCase):
    def test_keeps_standard_not_priority_and_orders_fields(self):
        self.assertEqual(standard_rate(html.fromstring(catalog(KIMI)), 'Kimi K3.1 Pro'),
                         (Decimal('2'), Decimal('10'), Decimal('.20')))

    def test_not_ambiguous_or_other_currency(self):
        for data in (catalog(KIMI,KIMI),catalog(KIMI).replace('USD','EUR'),
                     catalog(KIMI).replace('Kimi K3.1 Pro','Kimi K3.1 Pro US')):
            with self.assertRaises(ValueError):
                standard_rate(html.fromstring(data), 'Kimi K3.1 Pro')

    def test_route_and_token_required(self):
        identity = ('Kimi K3.1 Pro', 'kimi-k3p1-pro','Moonshot AI','moonshotai/Kimi-K3.1-Pro')
        for before, after in (('model path:','API slug:'),('Per 1M Tokens','Per image'),
                              ('Serverless Supported','Serverless Not Supported')):
            with self.assertRaises(ValueError):
                detail_rate(html.fromstring(page(*identity, '$2 / $0.20 / $10').replace(before,after)), *identity)

    def test_match_or_reject_price_disagreement(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            (d/'pricing.html').write_text(catalog(KIMI,GLM))
            (d/'kimi.html').write_text(page('Kimi K3.1 Pro','kimi-k3p1-pro','Moonshot AI','moonshotai/Kimi-K3.1-Pro','$2 / $0.20 / $10'))
            target=d/'glm.html'
            tpl=('GLM 5.3 Flash','glm-5p3-flash','Z.ai','zai-org/GLM-5.3-Flash')
            target.write_text(page(*tpl,'$0.15 / $0.03 / $0.5'))
            result=build(d,'2026-12-10')['rows']
            self.assertEqual([r['media'] for r in result],['text','text'])
            self.assertEqual(result[1]['tiers'][0]['p'], ['0.15','0.5','0.03',None])
            target.write_text(page(*tpl,'$0.15 / $0.04 / $0.5'))
            with self.assertRaisesRegex(ValueError,'disagree'):
                build(d,'2026-12-10')
