from pathlib import Path
import json,sys,re,os
from playwright.sync_api import sync_playwright,expect
from token_scope import qualified,NON_TEXT
actual=Path('index.html').read_text()
def data(raw,key): return json.loads(re.search(r'id="'+key+r'">(.*?)</script>',raw,re.S)[1])
q=data(actual,'data'); x=data(actual,'mp-extra'); cat=data(actual,'mp-catalog'); groups=data(actual,'group-price-data')
assert len(q['models'])==42 and all(m['kind']=='token' and not NON_TEXT.search(m['name']) for m in q['models'])
assert all(qualified(r) for r in x['rows']) and 'packages' not in x
assert all(not NON_TEXT.search(r[0]) for r in cat['models'])
assert all(groups['groups'][g][m['name']] is not None for m in q['models'] for g in m['groups'])
img=[r for r in x['rows'] if r.get('media')=='image']
assert any(r['modelId']=='openai/gpt-5.4-image-2' and [float(i) for i in r['tiers'][0]['p'][:2]]==[8,30] for r in img)
assert any(r['modelId']=='google/gemini-3.1-flash-image' and float(r['tiers'][0]['p'][1])==60 and r['tiers'][0]['p'][0] is None for r in img)
if Path('../../old-index.html').exists():
 old=Path('../../old-index.html').read_text(); orig=data(old,'group-price-data')
 previous_official=data(old,'official-data')
 current_official=data(actual,'official-data')
 assert all(current_official[k]==previous_official[k] for k in ('asOf','sources','models')) if 'exact' not in previous_official else previous_official==current_official
 assert all(orig['groups'][g][m]==price for g,rows in groups['groups'].items() for m,price in rows.items())
 original={(r['origin'],r['id'],r['group']):r for r in data(old,'mp-extra')['rows']}
 current={(r["origin"],r["id"],r["group"]):r for r in x["rows"]}
 assert all(current[key]==row for key,row in original.items())
 assert all(original[r['origin'],r['id'],r['group']]==r for r in x['rows'] if (r['origin'],r['id'],r['group']) in original)

