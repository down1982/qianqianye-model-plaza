"""Extract public Vercel model-page price data without executing page code."""
import json,re
from datetime import datetime
from pathlib import Path
from token_scope import amount, qualified

MODELS={
 'anthropic/claude-fable-5.2':('Anthropic','anthropic','Anthropic'),
 'openai/gpt-6.2-sol':('OpenAI','openai','OpenAI'),
 'google/gemini-4-neon':('Google','google','Google AI Studio'),
}
FIELDS=('inputCost','outputCost','cachedInputCost','cacheCreationInputCost','cacheCreation1hInputCost')
POLICY='https://vercel.com/docs/ai-gateway/pricing'
BASE='https://vercel.com/ai-gateway/models/'

def rows_from_page(html, model):
    creator,slug=model.split('/')
    name,provider,route=MODELS[model]
    stream=''.join(json.loads(m[1]) for m in re.finditer(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)',html))
    hits=[]
    for m in re.finditer(r'"backingModels":(\[\{"name":)',stream):
        arr=json.JSONDecoder().raw_decode(stream[m.start(1):])[0]
        hits.extend(x for x in arr if (x.get('chef'),x.get('primaryModel'),x.get('provider'),x.get('type'))==(creator,slug,provider,'chat'))
    if len(hits)!=1: raise ValueError(f'expected one exact route for {model}')
    route_data=hits[0]
    if route_data.get('imageDimensionQualityPricing'): raise ValueError('image-dimension billing is out of scope')
    def value(x):
        if not amount(x): raise ValueError(f'invalid token amount: {x!r}')
        return x
    cuts=[(0,272001),(272001,None)] if model=='openai/gpt-6.2-sol' else [(0,None)]
    def prices(field):
        entries=route_data.get(field+'Tiers')
        if len(cuts)==1:
            if entries not in (None,[],'$undefined'): raise ValueError(f'unexpected tiers: {field}')
            raw=route_data.get(field)
            return [None if raw in (None,'$undefined') else value(raw)]
        if not isinstance(entries,list) or [(x.get('minInclusive',0),x.get('maxExclusive')) for x in entries]!=cuts:
            raise ValueError(f'tier boundary mismatch: {field}')
        return [value(x['amount']) for x in entries]
    tiers=[]
    for i,p in enumerate(zip(*(prices(k) for k in FIELDS))):
        label=('',) if len(cuts)==1 else ('输入 ≤ 272,000 Token','输入 > 272,000 Token')
        tiers.append(dict(label=label[i],p=list(p[:4]),extra={'缓存写 1 小时':p[4]} if p[4] is not None else {}))
    row=dict(origin='vercel',id=slug,modelId=model,vendor=name,kind='token',currency='USD',basis='百万 Token',
             group=f'{route} · Standard',tiers=tiers,link=BASE+model,
             notes=['仅列指定上游的公开标准费率；不含其他路由、区域、Fast / Flex 或按次工具。'])
    if not qualified(row): raise ValueError(f'row outside scope: {model}')
    return row

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--as-of',required=True);p.add_argument('--output',type=Path,required=True); ns=p.parse_args()
    rows=[rows_from_page((ns.directory/(model.split('/')[1]+'.html')).read_text(),model) for model in MODELS]
    metadata=dict(name='Vercel AI Gateway',source='https://vercel.com/ai-gateway/models',policy=POLICY,
      note='三个指定上游的公开 Standard 报价（无平台加价）；未测试实际扣费。不纳入规格按张的 Nano Banana 3。',asOf=ns.as_of,models=len(rows))
    ns.output.write_text(json.dumps(dict(sources={'vercel':metadata},rows=rows),ensure_ascii=False,indent=2)+'\n')
