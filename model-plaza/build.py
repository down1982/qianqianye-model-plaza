import json,re
from pathlib import Path
from decimal import Decimal,InvalidOperation
from datetime import datetime,timezone,timedelta
from math import isfinite
p=Path('openrouter-public.json')
snapshot=json.loads(p.read_text())
raw=snapshot['data']
def convert(prices, key):
    n=prices.get(key)
    if n is None or isinstance(n,bool): return None
    try: v=float(Decimal(str(n))*Decimal(1000000))
    except (InvalidOperation, OverflowError, ValueError): return None
    return v if isfinite(v) and v>=0 else None
models=[]
for m in raw:
    i=m.get('id','')
    if not re.fullmatch(r'[\w.-]+/[\w.:@+-]+',i): continue
    a=m.get('architecture') or {}
    if 'text' not in (a.get('input_modalities') or []) or 'text' not in (a.get('output_modalities') or []):continue
    prices=m.get('pricing') or {}
    q=[convert(prices,k) for k in ('prompt','completion','input_cache_read')]
    if q[0] is None or q[1] is None: continue
    models.append([i,*q,bool(prices.get('overrides')),str(m.get('name') or '')])
models.sort(key=lambda m:m[0].casefold())
assert models and len(models)==len({m[0] for m in models})
stamp=snapshot['asOf']
data=dict(schema=1,id='openrouter',currency='USD',unit='million_tokens',asOf=stamp,source='https://openrouter.ai/api/v1/models',models=models)
catalog=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
head='''<main class="shell"><div class="mp-intro"><div><p class="mp-eyebrow">MODEL PLAZA / 报价目录</p><h1>中转站定价看板</h1><p class="subtitle">分站查看，也能并排核对同名模型的报价。</p></div></div>
<nav class="mp-nav" aria-label="切换报价视图"><a data-view="qianqianye" href="?view=qianqianye" aria-current="page">千千叶</a><a data-view="openrouter" href="?view=openrouter">OpenRouter</a><a data-view="compare" href="?view=compare">跨站对比</a></nav>
<details class="mp-source-details"><summary>数据来源与核对时间</summary><ul><li><a href="https://newapi.qianqianye.com/pricing" rel="noopener noreferrer">千千叶</a> · 已核对快照 2026-12-08 17:35（北京时间），站内人民币充值口径。</li><li><a href="https://openrouter.ai/models" rel="noopener noreferrer">OpenRouter</a> · 公开目录快照 <time id="mp-or-date"></time>，美元基础价。</li><li><a href="https://api.muteki.site/model-plaza" rel="noopener noreferrer">Muteki</a> · 待核验，暂未接入，不显示推算报价。</li></ul></details>
<div id="mp-qian">'''
other='''</div><section id="mp-other" hidden><div id="mp-caption"></div><div class="mp-ctrl"><label>搜索模型或分组<input id="mp-query" type="search" autocomplete="off" placeholder="例如 Claude、DeepSeek 或 GPT"></label><label><span id="mp-filter-label">模型发布方</span><select id="mp-filter"></select></label></div><p class="mp-coverage" id="mp-count" role="status"></p><div id="mp-out"></div><button type="button" class="pill mp-more" id="mp-more" hidden>显示更多</button><div id="mp-scope"></div></section></main>'''
s=Path('baseline.html').read_text()
def one(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b,1)
one('<title>千千叶 · 模型广场</title>','<title>Model Plaza · 中转站定价看板</title>')
one('</style></head>',Path('portal.css').read_text()+'</style></head>')
one('</svg></span>千千叶</div><a class="external" href="https://newapi.qianqianye.com/pricing">查看源站定价 ↗</a>', '</svg></span>Model Plaza</div><a class="external" href="#mp-datasources" onclick="document.querySelector(\'.mp-source-details\').open=true">报价来源 ↗</a>')
head=head.replace('<details class="mp-source-details">','<details id="mp-datasources" class="mp-source-details">')
one('<main class="shell"><h1>模型广场</h1><p class="subtitle">按分组浏览模型、接口和价格</p>',head)
one('</footer></main>','</footer>'+other)
one('</script></body></html>','</script><script type="application/json" id="mp-catalog">'+catalog+'</script><script>'+Path('portal.js').read_text()+'</script></body></html>')
Path('index.html').write_text(s); print('OpenRouter models:',len(models))
