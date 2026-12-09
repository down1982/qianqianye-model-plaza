import unittest
from lxml import html
from collect_relay_public import amount, fly_crosscheck, live_usd, si_tiers

def cells(*parts):
    return [html.fromstring('<div>'+a+'</div>') for a in parts]

def c(label,value):
    return f'<span>{label}</span><span>{value}</span>'

class PublicRelayTests(unittest.TestCase):
    def test_stamped_benchmark_is_not_price(self):
        self.assertEqual(live_usd(html.fromstring('<td><span>$0.018</span><s>$0.1</s></td>')),'0.018')

    def test_not_inferred_price(self):
        self.assertIsNone(amount('-', '¥'))
        with self.assertRaises(ValueError):
            amount('$0.2', '¥')

    def test_source_crosscheck_rejects_stale_disagreement(self):
        root=html.fromstring('<table><tr><td><a href="/models/gpt-6.2-sol">Sol</a></td><td><span>$0.36</span></td><td><span>$1.8</span></td></tr></table>')
        fly_crosscheck(root,'gpt-6.2-sol',[{'p':['0.36','1.80']}])
        with self.assertRaisesRegex(ValueError,'conflict'):
            fly_crosscheck(root,'gpt-6.2-sol',[{'p':['0.5','2.5']}])

    def test_time_condition_and_cache(self):
        label='费用发生时段: 2点～8点'
        rows=si_tiers(cells(c(label,'¥ 1.00'),c(label,'¥ 4.00'),c(label,'¥ 0.02')))
        self.assertEqual(rows,[{'label':'北京时间 2点～8点','p':['1.00','4.00','0.02',None]}])

    def test_missing_cache_on_tiers_is_not_a_disagreement(self):
        a='输入 [0, 128k)';b='输入 [128k, +∞)'
        tiers=si_tiers(cells(c(a,'¥ 0.40'),c(a,'¥ 3.20'),c('','-'),c(b,'¥ 1.60'),c(b,'¥ 12.80'),c('','-')))
        self.assertEqual(tiers[1]['p'],['1.60','12.80',None,None])

    def test_mixed_tiers_rejected(self):
        with self.assertRaisesRegex(ValueError,'Mismatched'):
            si_tiers(cells(c('A','¥ 1.00'),c('B','¥ 2.00'),c('A','¥ 0.05')))
