import re

"""Adapt the pinned Qianqianye renderer into the shared per-station view."""
def apply(s, vendor_code):
    def one(old,new):
        nonlocal s
        assert s.count(old)==1, old
        s=s.replace(old,new,1)
    one('<div id="mp-qian">','<div id="mp-qian"><h2 id="station-title" class="dash-heading"></h2>')
    one('<div class="filters" aria-label="筛选模型">','<div class="filters" aria-label="筛选模型"><div class="filter"><span class="filter-label" id="station-scope-label">站点</span><div class="chips station-chips" id="station-sites" role="group" aria-labelledby="station-scope-label"></div></div>')
    for cls,id in [('notice','station-notice'),('official-asof','station-official')]:
        one('<p class="'+cls+'">','<p class="'+cls+'" id="'+id+'">')
    for facet in ('protocol','group','rate'):
        s,n=re.subn(r'<div class="filter"><span class="filter-label"[^<]*</span><div class="chips" id="'+facet+r'"[^>]*></div></div>', '', s, count=1)
        assert n==1,facet
    one('id="l-k">定价类型','id="l-k">模型类型')
    one('搜索模型、厂商或接口','搜索模型、厂商或分组')
    a=s.index('const data=JSON.parse(document.getElementById(\'data\')')
    b=s.index('const labels=',a)
    s=s[:a]+'''const get=id=>document.getElementById(id);
'''+vendor_code+'''
const qianData=JSON.parse(get('data').textContent);
let data=qianData, station=null, groups=[], groupList=[], placements=[];
let selectedVendors=new Set(), vendorChanged=()=>{}, typeChanged=()=>{}, compareLink;
function drawVendors(){
 get('vendor').replaceChildren();
 buttons('vendor',primaryVendors,x=>x,x=>x==='Anthropic'?'warm':'typed');
}
function pressFacet(k,v){return k==='vendor'?(v?selectedVendors.has(v):selectedVendors.size===0):st[k]===v;}
function updateVendor(v){
 if(!v)selectedVendors.clear();
 else if(selectedVendors.has(v))selectedVendors.delete(v);
 else selectedVendors.add(v);
 vendorChanged(primaryVendors.filter(v=>selectedVendors.has(v)));
}

'''+s[b:]
    a=s.index("get('asof').textContent=data.asOf;")
    b=s.index('function buttons',a)
    s=s[:a]+'''const qianNotice=get('station-notice').innerHTML;
const fmt=new Intl.NumberFormat('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:12});
function venueMoney(p,c){
 if(p===null||p===undefined||p===''||!Number.isFinite(Number(p))||Number(p)<0)return '—';
 return (c==='CNY'?'¥':c==='USD'?'US$':'')+fmt.format(Number(p));
}
function link(href,label){
 return /^https:\\/\\//.test(href||'')?'<a class="official-source" href="'+esc(href)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+'</a>':'';
}
function onStation(info,list,stationOptions={}){
 station=info;
 data=info?{...info,groups:Object.create(null),models:list.map(r=>{
   const group=r.group||'公开目录';
   return {name:r.modelId||r.id,sortName:r.id,vendor:canonicalVendor(r.vendor),groups:[group],endpoint:Array.isArray(r.endpoint)?r.endpoint:[],
    kind:r.kind==='token'?'token':r.kind==='task'?'task':'request', media:r.media||'text', dynamic:r.tiers?.length>1, quote:r};
 })}:{...qianData,models:qianData.models.map(m=>({...m,vendor:canonicalVendor(m.vendor),media:'text'}))};
 const qian=!info;
 groups=qian?Object.keys(data.groups).filter(g=>data.models.some(m=>m.groups.includes(g))):[...new Set(data.models.flatMap(m=>m.groups))];
 groupList=qian?[...groups,'未标注分组']:groups;
 selectedVendors=new Set(stationOptions.vendors||[]);
 vendorChanged=stationOptions.onVendors||(()=>{});
 typeChanged=stationOptions.onType||(()=>{});
 compareLink=stationOptions.compareLink||(()=>'');
 for(const k of facetKeys){st[k]='';get(k).replaceChildren();}
 st.kind=['text','image'].includes(stationOptions.type)?stationOptions.type:'';
 get('q').value=stationOptions.query||'';get('all-versions').checked=false;openedFolds.clear();
 get('station-title').textContent=info?.name||'千千叶';
 get('station-notice').innerHTML=qian?qianNotice:esc(info.note)+' '+link(info.source,'源站定价 ↗');
 get('station-official').textContent='官方价为厂商公开 API 报价，与本站报价分开显示。— 表示未核实匹配报价，不代表免费。'+(qian?' 站内 ¥1 = $1 额度不是汇率。':'');
 get('asof').textContent=data.asOf;
 get('totals').textContent=(qian?data.models.length:new Set(data.models.map(m=>m.name)).size)+' 个模型 / '+groups.length+' 个分组';
 drawVendors();
 buttons('kind',['text','image'],x=>x==='text'?'文本':'生图',()=> '');
 placements=makePlacements();
 render();
}
'''+s[b:]
    a=s.index("buttons('vendor',vendors",s.index('function buttons('))
    b=s.index("const placements=data.models.flatMap",a)
    s=s[:a]+'''const facetKeys=['vendor','kind'];
function makePlacements(){return data.models.flatMap'''+s[b+len('const placements=data.models.flatMap'):]
    one("search:[model.name,model.vendor,group,", "search:[model.name,model.sortName,model.vendor,group,")
    one("kind:[model.kind]","kind:[model.media]")
    one("});\nfunction facets(q){","});}\nfunction facets(q){")
    one("String(st[target]===v)", "String(pressFacet(target,v))")
    one("st[target]=st[target]===v?'':v;render()", """if(target==='vendor'){
    updateVendor(v);
   }else {st[target]=st[target]===v?'':v; if(target==='kind')typeChanged(st.kind);}
   render()""")
    one("st[k]&&!p.values[k].includes(st[k])","k==='vendor'?selectedVendors.size&&!p.values.vendor.some(v=>selectedVendors.has(v)):st[k]&&!p.values[k].includes(st[k])")
    one("value!==st[k]&&!available[k].has(value)", "!pressFacet(k,value)&&!available[k].has(value)")
    one("String(value===st[k])","String(pressFacet(k,value))")
    one("!q&&!Object.values(st).some(Boolean)","!q&&!selectedVendors.size&&!st.kind")
    one("get('q').value='';render();get('q').focus()", "get('q').value='';updateVendor('');typeChanged('');drawVendors();render();get('q').focus()")
    one("没有匹配的模型，请调整筛选或搜索词。", "当前站点无匹配模型。保留厂商筛选，可切换站点或清除筛选。")
    one("if(q&&!p.search.includes(q))continue;","if(q&&!q.split(/\\s+/).every(w=>p.search.includes(w)))continue;")
    one("function officialCell(m){","""function officialEntry(m){
 const byVendor=Object.hasOwn(official.exact||{},m.vendor)?official.exact[m.vendor]:null;
 const exact=byVendor&&Object.hasOwn(byVendor,m.name)?byVendor[m.name]:null;
 if(exact&&exact.media===m.media)return exact;
 return !m.quote?.ref&&Object.hasOwn(official.models,m.name)?official.models[m.name]:null;
}
function officialCell(m){""")
    one("const p=Object.hasOwn(official.models,m.name)?official.models[m.name]:null;", """const p=officialEntry(m);
 if(!p?.lines?.length&&m.quote?.ref){
  const r=m.quote;
  return '<td class="official-price"><strong>'+esc(r.ref)+'</strong><div class="official-meta">站方列出的参考基准 · '+esc(r.basis)+' · '+link(r.link||station.source,'来源 ↗')+'</div></td>';
 }""")
    one("if(!p)return '<td class=\"official-price official-empty\">未核实同名官方报价</td>';", """if(!p?.lines?.length)return '<td class="official-price official-empty"><span aria-label="未核实官方报价" title="'+esc(p?.note||'未核实与此模型匹配的官方报价')+'">—</span></td>';""")
    one("const url=official.sources[p.source]", "const url=p.url||official.sources[p.source]")
    one("""esc(p.note),cite""", """esc(p.note),esc(p.checkedOn?'核价 '+p.checkedOn:''),cite""")
    one("function row(m,legacy,control='',groupPrices){","""function stationPrice(r,token){
 const cell=(inside)=>'<td class="price">'+inside+'</td>';
 if(token)return [0,1,2].map(i=>cell(r.tiers?.length?r.tiers.map(t=>'<span class="price-tier">'+(t.label?'<span class="tier-label">'+esc(t.label)+'</span>':'')+'<span class="tier-amount">'+venueMoney(t.p[i],r.currency)+'</span></span>').join(''):(i===0?(r.ref?'仅相对折扣':'未公开'):'—'))).join('');
 if(!Array.isArray(r.range)||r.range[0]==null)return cell(r.ref?'仅相对折扣':'未公开');
 const [a,b]=r.range;
 return cell(venueMoney(a,r.currency)+(b!=null&&b!==a?' – '+venueMoney(b,r.currency):''));
}
function stationNotes(r){
 const tierNotes=(r.tiers||[]).flatMap(t=>{
  const entries=Object.entries(t.extra||{}).filter(([,v])=>v!=null);
  if(t.p[3]!=null&&!entries.some(([label,v])=>/缓存写|cache write/i.test(label)&&String(v)===String(t.p[3])))entries.unshift(['缓存写入',t.p[3]]);
  return entries.length?[(t.label?t.label+'：':'')+entries.map(([label,v])=>label+' '+venueMoney(v,r.currency)).join(' · ')]:[];
 });
 const notes=[r.basis, r.ref?(r.detail?'相对官方：'+r.detail+'；非实付报价':'非实付报价'):'',...tierNotes,...(r.notes||[]),...(r.extraCharges||[])].filter(Boolean);
 return notes.map(n=>'<span class="tier-rule">'+esc(n)+'</span>').join('')+(r.link?'<span class="tier-rule">'+link(r.link,'模型来源 ↗')+'</span>':'');
}
function row(m,legacy,control='',groupPrices){""")
    one("const rule=(mobile=false)=>tiered?", "const rule=(mobile=false)=>m.quote?stationNotes(m.quote):tiered?")
    one("""+'<span class="mobile-billing">""", """+compareLink(m)+'<span class="mobile-billing">""")
    one("if(token)price=[0,1,2]", "if(m.quote)price=stationPrice(m.quote,token);\nelse if(token)price=[0,1,2]")
    # Same label appears once on narrow screens and once in the desktop billing column.
    assert s.count("esc(kinds[m.kind]||m.kind)")==2
    s=s.replace("esc(kinds[m.kind]||m.kind)", "esc(m.media==='video'?'视频':m.media==='image'?'生图':kinds[m.kind]||m.kind)")
    one("const prices=ms.map(m=>official.models[m.name])","const prices=ms.map(officialEntry)")
    one("const groupPrices=groupPriceInfo.groups[section], standLabel=groupPrices?'千千叶分组价':'千千叶标准价';", """const groupPrices=station?null:groupPriceInfo.groups[section], standLabel=station?esc(station.name+' 报价'):groupPrices?'千千叶分组价':'千千叶标准价';
const priceUnit=station?[...new Set(ms.map(m=>m.quote?.basis).filter(Boolean))].join(' · '):(token?unit:kind==='request'?'每次':'每条视频');""")
    assert s.count("+unit+'</span></th>'")==2
    s=s.replace("+unit+'</span></th>'","+esc(priceUnit)+'</span></th>'")
    one('scope="col">输入</th><th class="price" scope="col">输出</th>',"""scope="col">'+(ms.every(m=>m.media==='image')?'图像输入':'输入')+'</th><th class="price" scope="col">'+(ms.every(m=>m.media==='image')?'图像输出':'输出')+'</th>""")
    one("const k=sortKey(m.name);","const k=sortKey((m.sortName||m.name).toLowerCase());")
    one("const hit=pattern.exec(m.name);","const hit=pattern.exec((m.sortName||m.name).toLowerCase());")
    one("厂商识别与接口兼容协议独立；各筛选互相校验：当前无匹配的选项置灰，已选条件保留。","仅收录公开可核实的文本和生图 Token 报价；当前无匹配的选项置灰。")
    one("Object.hasOwn(groupPriceInfo.groups,g)?","!station&&Object.hasOwn(groupPriceInfo.groups,g)?")
    one("setTimeout(()=>get('toast').hidden=true,2500)});render();","setTimeout(()=>get('toast').hidden=true,2500)});\nwindow.modelPlazaStation=Object.freeze({show:onStation,query:()=>get('q').value,type:()=>st.kind,canonicalVendor,primaryVendors,officialEntry,officialSources:official.sources});")
    return s
