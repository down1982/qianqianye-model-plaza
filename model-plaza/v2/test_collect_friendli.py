import unittest
from collect_friendli import BASE, IDS, parse


def fixture(model=IDS[0], rates=(('Input','$1.4'),('Output','$4.4')), unit='/ 1M tokens',
            modality='Text', badge=''):
    lines = ''.join(f'<div><p>{label}</p><p><span>{price}</span><span>{unit}</span></p></div>'
                    for label, price in rates)
    return f'''<html><head><link rel="canonical" href="{BASE+model}"></head><body>
        <div><p>Output Modalities</p><span class="badge-label">{modality}</span></div>
        <div><div><p>Pricing - Model APIs</p>{badge}</div>{lines}</div></body></html>'''


class FriendliTests(unittest.TestCase):
    def test_cache_absent_is_unknown(self):
        self.assertEqual(parse(fixture(),IDS[0])['tiers'][0]['p'],['1.4','4.4',None,None])

    def test_reject_wrong_id_unit_or_modality(self):
        cases=[fixture(model=IDS[1]),fixture(unit='/ 1K tokens'),fixture(modality='Image')]
        for markup in cases:
            with self.assertRaises(ValueError):
                parse(markup,IDS[0])

    def test_duplicates_and_missing_output(self):
        for rates in ((('Input','$1.4'),), (('Input','$1.4'),('Output','$4.4'),('Output','$4.5'))):
            with self.assertRaises(ValueError):
                parse(fixture(rates=rates),IDS[0])

    def test_promotion_requires_exact_discount(self):
        pairs=(('Input','<i>$1.26</i><b>$1.4</b>'),('Output','<i>$3.96</i><b>$4.4</b>'),
               ('Cached Input','<i>$0.234</i><b>$0.26</b>'))
        markup=fixture(IDS[1],pairs,badge='<span class="badge-label">10% OFF</span>')
        tiers=parse(markup,IDS[1])['tiers']
        self.assertEqual([t['p'] for t in tiers],[['1.26','3.96','0.234',None],
                                                  ['1.4','4.4','0.26',None]])
        with self.assertRaises(ValueError):
            parse(markup.replace('$1.26','$1.25'),IDS[1])
