from collect_aihubmix import parse
import unittest

def page(row, headers=('Tier','Input','Output','Cache Read','Cache Write 1 Hour'), ident='gpt-6.2-sol'):
    return f'<code>{ident}</code><table><tr>'+''.join(f'<th>{c}</th>' for c in headers)+'</tr>'+row+'</table>'

def tr(*values):
    return '<tr>'+''.join(f'<td>{c}</td>' for c in values)+'</tr>'

class PublicPrices(unittest.TestCase):
    def test_keeps_two_tiers(self):
        r=parse('gpt-6.2-sol',page(tr('≤272K','$2/M tokens','$10/M tokens','-','$4/M tokens')+tr('>272K','$4/M tokens','$15/M tokens','$0.2/M tokens','$8/M tokens')))
        self.assertEqual([a['p'][0] for a in r['tiers']],['2','4'])
        self.assertEqual(r['tiers'][0]['p'][2],None)
        self.assertEqual(r['tiers'][1]['extra'],{'缓存写 1 小时':'8'})

    def test_unlisted_is_not_zero(self):
        r=parse('gpt-6.2-sol',page(tr('Standard','$0/M tokens','$10/M tokens','—','-')))
        self.assertEqual(r['tiers'][0]['p'],['0','10',None,None])

    def test_non_token_not_silently_relabelled(self):
        with self.assertRaisesRegex(ValueError,'unknown USD'):
            parse('gpt-6.2-sol',page(tr('Standard','$2/request','$10/M tokens','-','-')))

    def test_wrong_model_rejected(self):
        with self.assertRaisesRegex(ValueError,'model ID'):
            parse('gpt-6.2-astra',page(tr('Standard','$2/M tokens','$10/M tokens','-','-')))

    def test_duplicate_tier_rejected(self):
        row=tr('Standard','$2/M tokens','$10/M tokens','-','-')
        with self.assertRaisesRegex(ValueError,'duplicate'):
            parse('gpt-6.2-sol',page(row+row))

    def test_rates_cannot_be_guessed(self):
        with self.assertRaisesRegex(ValueError,'missing input/output'):
            parse('gpt-6.2-sol',page(tr('Standard','—','$10/M tokens','-','-')))

if __name__=='__main__':
    unittest.main()
