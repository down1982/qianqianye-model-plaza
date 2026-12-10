import re,json
from station_template import apply as apply_station_template
from pathlib import Path
from official_registry import read as read_official_registry
from token_scope import NON_TEXT, amount, qualified
s=Path('baseline.html').read_text()
def replace_one(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new,1)
replace_one('</style></head>',Path('dashboard.css').read_text()+'</style></head>')
replace_one('分站查看，也能并排核对同名模型的报价。','先看 Claude、GPT、Gemini，再核对渠道、币种与使用条件。')
navigation='<nav class="mp-nav" aria-label="切换报价视图"><a data-view="overview" href="?view=overview">总览</a><a data-view="compare" href="?view=compare">文本对比</a><a data-view="domestic" href="?view=domestic">国模精选</a><a data-view="image" href="?view=image">生图</a></nav>'
s,n=re.subn(r'<nav class="mp-nav".*?</nav>',navigation,s,flags=re.S)
assert n==1
s,n=re.subn(r'<details id="mp-datasources" class="mp-source-details">.*?</details>', '<details id="mp-datasources" class="mp-source-details"><summary>来源与快照时间</summary><ul id="mp-source-list"></ul></details>',s,flags=re.S)
assert n==1
body='''<section id="mp-other" hidden><h2 class="dash-heading" id="mp-heading"></h2><p id="mp-caption" class="mp-note"></p><div id="mp-cross-site" class="filter" hidden><span class="filter-label" id="mp-cross-site-label">站点</span><div class="chips station-chips" id="mp-filter" role="group" aria-labelledby="mp-cross-site-label"></div></div><div id="mp-controls" class="mp-ctrl"><label>搜索模型、厂商或分组<input id="mp-query" type="search" autocomplete="off" placeholder="例如 GPT-6.2-sol"></label><label id="mp-family-wrap">系列<select id="mp-family"></select></label></div><p class="mp-coverage" id="mp-count" role="status"></p><div id="mp-out"></div><button type="button" class="pill mp-more" id="mp-more" hidden>显示更多</button></section>'''
s,n=re.subn(r'<section id="mp-other" hidden>.*?</section>',body,s,flags=re.S)
assert n==1
payload=json.loads(Path('extra.json').read_text())
for source_file in sorted(Path('sources').glob('*.json')):
    addition=json.loads(source_file.read_text())
    key=source_file.stem
    if re.fullmatch(r'[a-z][a-z0-9-]+',key) is None or key in {*payload['sources'],'qianqianye','openrouter','overview','compare','domestic','image','video','packages'}:
        raise ValueError(f'Invalid or duplicate station: {key}')
    assert set(addition['sources'])=={key}
    assert all(r['origin']==key for r in addition['rows']) and addition['rows']
    assert len({r['id'] for r in addition['rows']})==addition['sources'][key]['models']
    payload['sources'].update(addition['sources'])
    payload['rows'].extend(addition['rows'])
def embedded(key, transform):
    global s
    pattern=rf'(<script type="application/json" id="{key}">)(.*?)(</script>)'
    def render(m):
        return m[1]+json.dumps(transform(json.loads(m[2])),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')+m[3]
    s,n=re.subn(pattern,render,s,count=1,flags=re.S)
    assert n==1,key
def only_text(d):
    d['models']=[m for m in d['models'] if m['kind']=='token' and not NON_TEXT.search(m['name'])]
    names={g for m in d['models'] for g in m['groups']}
    d['groups']={g:v for g,v in d['groups'].items() if g in names}
    model_ids.update(m['name'] for m in d['models'])
    return d
model_ids=set()
embedded('official-data',lambda _: read_official_registry())
embedded('data',only_text)
def token_groups(d):
    d['groups']={g:{m:p for m,p in prices.items() if m in model_ids} for g,prices in d['groups'].items() if any(m in model_ids for m in prices)}
    return d
embedded('group-price-data',token_groups)
def text_catalog(d):
    d['models']=[a for a in d['models'] if not NON_TEXT.search(a[0]) and amount(a[1]) and amount(a[2])]
    return d
embedded('mp-catalog',text_catalog)
payload['rows']=[r for r in payload['rows'] if qualified(r)]
image_rows=json.loads(Path('openrouter_images.json').read_text())
assert all(qualified(r) and r['origin']=='openrouter' and r['media']=='image' for r in image_rows)
payload['rows']+=image_rows
payload.pop('packages',None)
for k,info in payload['sources'].items():
    info['models']=len({r['id'] for r in payload['rows'] if r['origin']==k})
    info.pop('apiOnly',None)
    info.pop('packages',None)
    info.pop('packageAsOf',None)
    if not info['models']:
        info['note']='公开资料未给出可核实的精确 Token 实价；仅保留源站入口，不展示推算价。'
extra=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
mark="</script><script>\n(() => {"
i=s.rfind("<script>")-len("</script>")
assert i>0
s=s[:i+9]+'<script type="application/json" id="mp-extra">'+extra+'</script><script>'+Path('dashboard.js').read_text()+'</script></body></html>\n'
s=apply_station_template(s,Path('vendors.js').read_text())
Path('index.html').write_text(s)
print('built',len(s))