url=sys.argv[1] if len(sys.argv)>1 else (Path.cwd()/'index.html').as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('MP_CHROMIUM'),args=['--no-sandbox'])
 for width in [390,1440]:
  page=b.new_page(viewport={'width':width,'height':920})
  errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
  site=lambda k:page.locator(f'#station-sites [data-station="{k}"]')
  chip=lambda k:page.locator(f'#vendor button[data-value="{k}"]')
  kind=lambda k:page.locator(f'#kind button[data-value="{k}"]')
  grid=page.locator('#results')
  page.goto(url+'?view=qianqianye',wait_until='domcontentloaded')
  expect(page.locator('#mp-qian .filters .filter')).to_have_count(4)
  expect(page.locator('#group,#protocol,#rate,[data-view=packages],[data-view=video]')).to_have_count(0)
  expect(kind('text')).to_be_enabled()
  expect(kind('image')).to_be_disabled()
  latest=page.locator('#latest')
  expect(latest).to_be_checked()
  claude=grid.locator('table').first.locator('tr[data-model] .id')
  expect(claude).to_have_text(['claude-fable-5-2','claude-opus-5-5','claude-sonnet-5-5','claude-haiku-5-5'])
  expect(grid.locator('.legacy-row,.fold-button,tr[data-model][hidden]')).to_have_count(0)
  expect(grid).not_to_contain_text('claude-opus-4-8')
  latest.uncheck()
  expect(grid.locator('tr[data-model]')).to_have_count(sum(len(m['groups']) for m in q['models']))
  expect(claude).to_have_count(13)
  expect(grid.locator('tr[data-model]:not(:visible)')).to_have_count(0)
  latest.check()
  for k in ['qianqianye',*x['sources'],'openrouter']:
   if k!='qianqianye':site(k).click()
   expect(site(k)).to_have_attribute('aria-current','true')
   expect(page.locator('#vendor button')).to_have_count(11)
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
  if 'hyperbolic' in x['sources']:
   site('hyperbolic').click()
   expect(kind('image')).to_be_disabled()
   row=grid.locator('tr[data-model]')
   expect(row).to_have_count(1)
   expect(row).to_contain_text('glm-5.3-flash')
   expect(row).to_contain_text('Flux')
   for i, rate in enumerate(('US$0.15','US$0.50','US$0.03')):
    expect(row.locator('td.price').nth(i)).to_have_text(rate)
   page.reload(wait_until='domcontentloaded')
   expect(site('hyperbolic')).to_have_attribute('aria-current','true')
  if 'parasail' in x['sources']:
   site('parasail').click()
   expect(grid.locator('tr[data-model]')).to_have_count(3)
   expect(kind('image')).to_be_disabled()
   for ident, rates in {
    'parasail-kimi-k31-pro': ('US$2.00','US$10.00','US$0.20'),
    'parasail-glm-53-flash': ('US$0.15','US$0.50','US$0.03'),
    'parasail-minimax-m31-flash': ('US$0.15','US$0.60','US$0.015'),
   }.items():
    row=grid.locator('tr[data-model]').filter(has_text=re.compile(re.escape(ident),re.I))
    expect(row).to_have_count(1)
    for i, rate in enumerate(rates): expect(row.locator('td.price').nth(i)).to_have_text(rate)
   chip('Moonshot').click()
   expect(grid.locator('tr[data-model]')).to_have_count(1)
   page.reload(wait_until='domcontentloaded')
   expect(site('parasail')).to_have_attribute('aria-current','true')
   expect(grid.locator('tr[data-model]')).to_have_count(1)
   chip('Moonshot').click()
  if 'inference-net' in x['sources']:
   site('inference-net').click()
   expect(grid.locator('tr[data-model]')).to_have_count(3)
   expect(kind('image')).to_be_disabled()
   for ident, rates in {
    'moonshotai/kimi-k3.1-pro': ('US$1.80','US$9.00','US$0.198'),
    'deepseek-v4.1-flash-1017': ('US$0.08','US$0.635','US$0.007'),
    'glm-5.3-flash': ('US$0.10','US$0.28','US$0.023'),
   }.items():
    row=grid.locator('tr[data-model]').filter(has_text=re.compile(re.escape(ident),re.I))
    expect(row).to_have_count(1)
    for i, rate in enumerate(rates): expect(row.locator('td.price').nth(i)).to_have_text(rate)
   expect(grid).not_to_contain_text('cyber')
   chip('Moonshot').click()
   expect(grid.locator('tr[data-model]')).to_have_count(1)
   page.reload(wait_until='domcontentloaded')
   expect(site('inference-net')).to_have_attribute('aria-current','true')
   expect(grid.locator('tr[data-model]')).to_have_count(1)
   chip('Moonshot').click()
  if 'cloudflare' in x['sources']:
   site('cloudflare').click()
   expect(grid.locator('tr[data-model]')).to_have_count(3)
   expect(page.locator('#station-notice')).to_contain_text('另收 5%')
   expect(page.locator('#station-notice')).to_contain_text('US$105')
   expect(kind('image')).to_be_disabled()
   for name, prices in {
    'claude-fable-5.2': ('US$8.00','US$40.00','US$0.20','US$10.00'),
    'gemini-4-neon': ('US$3.00','US$15.00','US$0.15'),
    'gpt-6.2-sol': ('US$2.00','US$10.00','US$0.10','US$4.00','US$15.00','US$0.20','US$2.50','US$5.00','＞272K'),
   }.items():
    row=grid.locator('tr[data-model]').filter(has_text=re.compile(re.escape(name), re.I))
    expect(row).to_have_count(1)
    for price in prices: expect(row).to_contain_text(price)
   page.reload(wait_until='domcontentloaded')
   expect(site('cloudflare')).to_have_attribute('aria-current','true')
  if 'groq' in x['sources']:
   site('groq').click()
   expect(grid.locator('tr[data-model]')).to_have_count(2)
   expect(kind('image')).to_be_disabled()
   for suffix,prices in (('120b',('US$0.33','US$0.71','US$0.17')),('20b',('US$0.17','US$0.36','US$0.09'))):
    row=grid.locator('tr[data-model]').filter(has_text=re.compile('gpt-oss-'+suffix,re.I))
    expect(row).to_have_count(1)
    for price in prices: expect(row).to_contain_text(price)
   page.reload(wait_until='domcontentloaded')
   expect(site('groq')).to_have_attribute('aria-current','true')
  if 'together' in x['sources']:
   site('together').click()
   expect(grid.locator('tr[data-model]')).to_have_count(5)
   for model, prices in {
    'deepseek-v4.1-flash-1017': ('US$0.30','US$1.20','US$0.006'),
    'glm-5.3': ('US$1.26','US$3.96','US$0.234'),
    'kimi-k3.1-pro': ('US$2.00','US$10.00','US$0.20'),
    'minimax-m3.1-flash': ('US$0.15','US$0.60','US$0.015'),
    'step-5': ('US$1.00','US$2.70','US$0.10'),
   }.items():
    row=grid.locator("tr[data-model]").filter(has_text=re.compile(re.escape(model), re.I))
    for price in prices: expect(row).to_contain_text(price)
   expect(grid).not_to_contain_text('qwen4-max')
   expect(kind('image')).to_be_disabled()
  if 'fireworks' in x['sources']:
   site('fireworks').click()
   expect(kind('image')).to_be_disabled()
   expect(grid.locator('tr[data-model]')).to_have_count(2)
   for name, prices in {'kimi-k3p1-pro': ('US$2.00','US$10.00','US$0.20'),
                        'glm-5p3-flash': ('US$0.15','US$0.50','US$0.03')}.items():
    row=grid.locator('tr[data-model]').filter(has_text=name)
    for i,price in enumerate(prices): expect(row.locator('td.price').nth(i)).to_contain_text(price)
   chip('Moonshot').click()
   expect(grid.locator('tr[data-model]')).to_have_count(1)
   expect(grid).to_contain_text('accounts/fireworks/models/kimi-k3p1-pro')
   chip('Moonshot').click()
  if 'sambanova' in x['sources']:
   site('sambanova').click()
   expect(kind('image')).to_be_disabled()
   expect(grid.locator('tr[data-model]')).to_have_count(4)
   for ident, prices in {
    'GLM-5.3': ('US$2.80','US$8.80'),
    'MiniMax-M3.1-Flash': ('US$0.30','US$1.20'),
    'gemma-4-31B-it': ('US$0.38','US$1.15'),
    'gpt-oss-120b': ('US$0.22','US$0.59'),
   }.items():
    row=grid.locator('tr[data-model]').filter(has_text=ident.lower())
    for i,price in enumerate(prices): expect(row.locator('td.price').nth(i)).to_contain_text(price)
    expect(row.locator('td.price').nth(2)).to_have_text({'GLM-5.3':'US$0.14','MiniMax-M3.1-Flash':'US$0.03'}.get(ident,'—'))
   chip('MiniMax').click(); chip('智谱').click()
   expect(grid.locator('tr[data-model]')).to_have_count(2)
   page.reload()
   expect(grid.locator('tr[data-model]')).to_have_count(2)
   chip('MiniMax').click(); chip('智谱').click()
  if 'cerebras' in x['sources']:
   site('cerebras').click()
   expect(kind('image')).to_be_disabled()
   expect(grid.locator('tr[data-model]')).to_have_count(2)
   for ident, ps in {'gpt-oss-120b': ('US$0.35','US$0.75','—'), 'qwen-3.8-27b': ('US$0.99','US$1.49','—')}.items():
    row=grid.locator('tr[data-model]').filter(has_text=ident)
    for i, price in enumerate(ps): expect(row.locator('td.price').nth(i)).to_have_text(price)
    expect(row).to_contain_text('Developer Tier')
   chip('阿里巴巴').click()
   expect(grid.locator('tr[data-model]')).to_have_count(1)
   page.reload()
   expect(grid.locator('tr[data-model]')).to_have_count(1)
   chip('阿里巴巴').click()
  if 'nebius' in x['sources']:
   site('nebius').click()
   expect(kind('image')).to_be_disabled()
   expect(grid.locator('tr[data-model]')).to_have_count(3)
   for ident, prices in {
    'zai-org/GLM-5.4': ('US$1.40','US$4.40','US$0.26'),
    'moonshotai/Kimi-K3.1-Pro': ('US$2.00','US$10.00','US$0.20'),
    'deepseek-ai/DeepSeek-V4.1-Flash-1017': ('US$0.30','US$1.20','US$0.006'),
   }.items():
    row=grid.locator('tr[data-model]').filter(has_text=ident)
    for i,price in enumerate(prices): expect(row.locator('td.price').nth(i)).to_contain_text(price)
    expect(row).to_contain_text('不含 Fast、独享部署或账户折扣')
   chip('智谱').click(); chip('Moonshot').click()
   expect(grid.locator('tr[data-model]')).to_have_count(2)
   expect(grid).not_to_contain_text('deepseek-ai/DeepSeek-V4.1-Flash-1017')
   page.reload()
   expect(grid.locator('tr[data-model]')).to_have_count(2)
   chip('智谱').click(); chip('Moonshot').click()
  if 'chutes' in x['sources']:
   site('chutes').click()
   expect(kind('image')).to_be_disabled()
   expect(grid.locator('tr[data-model]')).to_have_count(3)
   for ident, prices in {
    'deepseek-ai/DeepSeek-V4.1-Flash-1017': ('US$0.30','US$1.20','US$0.03'),
    'zai-org/GLM-5.3': ('US$1.225','US$3.85','US$0.245'),
    'Qwen/Qwen3.8-Max-0902': ('US$2.00','US$6.00','US$0.25'),
   }.items():
    row=grid.locator('tr[data-model]').filter(has_text=ident)
    for i, price in enumerate(prices): expect(row.locator('td.price').nth(i)).to_contain_text(price)
   chip('智谱').click();chip('阿里巴巴').click()
   expect(grid.locator('tr[data-model]')).to_have_count(2)
   expect(grid).not_to_contain_text('deepseek-ai/DeepSeek-V4.1-Flash-1017')
   chip('智谱').click();chip('阿里巴巴').click()
  page.goto(url+'?view=aihubmix&vendor=Google&type=text')
  expect(chip('Google')).to_have_attribute('aria-pressed','true')
  expect(kind('text')).to_have_attribute('aria-pressed','true')
  expect(grid.locator('tr[data-model]')).to_have_count(2)
  for ident, official, relay in [
   ('gemini-4-carbon', ('$4.00','$20.00','$0.20'),('US$4.40','US$22.00','US$0.22')),
   ('gemini-4-neon', ('$3.00','$15.00','$0.15'),('US$3.30','US$16.50','US$0.165')),
  ]:
   row=grid.locator('tr[data-model]').filter(has_text=ident)
   for amount in official: expect(row.locator('td.official-price')).to_contain_text(amount)
   for i,amount in enumerate(relay): expect(row.locator('td.price').nth(i)).to_contain_text(amount)
   expect(row.locator('td.official-price a')).to_have_attribute('href','https://aistudio.google.com/docs/pricing#'+ident)
  site('vercel').click()
  expect(grid.locator('td.official-price')).to_contain_text('Gemini Developer API')
  site('deepinfra').click()
  expect(grid.locator('tr[data-model]')).to_have_count(0)
  page.locator('#reset').click()
  if 'deepinfra' in x['sources']:
   site('deepinfra').click()
   expect(grid.locator('tr[data-model]')).to_have_count(2)
   for model, prices in {
    'deepseek-v4-pro-0813': ('US$1.30','US$2.60','US$0.10'),
    'glm-5.3-flash': ('US$0.15','US$0.50','US$0.03'),
   }.items():
    row=grid.locator('tr[data-model]').filter(has_text=re.compile(re.escape(model), re.I))
    for price in prices: expect(row).to_contain_text(price)
   expect(kind('image')).to_be_disabled()
   chip('DeepSeek').click();expect(grid.locator('tr[data-model]')).to_have_count(1)
   chip('DeepSeek').click()
  site('qianqianye').click()
  chip('Anthropic').click();chip('OpenAI').click();kind('text').click()
  site('requesty').click()
  for k in ('Anthropic','OpenAI'):expect(chip(k)).to_have_attribute('aria-pressed','true')
  expect(kind('text')).to_have_attribute('aria-pressed','true')
  page.locator('#q').fill('gpt-6.2-sol')
  for phrase in ('US$2.10','US$4.20','输入 > 272,000 Token'):expect(grid).to_contain_text(phrase)
  site("vercel").click()
  for phrase in ("US$2.00","US$4.00","输入 > 272,000 Token"):expect(grid).to_contain_text(phrase)
  site('packy').click()
  expect(grid.locator('tr[data-model]')).to_have_count(0)
  expect(page.locator('#station-notice')).to_contain_text('未给出可核实的精确 Token 实价')
  page.go_back()
  expect(kind('text')).to_have_attribute('aria-pressed','true')
  site('openrouter').click()
  page.locator('#reset').click()
  kind('image').click();expect(grid).to_contain_text('百万图像 Token')
  for model in ('gemini-3.1-flash-image','gpt-5.4-image-2'):expect(grid).to_contain_text(model)
  for amount in ('US$8.00','US$30.00','US$60.00'):expect(grid).to_contain_text(amount)
  expect(grid).not_to_contain_text('claude-')
  expect(grid.locator('tr[data-model]')).to_have_count(len(img))
  page.reload();expect(kind('image')).to_have_attribute('aria-pressed','true')
  site('novita').click()
  expect(kind('image')).to_have_attribute('aria-pressed','true')
  expect(grid.locator('tr[data-model]')).to_have_count(0)
  kind('image').click();expect(grid).to_contain_text('glm-5.3-flash')
  site('models').click()
  batch=lambda k:page.locator(f'#presets [data-batch="{k}"]')
  batch('image').click()
  expect(grid).to_contain_text('百万图像 Token')
  expect(grid.locator('[data-origin=packy]')).to_have_count(0)
  expect(grid.locator('.dash-model')).to_have_count(2)
  page.locator('#multi').check()
  expect(grid.locator('.dash-model')).to_have_count(0) # Two providers, still one station.
  expect(grid.locator('#include-older')).to_have_count(0)
  page.goto(url+'?view=video');expect(page.locator('#mp-heading')).to_have_text('站点总览')
  # Enter through a station card and preserve the search separately from the exact ID.
  page.locator('.dash-source-card[href="?view=aihubmix"]').click()
  chip('OpenAI').click();chip('Google').click();kind('text').click()
  search=page.locator('#q')
  search.fill('6.2 sol')
  expect(page).to_have_url(re.compile(r'[?&]q=6\.2\+sol$'))
  before=page.url
  grid.locator('.compare-link').click()
  detail=page.locator('#comparison')
  expect(detail.locator('h2')).to_have_text('gpt-6.2-sol')
  expect(detail.locator('.compare-official')).to_contain_text('Standard · ≤272K')
  expect(detail.locator('[data-origin=qianqianye]')).to_have_count(2)
  for text in ('公开报价 · USD','公开报价 · CNY','站内额度 · USD','含 5% 估算','12 小时缓存写入'):
   expect(detail).to_contain_text(text)
  requesty=detail.locator('[data-origin=requesty]')
  detail.locator('#jump-station').select_option('requesty')
  expect(requesty).to_be_in_viewport()
  expect(requesty.locator('a')).to_be_focused()
  expect(requesty.locator('.compare-tier')).to_have_count(2)
  long=requesty.locator('.compare-tier').last
  expect(long).to_contain_text('输入 > 272,000 Token')
  expect(long.locator('b')).to_have_text(['US$4.20','US$15.75','—','—'])
  requesty.locator('summary').click()
  expect(requesty.locator('details')).to_contain_text('上游原费率')
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  shared=page.url
  page.context.grant_permissions(['clipboard-read','clipboard-write'])
  detail.locator('#copy-comparison').click()
  expect(detail.locator('#copy-comparison')).to_have_text('已复制链接')
  assert page.evaluate('navigator.clipboard.readText()')==shared
  page.reload();expect(detail.locator('h2')).to_have_text('gpt-6.2-sol')
  page.go_back();expect(page).to_have_url(before)
  expect(search).to_have_value('6.2 sol')
  for v in ('OpenAI','Google'):expect(chip(v)).to_have_attribute('aria-pressed','true')
  expect(kind('text')).to_have_attribute('aria-pressed','true')
  page.go_forward();expect(page).to_have_url(shared)
  detail.locator('.compare-tools a').click()
  expect(search).to_have_value('6.2 sol')
  search.fill('gemini-4-neon');grid.locator('.compare-link').click()
  expect(detail.locator('.compare-official a')).to_have_attribute('href','https://aistudio.google.com/docs/pricing#gemini-4-neon')
  expect(detail).not_to_contain_text('gemini-4-neon-high')
  for field,bad in [('model=gpt-6.2-sol','model=missing'),('maker=OpenAI','maker=Google'),('media=text','media=image')]:
   page.goto(shared.replace(field,bad))
   expect(detail.locator('.empty')).to_be_visible()
   expect(detail.locator('article')).to_have_count(0)
  page.goto(url+'?view=fireworks&q=glm-5p3-flash')
  grid.locator('.compare-link').click()
  expect(detail.locator('h2')).to_have_text('glm-5.3-flash')
  expect(detail.locator('[data-origin=hyperbolic]')).to_have_count(1)
  expect(detail.locator('[data-origin=parasail]')).to_have_count(0)
  expect(detail).not_to_contain_text('glm-5.3-flash:batch')
  page.goto(url+'?view=openrouter&type=image&q=gemini-3.1-flash-image')
  grid.locator('.compare-link').first.click()
  expect(detail).to_contain_text('仅此站')
  expect(detail.locator('#jump-station')).to_have_count(0)
  expect(detail).to_contain_text('百万图像 Token')
  expect(detail.locator('.compare-tier').first.locator('b')).to_have_text(['—','US$60.00','—','—'])
  print(width,'passed: exact comparison, tiers, credits, official quote, clipboard, history, unknown IDs and image units')
  # Only the overview and the shared quote view are pages. Presets edit real series selections.
  page.goto(url,wait_until='domcontentloaded')
  expect(page.locator('.mp-nav a')).to_have_text(['总览','模型报价'])
  expect(page.locator('.dash-source-card')).to_have_count(len(x['sources'])+2)
  expect(page.locator('#mp-qian')).to_be_hidden()
  page.locator('#mp-datasources summary').click()
  expect(page.locator('#mp-source-list')).to_contain_text(q['asOf'])
  page.keyboard.press('Escape')
  expect(page.locator('#mp-source-list')).to_be_hidden()
  # The real Claude entry shows whole families without treating variant IDs as one quote.
  page.locator('.dash-lane[href="?view=models&pick=claude"]').click()
  families=grid.locator('.model-family')
  cards=grid.locator('.dash-model')
  expect(families.locator('h2')).to_have_text(['Claude Fable 5.2','Claude Opus 5.5','Claude Sonnet 5.5','Claude Haiku 5.5'])
  expect(page.locator('#mp-more')).to_be_hidden()
  expect(cards).to_have_count(14)
  expect(grid.locator('.dash-model[open]')).to_have_count(0)
  for index,(size,quotes) in enumerate([(4,9),(4,13),(3,8),(3,7)]):
   family=families.nth(index)
   expect(family.locator('.family-info small')).to_have_text(f'{size} 个型号 · {quotes} 条报价')
   expect(family.locator('.dash-model')).to_have_count(size)
   expect(family.locator('article')).to_have_count(quotes)
  fable=families.first
  expect(fable.locator('summary strong')).to_have_text(['claude-fable-5-2','claude-fable-5.2','anthropic/claude-fable-5.2','claude-fable-5.2:batch'])
  expect(fable.locator('.site-total')).to_have_text(['4 站','3 站','1 站','1 站'])
  batch_row=fable.locator('.dash-model').last
  batch_row.locator('summary').first.press('Enter')
  expect(batch_row.locator('article')).to_have_count(1)
  batch_row.locator('.compare-link').click()
  expect(detail.locator('h2')).to_have_text('claude-fable-5.2:batch')
  expect(detail.locator('article[data-origin=openrouter]')).to_have_count(1)
  detail.locator('.compare-tools a').click()
  expect(batch_row.locator('.compare-link')).to_be_focused()
  latest.uncheck()
  expect(fable.locator('.version-heading')).to_have_text(['版本 5.2','版本 5.1','版本 5'])
  expect(cards).to_have_count(48)
  latest.check()
  expect(fable.locator('.version-heading')).to_have_count(0)
  expect(cards).to_have_count(14)
  expect(grid).not_to_contain_text('claude-opus-4-8')
  search.fill('claude-opus-5-5-high')
  expect(families).to_have_count(1)
  expect(grid.locator('.dash-model[open]>summary strong')).to_have_text('claude-opus-5-5-high')
  expect(grid.locator('.site-names')).to_have_text('千千叶')
  # The compact header must not change the four-column layout of nested prices.
  price_row=grid.locator('.compare-tier').first
  expect(price_row).to_be_visible()
  assert price_row.evaluate("""tier=>{
    const cells=Array.from(tier.querySelectorAll('span')).slice(0,4);
    return cells.length===4 && new Set(cells.map(el=>el.offsetTop)).size===1;
  }""")
  print(width,'passed: overview → 4 Claude families, 14 IDs, 37 quotes, keyboard, alternate routes, version headings and single-result expansion')
  page.locator('.mp-nav [data-view=models]').click()
  expect(page.locator('#mp-other')).to_be_hidden()
  expect(grid.locator('.dash-model>summary strong').first).to_have_text('claude-fable-5-2')
  assert grid.bounding_box()['y']<370
  batch('compare').click()
  series=lambda k:page.locator(f'#series-list [data-series="{k}"]')
  picked=page.locator('#series-list [data-series][aria-pressed=true]')
  expect(picked).to_have_count(12)
  batch('domestic').click();batch('image').click()
  expect(picked).to_have_count(20)
  expect(page).to_have_url(re.compile(r'view=models&pick=compare%2Cdomestic%2Cimage$'))
  page.locator('#choose-series').click()
  series('opus').click()
  expect(batch('compare')).to_have_attribute('aria-pressed','mixed')
  expect(series('opus')).to_have_attribute('aria-pressed','false')
  expect(picked).to_have_count(19)
  partial=page.url
  page.reload()
  expect(picked).to_have_count(19)
  page.go_back();expect(picked).to_have_count(20)
  page.go_forward();expect(page).to_have_url(partial)
  expect(picked).to_have_count(19)
  batch('all').click();expect(picked).to_have_count(0)
  page.locator('#choose-series').click()
  series('opus').click();series('sonnet').click()
  expect(page).to_have_url(re.compile(r'pick=opus%2Csonnet$'))
  site('qianqianye').click()
  expect(picked).to_have_count(2)
  expect(claude).to_have_text(['claude-opus-5-5','claude-sonnet-5-5'])
  expect(grid).to_contain_text('claude-opus-5-5-high')
  page.locator('#multi').check()
  expect(grid).not_to_contain_text('claude-opus-5-5-high')
  expect(claude).to_have_count(2)
  page.locator('#multi').uncheck()
  search.fill('claude-opus-4-8')
  expect(grid.locator('tr[data-model]')).to_have_count(0)
  expect(grid).not_to_contain_text('claude-opus-4-8')
  grid.locator('#include-older').click()
  expect(latest).not_to_be_checked()
  expect(grid.locator('tr[data-model] .id')).to_have_text(['claude-opus-4-8'])
  page.reload()
  expect(picked).to_have_count(2)
  expect(latest).not_to_be_checked()
  grid.locator('.compare-link').click()
  expect(detail.locator('h2')).to_have_text('claude-opus-4-8')
  detail.locator('.compare-tools a').click()
  expect(grid.locator('.compare-link')).to_be_focused()
  expect(search).to_have_value('claude-opus-4-8')
  expect(latest).not_to_be_checked()
  page.locator('#reset').click()
  expect(latest).to_be_checked()
  expect(picked).to_have_count(0)
  expect(claude).to_have_count(4)
  for route,family,scope,selection in [('compare','claude','qianqianye',4),('domestic','glm','hyperbolic',1),('image','','models',2)]:
   page.goto(url+'?view='+route+'&family='+family+'&site='+scope)
   expect(site(scope)).to_have_attribute('aria-current','true')
   expect(picked).to_have_count(selection)
   expect(grid.locator('.empty')).to_have_count(0)
  # The return link also locates a model beyond page one after opening a copied URL.
  page.goto(url+'?view=models&pick=compare')
  expect(cards).to_have_count(14)
  page.locator('#mp-more').click()
  # The last complete family on page two is GPT Terra.
  expect(cards).to_have_count(27)
  expect(families.last).to_have_attribute('data-family','terra')
  expect(families.last.locator('.dash-model')).to_have_count(4)
  target=cards.nth(15)
  target.locator('summary').first.click()
  exact=target.locator('strong').first.inner_text()
  target.locator('.compare-link').click()
  expect(detail.locator('h2')).to_have_text(exact)
  deep=page.url
  page.go_back()
  expect(cards).to_have_count(27)
  expect(target.locator('.compare-link')).to_be_visible()
  page.go_forward();expect(page).to_have_url(deep)
  page.reload()
  detail.locator('.compare-tools a').click()
  expect(target.locator('.compare-link')).to_be_focused()
  expect(target.locator('.compare-link')).to_be_in_viewport()
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  print(width,'passed: overview, editable batches, latest and full lists, no hidden old DOM, station counts, old routes, pagination and deep-link return')
  assert not errors,errors
  print(width,'passed:',len(x['sources'])+2,'stations, four filters, token-only exact pricing, 2 image models, empty states, history')
 b.close()
