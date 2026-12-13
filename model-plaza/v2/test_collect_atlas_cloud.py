import unittest
from collect_atlas_cloud import parse, PICKS

STAMP = '2026-12-13T11:01:00+00:00'

def fixture():
    def row(label, amount):
        cells = (label, '→', '/1M tokens', amount, amount, '-', 'View')
        return '<div class="price__tableRow">' + ''.join(f'<span>{v}</span>' for v in cells) + '</div>'
    return ''.join(
        f'<article><h3>{name}</h3><span>LLM</span><span>Billed by the token</span>'
        '<span>Our Price (USD)</span><span>per 1M tokens</span>'
        f'<a href="/pricing/models/calculator?model={model_id}">Calculate cost</a>'
        + row('Input tokens', '$0.30') + row('Output tokens', '$1.20')
        + row('Cache read', '$0.006' if name.endswith('1017') else '$0.03') + '</article>'
        for name, (model_id, _) in PICKS.items()
    )

class Atlas(unittest.TestCase):
    def test_exact_ids_and_variant_cache(self):
        result = parse(fixture(), STAMP)
        self.assertEqual([r['id'] for r in result['rows']], [v[0] for v in PICKS.values()])
        self.assertEqual(result['rows'][0]['tiers'][0]['p'], ['0.30','1.20','0.006',None])
        self.assertEqual(result['rows'][1]['tiers'][0]['p'][2], '0.03')

    def test_fail_closed(self):
        for orig, replacement in [('flash-1017">', 'flash-beta">'), ('/1M tokens','/image'),
                                  ('USD','EUR'), ('<span>-</span>', '<span>-20%</span>'),
                                  ('<span>Cache read</span>', '<span>Cache write</span>')]:
            with self.subTest(change=orig), self.assertRaises(ValueError):
                parse(fixture().replace(orig,replacement,1), STAMP)

    def test_ambiguous_card(self):
        with self.assertRaises(ValueError):
            parse(fixture()*2, STAMP)
