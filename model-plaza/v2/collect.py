from lxml import html
from pathlib import Path
from decimal import Decimal
from datetime import datetime,timezone,timedelta
import re,json,sys
src=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
def f(n):return src/n
def jj(n):return json.loads(f(n).read_text(),parse_float=Decimal)
def h(n):return html.parse(str(f(n)))
def plain(e):return ' '.join(e.text_content().split())
def asof(n):return datetime.fromtimestamp(f(n).stat().st_mtime,timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M UTC+08')
def amount(x):
    if x is None:return None
    v=Decimal(str(x))
    if not v.is_finite() or v<0: raise ValueError(x)
    return format(v.normalize(),'f')
def times(x,*y):
    if x is None or None in y:return None
    v=Decimal(str(x))
    for z in y:v*=Decimal(str(z))
    return amount(v)
def pack(x):return [amount(x.get(k)) for k in ['inputPrice','outputPrice','cacheReadPrice','cacheCreatePrice']]
def tier(label,p,extra=None):return dict(label=label,p=p,extra=extra or {})
def make(id,vendor,origin,group='',currency='',basis='',tiers=None,ref=None,notes=None,kind='token',link=None,detail=None):
    return dict(id=id,vendor=vendor or '未标注',origin=origin,group=group,currency=currency,basis=basis,tiers=tiers or [],ref=ref,notes=notes or [],kind=kind,link=link,detail=detail)
data={}
rows=[]
a=jj('aisz'); started=asof('aisz'); assert a['success']
data['aisz']=dict(name='词元枢阁',asOf=started,source='https://api.aisz.mom/pricing',raw='https://api.aisz.mom/api/pricing',models=len(a['data']),note='公开可核验分组；金额为站内 USD 额度，不代表实付汇率。')
assert jj('aisz-status')['data']['quota_display_type']=='USD'
vendors={v['id']:v['name'] for v in a['vendors']}
leaf=r'tier\("([^"]+)",\s*([^()]*)\)'
split=re.compile(r'len\s*(<=|<)\s*(\d+)\s*\?\s*'+leaf+r'\s*:\s*'+leaf)
def expr(s,g):
    m=split.fullmatch(s)
    if m:
        op,limit,n1,p1,n2,p2=m.groups()
        specs=[('完整输入 '+('≤' if op=='<=' else '<')+' '+limit+' Token',p1),('完整输入 '+('>' if op=='<=' else '≥')+' '+limit+' Token',p2)]
    else:
        match=re.fullmatch(leaf,s)
        if not match:return []
        specs=[('',match[2])]
    result=[]
    for label,terms in specs:
        coef={}
        for term in terms.split('+'):
            mm=re.fullmatch(r'\s*(p|c|cr|cc|cc1h|cc12h)\s*\*\s*([0-9]+(?:\.[0-9]+)?)\s*',term)
            if not mm or mm[1] in coef:return []
            coef[mm[1]]=times(mm[2],g)
        if 'p' not in coef or 'c' not in coef:return []
        result.append(tier(label,[coef.get(k) for k in ['p','c','cr','cc']],{k:coef[v] for v,k in [('cc1h','1 小时缓存写入'),('cc12h','12 小时缓存写入')] if v in coef}))
    return result
assert [x['p'] for x in expr('len <= 272000 ? tier("a", p * 2 + c * 10) : tier("b", p * 4 + c * 15)',Decimal('.066'))]==[['0.132','0.66',None,None],['0.264','0.99',None,None]]
for m in a['data']:
    id=m['model_name']; groups=[g for g in m['enable_groups'] if g in a['group_ratio'] and g in a['usable_group']]
    # Exact public model identity, not the upstream seller's provider label.
    vendor = 'OpenAI' if id == 'gpt-5.3-codex-spark' else vendors.get(m.get('vendor_id'))
    if not groups:
        rows.append(make(id,vendor,'aisz',notes=['没有对访客公开的可核报价分组']))
    for g in groups:
        ratio=a['group_ratio'][g]
        notes=[]
        if m.get('billing_mode')=='tiered_expr':
            ts=expr(m['billing_expr'],ratio)
            if not ts:notes.append('该计费表达式未核，不填估价')
        elif m['quota_type']==0:
            base=times(m.get('model_ratio'),2,ratio)
            ts=[tier('',[base,times(base,m.get('completion_ratio')),times(base,m.get('cache_ratio')),times(base,m.get('create_cache_ratio'))])]
        else:
            ts=[];notes.append('未核实按次计价')
        rows.append(make(id,vendor,'aisz',g,'USD','站内额度 / 百万 Token',ts,notes=notes))
data['aisz']['rows']=sum(x['origin']=='aisz' for x in rows)
data['aisz']['unpriced']=sum(x['origin']=='aisz' and not x['tiers'] for x in rows)
# Relaxy: derived SSR payload, checked against public card ID; no user state consulted.
d=h('relaxy'); nu=json.loads(d.xpath('//script[@id="__NUXT_DATA__"]/text()')[0],parse_float=Decimal)
def unpack(k,n=8):
    if not n or not isinstance(k,int) or k<0:return None
    x=nu[k]
    if isinstance(x,dict):return {k:unpack(v,n-1) for k,v in x.items()}
    if isinstance(x,list):return [unpack(v,n-1) for v in x]
    return x
cards=d.xpath('//*[@role="button" and @aria-label and contains(@aria-label,"价格详情")]')
ids={c.xpath('.//span[contains(@class,"truncate font-mono")][1]/text()')[0] for c in cards}
rel=[]
for i,m in enumerate(nu):
    if not isinstance(m,dict) or not {'modelId','inputPrice','outputPrice'}<=m.keys():continue
    x=unpack(i); ident=x['modelId']
    if ident not in ids:continue
    ts=[tier('',pack(x))]
    for t in x.get('priceTiers') or []:
        threshold=t.get('contextThreshold')
        if not isinstance(threshold,int):continue
        ts.append(tier(f'上下文 ≥ {threshold:,} Token',pack(t)))
    if len(ts)>1:ts[0]['label']='基础档（低于首个阶梯）'
    notes=[]
    for t in x.get('timeMultiplierRules') or []:
        days=[str(n) for n in t.get('daysOfWeek',[])]
        notes.append(f'分时 ×{amount(t["multiplier"])} · {t["startTime"]}–{t["endTime"]} · '+('工作日（站点原规则）' if days==['1','2','3','4','5'] else '按源站星期规则'))
    if notes:notes.append('表中保留基础价和分时倍率，不把倍率锁为当前价')
    rel.append(make(ident,x.get('vendor'),'relaxy',x.get('productType',''),'USD','百万 Token',ts,notes=notes))
assert len(rel)==len(ids)==len(cards), (len(rel),len(ids),len(cards))
rows+=rel
pd=h('packages'); ps=[]
for x in pd.xpath('//h3'):
    name=plain(x)
    if name not in ['Codex Package New','Claude PayGo','Codex Pro Max']:continue
    card=x.getparent()
    while not card.xpath('.//li') or not re.search(r'[￥¥]\s*\d+',plain(card)):
        card=card.getparent()
        assert card is not None
    texts=[plain(n) for n in card.xpath('.//li')]
    price=re.fullmatch(r'[￥¥]\s*(\d+(?:\.\d+)?)',plain(card.xpath('.//*[contains(@class,"package-card__price-amount")]')[0]))[1]
    period=re.search(r'有效期[:：]\s*(\d+)\s*天',' '.join(texts))[1]
    cap={'Codex Package New':(80,280,None,'gpt-6-astra'),'Codex Pro Max':(160,560,None,'gpt-6-astra'),'Claude PayGo':(None,None,100,'Claude Opus 5.5')}[name]
    assert (f'{cap[0]} 美元/天' in texts and f'{cap[1]} 美元/周' in texts) if cap[0] else any(re.search(r'总额[:：]\s*100\s*美元',z) for z in texts)
    assert cap[3].lower() in ' '.join(texts).lower() or 'opus 5.5' in ' '.join(texts).lower()
    ps.append(dict(name=name,price=price,period=int(period),day=cap[0],week=cap[1],total=cap[2],model=cap[3],stack=True,extensionKnown=bool(cap[0])))
assert ps and len(ps)==len({p["name"] for p in ps})
data['relaxy']=dict(name='RelaxyCode',asOf=asof('relaxy'),source='https://www.relaxycode.com/zh/pricing',packages='https://www.relaxycode.com/zh/packages',packageAsOf=asof('packages'),models=len(rel),rows=len(rel),note='显示公开基础价、缓存写入和条件阶梯；实际账户分组及倍率可能不同。')
# Packy: preserve published rounded discount and reference price. Do not infer actual account charge.
p=jj('packy-api'); assert p['success']; by={r['model_name']:r for r in p['data']}; emitted=set()
def media(id,model,unit):
    n=id.lower()
    if 'image-generation' in model.get('supported_endpoint_types',[]) or re.search(r'gpt-image|imagine-image|h3-image|nano-banana|seedream|flux|image-gen|imagen',n):return 'image'
    if re.search(r'(?:^|[-_/])(sora|veo|seedance|happywan|vidu|kling|video|omni)(?:[-_.]|$)|^(v6(?:-max)?|c1|minimax-h3(?:-lite|-max|-highspeed)?)$',n):return 'video'
    return 'request' if unit else 'token'
ph=h('packy'); table=ph.xpath('//table')[0]
for tr in table.xpath('.//tr[td]'):
    cells=tr.xpath('./td')
    if len(cells)!=6: continue
    id,vendor,ref,relative,count,context=map(plain,cells)
    link=cells[0].xpath('.//a/@href')[0]
    if not link.startswith('/pricing/'): continue
    unit='/ request' in ref or 'per request' in ref
    kind=media(id,by.get(id,{}),unit)
    currency='CNY' if ref.startswith(('¥','￥')) else 'USD' if ref.startswith('$') else ''
    basis=('次（源页口径）' if unit else '百万 Token') if currency else '以源页为准'
    notes=[f'公开分组：{count}；可用分组依账号而异']
    if kind in ('image','video') and by.get(id,{}).get('image_billing')=='token':notes+=['图片底层按 Token；源页仅列按次参考范围']
    peak=p.get('peak_pricing',{})
    if peak.get('enabled'):
        for rule in peak.get('rules',[]):
            if rule.get('enabled') and id in rule.get('models',[]):
                notes+=['时段条件：'+rule['timezone']+' '+'、'.join(rule['windows'])+' ×'+amount(rule['factor'])+'；不折算为实际扣费']
    rows.append(make(id,vendor,'packy','',currency,basis,ref=ref,notes=notes,kind=kind,link='https://www.packyapi.com'+link,detail=relative));emitted.add(id)
api_only=sorted(set(by)-emitted)
for id in api_only:
    x=by[id]; vv={v['id']:v['name'] for v in p['vendors']}.get(x.get('vendor_id'))
    rows.append(make(id,vv,'packy',notes=['仅接口列名，公开定价表没有可核实的金额'],kind=media(id,x,x['quota_type']!=0)))
data['packy']=dict(name='PackyAPI',asOf=asof('packy'),source='https://www.packyapi.com/pricing',raw='https://www.packyapi.com/api/pricing',models=len(p['data']),rows=len(emitted),apiOnly=len(api_only),note='官方基准与站方公开折扣，非账户实际扣费，不用舍入折扣反推单价。')
data['relaxy']['packageAsOf']=asof('packages')
assert len({(r['origin'],r['id'],r['group']) for r in rows})==len(rows)
output=dict(schema=2,sources=data,rows=rows,packages=ps)
Path('extra.json').write_text(json.dumps(output,ensure_ascii=False,separators=(',',':'),default=str)+'\n')
print({k:(v['models'],v['rows']) for k,v in data.items()},'packages',len(ps),'Packy API-only',api_only)
