"""Verify selected Together public Serverless prices against independent public pages."""
import json
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from lxml import html
from token_scope import qualified

WEB = 'https://www.together.ai'
RETIRED = 'https://docs.together.ai/docs/deprecations'
MODELS = {
    'deepseek-v4-1-flash-1017': ('DeepSeek V4.1 Flash 1017', 'deepseek-ai/DeepSeek-V4.1-Flash-1017', 'DeepSeek'),
    'glm-5-3': ('GLM-5.3', 'zai-org/GLM-5.3', '智谱'),
    'kimi-k3-1-pro': ('Kimi K3.1 Pro', 'moonshotai/Kimi-K3.1-Pro', 'Moonshot'),
    'minimax-m3-1-flash': ('MiniMax M3.1 Flash', 'MiniMaxAI/MiniMax-M3.1-Flash', 'MiniMax'),
    'step-5': ('Step 5', 'stepfun-ai/Step-5', '阶跃星辰'),
}
MONEY = r'\$([0-9]+(?:\.[0-9]+)?)'

def clean(items):
    return ' '.join(' '.join(items).split())

def read(path, url):
    page = html.parse(str(path))
    if page.xpath('//link[@rel="canonical"]/@href') != [url]:
        raise ValueError(f'Unexpected canonical URL: {url}')
    return page

def rows(page):
    return [[clean(c.itertext()) for c in r.xpath('./td|./th')] for r in page.xpath('//tr')]

def decimal_tuple(groups):
    return tuple(Decimal(v) for v in groups)

def from_catalog(data, label):
    matches = [cells for cells in data if cells and cells[0] == label]
    quotes = set()
    for cells in matches:
        if len(cells) != 3:
            raise ValueError(f'Unrecognized catalog row: {label}')
        i = re.fullmatch(MONEY+r' '+MONEY+r' \(cached\)', cells[1])
        o = re.fullmatch(MONEY, cells[2])
        if not i or not o:
            raise ValueError(f'Nonstandard or promotional catalog columns: {label}')
        quotes.add(decimal_tuple((i[1],o[1],i[2])))
    if len(quotes) != 1:
        raise ValueError(f'Missing or ambiguous standard catalog rate: {label}')
    return quotes.pop()

def from_detail(page, ident):
    words=clean(page.xpath('//text()[not(ancestor::script or ancestor::style)]'))
    pattern=(r'\bServerless(?: Dedicated)? Endpoint '+re.escape(ident)
             +r' (?:(?!Input price).){0,230}Input price '+MONEY+r' / 1M tokens '
             +MONEY+r' \(cached\) / 1M Output price '+MONEY+r' / 1M tokens '
             +r'Input modalities (?:Text|Image|Video|Audio| )+ Output modalities Text (?=Released|Quantization level|External link|Category)')
    found=re.findall(pattern,words)
    if len(found)!=1:
        raise ValueError(f'Missing exact Serverless ID, text output or Token rates: {ident}')
    i,read,o=found[0]
    return decimal_tuple((i,o,read))

def build(path, stamp):
    current=date.fromisoformat(stamp[:10])
    catalog=rows(read(path/'pricing.html',WEB+'/pricing'))
    stops=rows(read(path/'deprecations.html',RETIRED))
    if not any(s[:2]==['Removal date','Model'] for s in stops):
        raise ValueError('No official retirement table')
    retired={s[1] for s in stops if len(s)>1 and re.fullmatch(r'\d{4}-\d\d-\d\d',s[0])
             and date.fromisoformat(s[0]) <= current}
    quotes=[]
    for slug,(label,ident,vendor) in MODELS.items():
        if ident in retired:
            raise ValueError(f'Retired exact model: {ident}')
        url=WEB+'/models/'+slug
        rate=from_detail(read(path/(slug+'.html'),url),ident)
        if rate!=from_catalog(catalog,label):
            raise ValueError(f'Public price pages disagree: {ident}')
        notes=['公开 Serverless 标准价，不含 Fast、指定地区或专用部署；缓存写入未公开，未验证实扣。']
        if ident=='zai-org/GLM-5.3':
            notes.append('该详情页标注 FP4，按当前公开报价记录。')
        row=dict(origin='together',id=ident.split('/')[1].lower(),modelId=ident,vendor=vendor,
                 kind='token',currency='USD',basis='百万 Token',group='Serverless · 标准',
                 tiers=[dict(label='',p=[format(a.normalize(),'f') for a in rate]+[None],extra={})],
                 link=url,notes=notes)
        if not qualified(row):
            raise ValueError(f'Quote fell outside Token scope: {ident}')
        quotes.append(row)
    return dict(sources=dict(together=dict(name='Together AI',source=WEB+'/pricing',policy=RETIRED,asOf=stamp,
        note='仅列定价表与精确型号页一致的 Serverless 标准美元 Token 价；不混入 Fast、指定地区、专用部署、促销价或已下架型号。',models=len(quotes))),rows=quotes)

if __name__=='__main__':
    if len(sys.argv)!=4:
        raise SystemExit('usage: collect_together.py CAPTURE_DIR SNAPSHOT_TIME OUTPUT')
    data=build(Path(sys.argv[1]),sys.argv[2])
    Path(sys.argv[3]).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
