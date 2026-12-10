import unittest
from lxml import html
from collect_deepinfra import catalog_rate, detail_rate, MODELS, HEADER
from decimal import Decimal

ID = MODELS['deepseek'][0]
LABEL = ID.split('/')[1]

def row(price='$1.30 / $0.10 cached', out='$2.60', ident=ID):
    return f'<tr><td><a href="/{ident}">{LABEL}</a></td><td>1024k</td><td>{price}</td><td>{out}</td><td>View more</td></tr>'

def table(*rows, header=HEADER):
    return html.fromstring('<table><thead><tr>' + ''.join(f'<th>{v}</th>' for v in header)
                           + '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')

def detail(unit='1M tokens', route='text-generation'):
    return html.fromstring(f'<main>Models <a href="/models?type={route}">Text Generation</a> deepseek-ai / '
        f'<div><div><h1>{LABEL}</h1></div></div> $1.30 in $2.60 out $0.10 cached / {unit} '
        '<table><tr><td>Flex</td><td>$1.04</td></tr></table></main>')

class DeepInfraTest(unittest.TestCase):
    def test_match_and_identical_duplicates(self):
        self.assertEqual(catalog_rate(table(row(),row()),ID),detail_rate(detail(),ID))
        self.assertEqual(detail_rate(detail(),ID),tuple(map(Decimal,('1.30','2.60','.10'))))
    def test_disagreeing_duplicates(self):
        with self.assertRaises(ValueError): catalog_rate(table(row(),row(out='$2.50')),ID)
    def test_promo_not_a_standard_quote(self):
        with self.assertRaises(ValueError): catalog_rate(table(row(price='$1.30 / $0.10 cached $1.00 / $0.08 cached')),ID)
    def test_ids_not_interchangeable(self):
        with self.assertRaises(ValueError): catalog_rate(table(row(ident='deepseek-ai/DeepSeek-V4-Pro')),ID)
    def test_non_token_catalog(self):
        with self.assertRaises(ValueError): catalog_rate(table(row(),header=[*HEADER[:2], '$ per image', *HEADER[3:]]),ID)
    def test_non_token_detail_or_wrong_output(self):
        for page in (detail(unit='image'),detail(route='text-to-image')):
            with self.assertRaises(ValueError): detail_rate(page,ID)
