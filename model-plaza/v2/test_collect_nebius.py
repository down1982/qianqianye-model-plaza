import unittest
from collect_nebius import BASE, extract, sunset

KEY='zai-org/GLM-5.4'
TITLE='GLM-5.4'
RATES='<dl><div><dt>1M Input</dt><dd>$1.40</dd></div><div><dt>1M Output</dt><dd>$4.40</dd></div><div><dt>1M Cached</dt><dd>$0.26</dd></div></dl>'

def doc(main=RATES, base=RATES, target=KEY, tier='Base flavor', heading=TITLE):
    return f'<html><head><link rel="canonical" href="{BASE+target}"></head><body><h1>{heading}</h1><div class="ModelDetail_heroEndpoint__x"><b>Public endpoint</b>{main}</div><div class="ModelDetail_flavor__x"><b>{tier}</b>{base}</div><p>Dedicated from $99.00 per minute</p></body></html>'

class NebiusTests(unittest.TestCase):
    def test_precise_public_base(self):
        self.assertEqual(extract(doc(),KEY,TITLE),['1.40','4.40','0.26',None])
    def test_fast_alias_cannot_match(self):
        with self.assertRaises(ValueError): extract(doc(target=KEY+'-fast'),KEY,TITLE)
    def test_fast_flavor_cannot_substitute_base(self):
        with self.assertRaises(ValueError): extract(doc(tier='Fast flavor'),KEY,TITLE)
    def test_sku_title_changed(self):
        with self.assertRaises(ValueError): extract(doc(heading='GLM-5.4 Fast'),KEY,TITLE)
    def test_visible_cards_disagree(self):
        with self.assertRaises(ValueError): extract(doc(base=RATES.replace('$4.40','$5.40')),KEY,TITLE)
    def test_missing_cached(self):
        with self.assertRaises(ValueError): extract(doc(main=RATES.replace('1M Cached','1M New')),KEY,TITLE)
    def test_currency_gate(self):
        with self.assertRaises(ValueError): extract(doc(main=RATES.replace('$1.40','¥1.40')),KEY,TITLE)
    def test_deprecation_replacement_is_not_removed(self):
        self.assertEqual(sunset('# Model Deprecations: December 2026\nDecember 21, 2026\n| [`a/b`](x) | [`zai-org/GLM-5.4`](y) |'),{'a/b'})
    def test_no_notice_fails_closed(self):
        with self.assertRaises(ValueError): sunset('unrelated page')
