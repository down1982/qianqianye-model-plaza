import re,json
from station_template import apply as apply_station_template
from pathlib import Path
s=Path('baseline.html').read_text()
def replace_one(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new,1)
replace_one('</style></head>',Path('dashboard.css').read_text()+'</style></head>')
replace_one('分站查看，也能并排核对同名模型的报价。','先看 Claude、GPT、Gemini，再核对渠道、币种与使用条件。')
navigation='<nav class="mp-nav" aria-label="切换报价视图"><a data-view="overview" href="?view=overview">总览</a><a data-view="compare" href="?view=compare">重点文本</a><a data-view="domestic" href="?view=domestic">国模精选</a><a data-view="image" href="?view=image">生图</a><a data-view="video" href="?view=video">视频</a><a data-view="packages" href="?view=packages">套餐</a></nav>'
s,n=re.subn(r'<nav class="mp-nav".*?</nav>',navigation,s,flags=re.S)
assert n==1
s,n=re.subn(r'<details id="mp-datasources" class="mp-source-details">.*?</details>', '<details id="mp-datasources" class="mp-source-details"><summary>来源与快照时间</summary><ul id="mp-source-list"></ul></details>',s,flags=re.S)
assert n==1
body='''<section id="mp-other" hidden><h2 class="dash-heading" id="mp-heading"></h2><p id="mp-caption" class="mp-note"></p><div id="mp-cross-site" class="filter" hidden><span class="filter-label" id="mp-cross-site-label">站点</span><div class="chips station-chips" id="mp-filter" role="group" aria-labelledby="mp-cross-site-label"></div></div><div id="mp-controls" class="mp-ctrl"><label>搜索模型或分组<input id="mp-query" type="search" autocomplete="off" placeholder="例如 GPT-6.2-sol"></label><label id="mp-family-wrap">系列<select id="mp-family"></select></label></div><p class="mp-coverage" id="mp-count" role="status"></p><div id="mp-out"></div><button type="button" class="pill mp-more" id="mp-more" hidden>显示更多</button></section>'''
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
extra=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
mark="</script><script>\n(() => {"
i=s.rfind("<script>")-len("</script>")
assert i>0
s=s[:i+9]+'<script type="application/json" id="mp-extra">'+extra+'</script><script>'+Path('dashboard.js').read_text()+'</script></body></html>\n'
s=apply_station_template(s,Path('vendors.js').read_text())
Path('index.html').write_text(s)
print('built',len(s))
