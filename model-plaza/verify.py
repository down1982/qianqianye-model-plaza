import sys, re, json, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
url=sys.argv[1] if len(sys.argv)>1 else (Path.cwd()/'index.html').as_uri()
def payload(src,id):return re.search('id="'+id+r'">(.*?)</script>',src,re.S)[1]
base=Path('baseline.html').read_text();new=Path('index.html').read_text()
for id in ['data','group-price-data','official-data']:assert payload(base,id)==payload(new,id), id
assert sum(len(m['groups']) for m in json.loads(payload(new,'data'))['models'])==110
source=json.loads(Path('openrouter-public.json').read_text())['data']
markets={m['id']:m['pricing'] for m in source}
catalog=json.loads(payload(new,'mp-catalog'))
assert len(catalog['models'])==442
from decimal import Decimal
for m in catalog['models']:
 for i,k in enumerate(['prompt','completion','input_cache_read'],1):
  p=markets[m[0]].get(k)
  if m[i] is not None:assert Decimal(str(m[i]))==Decimal(str(p))*10**6, (m,k,p)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ.get('MP_CHROMIUM'),args=['--no-sandbox'])
 for width in [390,1440]:
  page=browser.new_page(viewport={'width':width,'height':880})
  errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto(url,wait_until='domcontentloaded')
  expect(page.locator('h1')).to_have_text('中转站定价看板')
  expect(page.locator('#mp-qian')).to_be_visible()
  assert page.locator('tr[data-model]').count()==110
  page.locator('#vendor button').filter(has_text='Anthropic').click()
  expect(page.locator('#group button').filter(has_text=re.compile('^grok$'))).to_be_disabled()
  page.get_by_role('link',name='跨站对比',exact=True).click()
  expect(page.locator('#mp-qian')).to_be_hidden()
  expect(page.locator('#mp-out')).to_contain_text('¥ / 百万 Token')
  expect(page.locator('#mp-out')).to_contain_text('US$ / 百万 Token')
  page.locator('#mp-query').fill('deepseek-v4-pro')
  rows=page.locator('#mp-out tbody tr')
  assert rows.count()==2
  assert all('deepseek/deepseek-v4-pro' in t for t in rows.all_text_contents())
  assert any('deepseek-官key' in t for t in rows.all_text_contents())
  page.locator('#mp-query').fill('not-a-real-model')
  expect(page.locator('#mp-out')).to_have_text('没有匹配的报价，请调整筛选。')
  page.get_by_role('link',name='OpenRouter',exact=True).first.click()
  expect(page.locator('#mp-out tbody tr')).to_have_count(70)
  page.locator('#mp-more').click()
  expect(page.locator('#mp-out tbody tr')).to_have_count(140)
  page.locator('#mp-query').fill('openai/gpt-6.2-sol')
  expect(page.locator('#mp-out').get_by_role('link',name='openai/gpt-6.2-sol',exact=True)).to_have_count(1)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
  page.go_back();expect(page.locator('[data-view=compare]')).to_have_attribute('aria-current','page')
  if url.startswith('file:'):
   page.goto(url+'?view=compare')
  else:
   page.goto(url+('&' if '?' in url else '?')+'view=compare')
  expect(page.locator('#mp-out')).to_contain_text('OpenRouter · US$ / 百万 Token')
  if len(sys.argv)==1: page.screenshot(path=f'compare-{width}.png')
  assert not errors,errors
  print(width, 'passed: legacy facets, 110 placements, compare exact ID/groups and currency, search, pagination, Back, deep link and viewport')
 browser.close()
