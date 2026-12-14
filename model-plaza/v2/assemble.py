import argparse,re,json
from station_template import apply as apply_station_template
from pathlib import Path
from official_registry import read as read_official_registry
from token_scope import NON_TEXT, amount, qualified
parser=argparse.ArgumentParser()
parser.add_argument('--legacy-test-fixture',type=Path,help='Write the original unfiltered build to a separate local test fixture.')
args=parser.parse_args()
if args.legacy_test_fixture and args.legacy_test_fixture.resolve().name=='index.html':
    parser.error('Legacy test fixture must not be named index.html.')
archived=set(json.loads(Path('archived-stations.json').read_text())) if not args.legacy_test_fixture else set()
s=Path('baseline.html').read_text()
def replace_one(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new,1)
# Drop the superseded folding UI and the original page navigation styles.
s=s[:s.index('.fold-button{')]+s[s.index('.official-price{'):]
s=re.sub(r'\.(?:legacy-row td\.official-price|official-asof(?: time)?)\{[^}]*\}', '', s)
s=s[:s.index('.mp-intro{')]+s[s.index('</style></head>'):]
replace_one('</style></head>',Path('dashboard.css').read_text()+'</style></head>')
# Keep the original brand mark, search icon and billing terms in the shared layout.
layout=Path('layout.html').read_text()
for key,pattern in [('brand',r'<div class="brand">(.*?)</div>'),
                    ('search',r'<div class="search-wrap">(.*?)<input'),
                    ('notice',r'<p class="notice">(.*?)</p>')]:
    [value]=re.findall(pattern,s,re.S)
    assert layout.count('{{'+key+'}}')==1
    layout=layout.replace('{{'+key+'}}',value)
s=s[:s.index('<header>')]+layout+s[s.index('</main>')+len('</main>'):]
payload=json.loads(Path('extra.json').read_text())
for source_file in sorted(Path('sources').glob('*.json')):
    addition=json.loads(source_file.read_text())
    key=source_file.stem
    if re.fullmatch(r'[a-z][a-z0-9-]+',key) is None or key in {*payload['sources'],'qianqianye','openrouter','overview','models','compare','domestic','image','video','packages'}:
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
    d['models']=[] if 'openrouter' in archived else [a for a in d['models'] if not NON_TEXT.search(a[0]) and amount(a[1]) and amount(a[2])]
    return d
embedded('mp-catalog',text_catalog)
payload['rows']=[r for r in payload['rows'] if qualified(r)]
image_rows=json.loads(Path('openrouter_images.json').read_text())
assert all(qualified(r) and r['origin']=='openrouter' and r['media']=='image' for r in image_rows)
payload['rows']+=image_rows
payload.pop('packages',None)
payload['archivedStations']=sorted(archived)
payload['rows']=[r for r in payload['rows'] if r['origin'] not in archived]
payload['sources']={k:v for k,v in payload['sources'].items() if k not in archived}
for k,info in payload['sources'].items():
    info['models']=len({r['id'] for r in payload['rows'] if r['origin']==k})
    info.pop('apiOnly',None)
    info.pop('packages',None)
    info.pop('packageAsOf',None)
    if not info['models']:
        info['note']='公开资料未给出可核实的精确 Token 实价；仅保留源站入口，不展示推算价。'
extra=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
i=s.rfind("<script>")-len("</script>")
assert i>0
s=s[:i+9]+'<script type="application/json" id="mp-extra">'+extra+'</script><script>'+Path('model_filters.js').read_text()+'\n'+Path('dashboard.js').read_text()+'</script></body></html>\n'
s=apply_station_template(s,Path('vendors.js').read_text())
(args.legacy_test_fixture or Path('index.html')).write_text(s)
print('built',len(s))
