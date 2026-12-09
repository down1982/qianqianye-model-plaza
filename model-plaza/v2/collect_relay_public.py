"""Normalize only audited public FlyRouter and SiliconFlow HTML, without running scripts."""
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from lxml import html

FLY='https://flyrouter.ai'
SI='https://www.siliconflow.cn/pricing'
# Exact upstream ID ↔ vendor; no inference from marketing names or similar aliases.
FLY_IDS={'claude-fable-5-2':'Anthropic','claude-opus-5-5':'Anthropic',
 'gpt-6.2-sol':'OpenAI','gpt-6.2-astra':'OpenAI','gemini-4-carbon':'Google','gemini-4-neon':'Google'}
SI_IDS={'deepseek-ai/DeepSeek-V4.1-Flash':'DeepSeek','deepseek-ai/DeepSeek-V4-Flash':'DeepSeek',
 'deepseek-ai/DeepSeek-V4-Pro':'DeepSeek','zai-org/GLM-5.3-Flash':'智谱',
 'zai-org/GLM-5.3':'智谱','Qwen/Qwen3.8-27B':'阿里巴巴','Qwen/Qwen3.5-35B-A3B':'阿里巴巴',
 'moonshotai/Kimi-K2.7-Code':'Moonshot','Pro/moonshotai/Kimi-K2.6':'Moonshot'}

def text(x):
 return ' '.join(x.text_content().split())

def require(ok,reason):
 if not ok: raise ValueError(reason)

def amount(s,symbol):
 if s in ('-','—'): return None
 m=re.fullmatch(re.escape(symbol)+r'\s*([0-9]+(?:\.[0-9]+)?)',s)
 require(m is not None,'Unexpected currency/amount: '+s)
 return m[1]

def live_usd(cell):
 # The strike-through node is the official benchmark, never the station quote.
 val=' '.join(''.join(cell.xpath('.//text()[not(ancestor::s or ancestor::del or ancestor::*[contains(concat(" ",normalize-space(@class)," ")," sr-only ")])]')).split())
 return amount(val,'$')

def fly_details(root,mid):
 text_all=text(root.xpath('//main')[0]) if root.xpath('//main') else text(root)
 require('USD per 1M tokens' in text_all,'Missing FlyRouter billing unit')
 require(mid in [text(x) for x in root.xpath('//code')],'Incorrect FlyRouter model '+mid)
 tables=[t for t in root.xpath('//table') if t.xpath('.//th[normalize-space()="Uncached input"]')]
 require(len(tables)==1,'Expected one FlyRouter pricing table')
 t=tables[0]
 names=[text(k) for k in t.xpath('.//thead//th')]
 expected=['Uncached input','Output','Cache read','Cache write (5 min)']
 has_tier=names[:1]==['Input length tier']
 off=int(has_tier)
 require(names[off:] in (expected[:3],expected,expected+['Cache write (1 hour)']),'Unknown FlyRouter pricing fields')
 tiers=[]
 for tr in t.xpath('.//tbody/tr'):
  cells=tr.xpath('./th|./td')
  require(len(cells)==len(names),'FlyRouter data width changed')
  label=text(cells[0]) if has_tier else ''
  if has_tier and label=='Above previous tier':
   previous=re.fullmatch(r'≤ ([0-9,]+) Token',tiers[-1]['label']) if tiers else None
   require(previous is not None,'Incomplete tier boundary')
   label='> '+previous[1]
  elif has_tier:
   require(re.fullmatch(r'≤ [0-9,]+',label) is not None,'Unknown FlyRouter threshold '+label)
  p=[live_usd(c) for c in cells[off:]]
  require(None not in p[:2],'Missing FlyRouter input or output')
  tiers.append(dict(label=(label+' Token') if label else '',p=(p+[None])[:4],extra={'缓存写 1 小时':p[4]} if len(p)==5 and p[4] is not None else {}))
 require(len(tiers)==(2 if has_tier else 1),'Unexpected FlyRouter tier count')
 return tiers

