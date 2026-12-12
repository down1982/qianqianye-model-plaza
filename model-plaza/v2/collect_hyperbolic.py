"""Extract the exact GLM Flux quote; leave conflicting and ambiguous SKUs out."""
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import re
import sys
from collect_parasail import nodes, one
from token_scope import qualified

PRICE = 'https://www.hyperbolic.ai/inference'
DOC = 'https://www.hyperbolic.ai/blog/flux-inference-api'
SKU = 'glm-5.3-flash'

def build(catalog, reference, stamp):
    if datetime.fromisoformat(stamp).utcoffset() is None:
        raise ValueError('Capture timezone required')
    a, b = nodes(catalog), nodes(reference)
    header = [i for i in range(len(a)) if a[i:i+4] == ['Model','Input','Output','Cached input']]
    units = [i for i,v in enumerate(a) if v.startswith('Prices in USD per 1M tokens.')]
    if len(header) != 1 or len(units) != 1 or header[0] >= units[0]:
        raise ValueError('Flux pricing table or USD/token unit unrecognized')
    section = a[header[0]+4:units[0]]
    i = one(section,SKU)
    if i == 0 or section[i-1] != 'GLM 5.3 Flash' or section[i+1] != 'Z.ai · 1M context · Text':
        raise ValueError('Unexpected SKU product or context')
    proof = one(b,SKU)
    if b[proof-2:proof] != ['https://api.hyperbolic.ai/inference/v1','as the client base URL and'] or b[proof+1] != 'as the model ID.':
        raise ValueError('Exact Flux model identifier not confirmed')
    if not any('Pro account or an Organization' in t and 'prepaid credits' in t for t in b):
        raise ValueError('Flux eligibility not confirmed')
    raw = section[i+2:i+5]
    if len(raw)!=3 or any(not re.fullmatch(r'\$[0-9]+(?:\.[0-9]{1,6})?',v) for v in raw):
        raise ValueError('Missing price')
    p=[v[1:] for v in raw]
    iv, ov, cv=map(Decimal,p)
    if not (0<cv<=iv and ov>0):
        raise ValueError('Invalid price')
    row=dict(origin='hyperbolic',id=SKU,modelId=SKU,vendor='智谱',kind='token',media='text',
             currency='USD',basis='百万 Token',group='Flux',tiers=[dict(label='',p=[*p,None],extra={})],
             notes=['Flux：Pro 或组织账号及预付额度；推理 Token 按输出计价。缓存写入未公开。'],link=PRICE)
    if not qualified(row):
        raise ValueError('Outside token scope')
    return dict(sources={'hyperbolic':dict(name='Hyperbolic',source=PRICE,asOf=stamp,models=1,
       note='仅核对 Flux 的精确 GLM 文本端点；需 Pro 或组织账号及预付额度。不含旧 API、GPU、企业协议和冲突报价。')},rows=[row])

if __name__=='__main__':
    catalog, reference, stamp, out = sys.argv[1:]
    Path(out).write_text(json.dumps(build(Path(catalog).read_text(),Path(reference).read_text(),stamp),ensure_ascii=False,indent=2)+'\n')
