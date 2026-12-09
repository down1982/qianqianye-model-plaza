"""Offline extractor for verified Requesty and Novita public HTML; no API or scripts."""
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from lxml import html

R='https://www.requesty.ai'
N='https://novita.ai/models/model-detail/'
REQUESTY={'rfable':('anthropic/claude-fable-5.2','Anthropic'),
          'rsol':('openai/gpt-6.2-sol','OpenAI'),
          'rneon':('vertex/gemini-4-neon','Google')}
NOVITA={'ndsf':('deepseek/deepseek-v4.1-flash-1017','DeepSeek'),
        'nglm':('zai-org/glm-5.3','智谱'),'nglmf':('zai-org/glm-5.3-flash','智谱')}
AMT=r'\$([0-9]+(?:\.[0-9]+)?)'
PAIR=AMT+r' / '+AMT

def require(ok,why):
    if not ok: raise ValueError(why)

def load(path):
    h=html.parse(str(path))
    words=' '.join(' '.join(h.xpath('//text()[not(ancestor::script or ancestor::style)]')).split())
    return words,h.xpath('//link[@rel="canonical"]/@href')

def policy(words,canonical):
    require(canonical==[R+'/pricing'],'Wrong Requesty pricing URL')
    hit=re.findall(r'Pay as you go ([0-9]+(?:\.[0-9]+)?)% markup',words,re.I)
    require(hit==['5'],'Requesty public PAYG rate has changed or is ambiguous')
    return Decimal(hit[0])

def rtier(label,p,extra=None):
    return dict(label=label,p=p,extra=extra or {})

def pinned(words,mid):
    require('per 1M tokens' in words and 'Requesty adds 5%' in words,'Missing Requesty price unit or fee disclosure')
    require(re.search(r'Model ID\s*'+re.escape(mid)+r'\s*This ID calls one deployment',words) is not None,'Missing pinned Requesty ID')
    bits=re.findall(re.escape(mid)+r' this endpoint Region Global Context (.*?) Data ',words)
    require(bool(bits) and len(set(bits))==1,'Missing or inconsistent Global pinned route')
    m=re.fullmatch(r'.*? Input / output '+PAIR+r' Cache read / write '+PAIR+r'(?: \(1h '+AMT+r'\))?(?: Above ([0-9]+)K prompt '+PAIR+r')?',bits[0])
    require(m is not None,'Unknown Requesty price fields or tier')
    i,o,rd,wr,h,th,hi,ho=m.groups()
    require((mid=='openai/gpt-6.2-sol' and th=='272') or (mid!='openai/gpt-6.2-sol' and th is None),'Requesty thresholds need review')
    return [rtier('输入 ≤ 272,000 Token' if th else '',[i,o,rd,wr],{'缓存写 1 小时':h} if h else {})]+(
        [rtier('输入 > 272,000 Token',[hi,ho,None,None])] if th else [])

def nonempty_pair(words,mid):
    require(re.search(re.escape(mid)+r' Novita-Hosted\b',words) is not None or
            'Novita Novita-Hosted '+mid+' Terms of Service' in words,'Novita price is not the requested hosted model')
    summary=re.findall(r'Input price '+AMT+r' / M tokens Output price '+AMT+r' / M tokens',words)
    serverless=re.findall(r'Available Serverless .*? Input '+AMT+r' / M Tokens Cache Read '+AMT+r' / M Tokens Output '+AMT+r' / M Tokens API Usage',words)
    require(len(summary)==len(serverless)==1,'Unexpected Novita price layout or unit')
    i,rd,o=serverless[0]
    require(tuple(map(Decimal,(i,o)))==tuple(map(Decimal,summary[0])),'Novita price summary differs from detail')
    return [rtier('',[i,o,rd,None])]

def estimate(tiers,fee):
    def mul(x):
        if x is None:return None
        return format((Decimal(x)*(1+fee/100)).normalize(),'f')
    return [rtier(t['label'],[mul(x) for x in t['p']],{k:mul(v) for k,v in t['extra'].items()}) for t in tiers]

def make(capture, stamp):
    fee=policy(*load(capture/'rpolicy.html'))
    rows={'requesty':[],'novita':[]}
    for k,(mid,vendor) in REQUESTY.items():
        words,canonical=load(capture/(k+'.html'))
        label=mid.split('/',1)[1]
        provider='google' if mid.startswith('vertex/') else mid.split('/',1)[0]
        require(canonical==[R+'/model/'+provider+'/'+label],'Unexpected Requesty canonical URL')
        base=pinned(words,mid)
        def fmt(v): return ' / '.join('—' if x is None else 'US$'+x for x in v)
        fixed=['上游原费率（输入 / 输出 / 缓存读 / 缓存写）：'+(t['label']+'：' if t['label'] else '')+fmt(t['p'])+
               ('；'+ '，'.join(k+' US$'+v for k,v in t['extra'].items()) if t['extra'] else '') for t in base]
        rows['requesty'].append(dict(origin='requesty',id=label,modelId=mid,vendor=vendor,kind='token',currency='USD',
            basis='百万 Token（含 5% 估算）',group='Global 固定路由',tiers=estimate(base,fee),
            upstreamTiers=base,markupPct=str(fee),link=R+'/models/'+mid,
            notes=['上游费率 × 1.05；非实扣，不用 7 日 Effective 当牌价。']+fixed+
                  (['长档未另列缓存费率。'] if len(base)>1 else [])))
    for k,(mid,vendor) in NOVITA.items():
        words,canon=load(capture/(k+'.html'))
        url=N+mid.replace('/','-',1)
        require(canon==[url],'Unexpected Novita model URL')
        tiers=nonempty_pair(words,mid)
        rows['novita'].append(dict(origin='novita',id=mid.rsplit('/',1)[-1],modelId=mid,vendor=vendor,
            kind='token',currency='USD',basis='百万 Token',group='Novita-Hosted · Serverless',tiers=tiers,link=url,
            notes=['模型页公开基础价；未列缓存写入。不含 Priority / Flex；不借用第三方部署或别名报价。']))
    info={'requesty':dict(name='Requesty',source=R+'/models',policy=R+'/pricing',note='仅列 3 个 Global 固定路由。按量含 5% 为估算，上游牌价单列；其他部署、地区与服务档不混用。'),
          'novita':dict(name='Novita AI',source='https://novita.ai/models',note='仅列 3 个 Novita-Hosted Serverless 型号的美元基础价。缓存读取单列，不包含第三方部署或 Priority / Flex。')}
    return {k:{'sources':{k:dict(info[k],asOf=stamp,models=len(v))},'rows':v} for k,v in rows.items()}

if __name__=='__main__':
    if len(sys.argv)!=4: raise SystemExit('usage: collect_requesty_novita.py CAPTURE_DIR SNAPSHOT_TIME OUTPUT_DIR')
    capture, stamp, target=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
    for k,v in make(capture,stamp).items():
        (target/(k+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