def fly_crosscheck(root,mid,tiers):
 matches=root.xpath('//tr[.//a[@href=$url]]',url='/models/'+mid)
 require(bool(matches),'FlyRouter model absent from price directory: '+mid)
 pairs=[]
 for row in matches:
  cells=row.xpath('./td')
  v=[]
  for c in cells[1:3]:
   spans=c.xpath('.//span[not(ancestor::s or ancestor::del) and not(*)]')
   p=[amount(text(s),'$') for s in spans if re.fullmatch(r'\$[0-9]+(?:\.[0-9]+)?',text(s))]
   require(len(p)==1,'Ambiguous FlyRouter list quote')
   v.append(Decimal(p[0]))
  pairs.append(v)
 require(all(p==[Decimal(n) for n in tiers[0]['p'][:2]] for p in pairs),'FlyRouter list/detail conflict for '+mid)

def si_tiers(cells):
 require(len(cells) in (3,6),'SiliconFlow tier/column count changed')
 tiers=[]
 for start in range(0,len(cells),3):
  chunk=cells[start:start+3]
  values=[]; labels=[]
  for c in chunk:
   # Direct child spans hold condition and value; a missing cache reads “-”.
   spans=c.xpath('./span')
   if not spans:
    require(text(c)=='-','Unexpected SiliconFlow cell layout')
    values.append(None); continue
   require(len(spans)==2,'Unexpected SiliconFlow cell structure')
   value=amount(text(spans[1]),'¥')
   if value is not None: labels.append(text(spans[0]))
   values.append(value)
  require(len(set(labels))==1 and None not in values[:2],'Mismatched SiliconFlow tier labels')
  label=labels[0]
  if label.startswith('费用发生时段:'):label=label.replace('费用发生时段:', '北京时间')
  tiers.append(dict(label=label,p=values+[None]))
 return tiers

def build(capture,asof):
 sources={
 'flyrouter':dict(name='FlyRouter',source=FLY+'/prices',asOf=asof,note='公开分组美元余额报价，保留长上下文与缓存；不代表账号实扣。'),
 'siliconflow':dict(name='硅基流动',source=SI,asOf=asof,note='国内推理平台，公开人民币对话报价；保留峰谷与上下文阶梯。')}
 rows=[]
 d=html.parse(str(capture/'fly.html'))
 for mid,vendor in FLY_IDS.items():
  t=html.parse(str(capture/(mid+'.html')))
  tiers=fly_details(t,mid);fly_crosscheck(d,mid,tiers)
  rows.append(dict(origin='flyrouter',id=mid,modelId=mid,vendor=vendor,kind='token',
   currency='USD',basis='百万 Token',group='公共分组（美元余额）',tiers=tiers,link=FLY+'/models/'+mid,
   notes=['最终扣费依账号分组与请求时生效的规则；未验证实扣及充值换算。']))
 si=html.parse(str(capture/'si.html'))
 for key in ('输入价格（M Tokens）','输出价格（M Tokens）','缓存价格（M Tokens）'):
  require(bool(si.xpath('//*[not(*) and normalize-space()=$key]',key=key)),'SiliconFlow lacks '+key)
 for a in si.xpath('//a[contains(@href,"models?target=")]'):
  url=a.get('href')
  mid=parse_qs(urlsplit(url).query).get('target',[''])[0]
  if mid not in SI_IDS:continue
  node=a.getparent(); require(mid in [text(v) for v in node.xpath('./*')],'SiliconFlow exact API ID missing: '+mid)
  tiers=si_tiers(node.getparent().xpath('./div[position()>1]'))
  rows.append(dict(origin='siliconflow',id=mid.rsplit('/',1)[-1],modelId=mid,vendor=SI_IDS[mid],
   kind='token',currency='CNY',basis='百万 Token',group='Pro（国内站）' if mid.startswith('Pro/') else '国内站',
   tiers=tiers,link=SI,notes=['API 型号：'+mid+'。国内站公开报价，不核算充值或账号权益。']))
 for k,ids in [('flyrouter',FLY_IDS),('siliconflow',SI_IDS)]:
  m=[r for r in rows if r['origin']==k]
  require(len(m)==len(ids) and set(ids)=={r['modelId'] for r in m},'Missing or duplicated model at '+k)
  sources[k]['models']=len(m)
 return {k:dict(sources={k:s},rows=[r for r in rows if r['origin']==k]) for k,s in sources.items()}

if __name__=='__main__':
 capture,asof,dest=sys.argv[1:]
 snapshots=build(Path(capture),asof)
 for id,value in snapshots.items():
  (Path(dest)/(id+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
