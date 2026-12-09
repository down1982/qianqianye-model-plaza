from pathlib import Path
import json,sys,re,os
from playwright.sync_api import sync_playwright,expect
base=Path('baseline.html').read_text(); actual=Path('index.html').read_text()
def p(raw,i):return re.search(r'id="'+i+r'">(.*?)</script>',raw,re.S)[1]
for key in ['data','official-data','group-price-data','mp-catalog']: assert p(base,key)==p(actual,key)
x=json.loads(p(actual,'mp-extra')); rows=x['rows']
assert [x['sources'][k]['models'] for k in ['aisz','relaxy','packy']]==[39,29,93]
assert len([r for r in rows if r['origin']=='packy' and r['ref']])==90
a=next(r for r in rows if r['origin']=='aisz' and r['id']=='gpt-6.2-sol' and r['group']=='gpt-1')
assert [t['p'][0] for t in a['tiers']]==['0.132','0.264']
assert '≤ 272000' in a['tiers'][0]['label'] and '> 272000' in a['tiers'][1]['label']
assert any(r['origin']=='relaxy' and r['id']=='gpt-6.2-sol' and len(r['tiers'])==2 for r in rows)
assert any(r['origin']=='relaxy' and r['id']=='deepseek-v4.1-flash' and '分时 ×2' in ' '.join(r['notes']) for r in rows)
assert {p['price'] for p in x['packages']}=={'129','249'}
assert len(set((r['origin'],r['id'],r['group']) for r in rows))==len(rows)
url=sys.argv[1] if len(sys.argv)>1 else (Path.cwd()/'index.html').as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('MP_CHROMIUM'),args=['--no-sandbox'])
 for width in [390,1440]:
  page=b.new_page(viewport={'width':width,'height':920})
  errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto(url,wait_until='domcontentloaded')
  expect(page.locator('#mp-heading')).to_have_text('首页总览')
  expect(page.locator('.dash-lane')).to_have_count(3);expect(page.locator('.dash-source-card')).to_have_count(2+len(x['sources']))
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
  if len(sys.argv)==1:page.screenshot(path=f'overview-{width}.png')
  page.locator('.dash-lane').filter(has_text='GPT 6.x').click()
  expect(page.locator('#mp-family')).to_have_value('gpt')
  page.locator('#mp-query').fill('gpt-6.2-sol')
  exact=page.locator('.dash-model').filter(has=page.get_by_text('gpt-6.2-sol',exact=True)).first
  expect(exact).to_contain_text('PackyAPI');expect(exact).to_contain_text('非实付报价')
  expect(exact).to_contain_text('站内额度');expect(exact).to_contain_text('272000 Token')
  expect(exact).to_contain_text('AIHubMix')
  page.locator('#mp-filter').select_option('aihubmix')
  expect(page.locator('#mp-out')).to_contain_text('Input ≤272K tokens')
  expect(page.locator('#mp-out')).to_contain_text('Input >272K tokens')
  expect(page.locator('#mp-out')).not_to_contain_text('PackyAPI')
  page.locator('#mp-site').select_option('aihubmix')
  expect(page.locator('#mp-heading')).to_have_text('AIHubMix')
  expect(page.locator('#mp-out')).to_contain_text('US$')
  expect(page.locator('#mp-count')).to_have_text('6 个模型 · 6 条来源／分组记录')
  page.locator('.dash-model').filter(has=page.get_by_text('claude-fable-5-2',exact=True)).locator('summary').click()
  expect(page.locator('#mp-out')).to_contain_text('缓存写 1 小时')
  page.locator('[data-view=compare]').click()
  page.locator('#mp-query').fill('gpt-6.2-sol')
  page.locator('#mp-filter').select_option('relaxy')
  expect(page.locator('#mp-out')).to_contain_text('272,001 Token')
  expect(page.locator('#mp-out')).not_to_contain_text('PackyAPI')
  page.locator('[data-view=image]').click()
  page.locator('#mp-query').fill('gpt-image-2')
  expect(page.locator('#mp-out')).to_contain_text('gpt-image-2')
  page.locator('[data-view=video]').click()
  page.locator('#mp-query').fill('gpt-image-2')
  expect(page.locator('#mp-out')).to_contain_text('没有匹配')
  page.locator('#mp-query').fill('MiniMax-H3')
  expect(page.locator('#mp-out')).to_contain_text('MiniMax-H3')
  expect(page.locator('#mp-out')).not_to_contain_text('MiniMax-H3-Image')
  page.locator('[data-view=domestic]').click()
  page.locator('#mp-family').select_option('step')
  expect(page.locator('#mp-out')).not_to_contain_text('Claude')
  page.locator('[data-view=packages]').click()
  expect(page.locator('.dash-plan')).to_have_count(2)
  expect(page.locator('.dash-plan')).to_contain_text(['¥129.00','¥249.00'])
  expect(page.locator('.dash-plan').first).to_contain_text('US$280 站内额度')
  page.locator('#mp-site').select_option('qianqianye')
  expect(page.locator('#mp-qian')).to_be_visible()
  assert page.locator('#mp-qian tr[data-model]').count()==110
  page.locator('#vendor button').filter(has_text='Anthropic').click()
  expect(page.locator('#group button').filter(has_text=re.compile('^grok$'))).to_be_disabled()
  page.go_back();expect(page.locator('#mp-heading')).to_have_text('套餐')
  assert not errors,errors
  print(width,'passed: home, station registry, GPT filtering, price conditions, distinct image/video, domestic, 2 packages, 110 unchanged legacy quotes and back navigation')
 b.close()
