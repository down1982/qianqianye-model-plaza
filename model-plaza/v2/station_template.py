import re

"""Adapt the pinned Qianqianye renderer into the shared per-station view."""
def apply(s, vendor_code):
    def one(old,new):
        nonlocal s
        assert s.count(old)==1, old
        s=s.replace(old,new,1)
    # The shared dashboard filters the raw records before table generation.
    a=s.index("const data=JSON.parse(document.getElementById('data')")
    b=s.index("const cash=",a)
    s=s[:a]+'''const get=id=>document.getElementById(id);
'''+vendor_code+'''
const data=JSON.parse(get('data').textContent);
const qianModels=new Map(data.models.map(m=>[m.name,m]));
let station,compareLink;
'''+s[b:]
    one("get('official-date').textContent=official.asOf;","")
    one("const openedFolds=new Set();","")
    a=s.index("get('asof').textContent=data.asOf;")
    b=s.index('const tokenUnit=',a)
    s=s[:a]+'''const fmt=new Intl.NumberFormat('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:12});
function venueMoney(p,c){
 if(p===null||p===undefined||p===''||!Number.isFinite(Number(p))||Number(p)<0)return '—';
 return (c==='CNY'?'¥':c==='USD'?'US$':c==='EUR'?'€':'')+fmt.format(Number(p));
}
function link(href,label){
 return /^https:\\/\\//.test(href||'')?'<a class="official-source" href="'+esc(href)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+'</a>':'';
}
function onStation(info,list,linkFor,credit){
 station=info?{...info,credit}:null;
 compareLink=linkFor;
 const groups=new Map();
 for(const r of list){
  const group=r.group||'公开目录';
  const m=info?{name:r.modelId||r.id,sortName:r.id,dynamic:r.tiers.length>1,quote:r}:qianModels.get(r.id);
  if(!groups.has(group))groups.set(group,[]);
  groups.get(group).push({...m,kind:r.kind,media:r.media||'text',vendor:r.vendor,record:r});
 }
 const order=info?[...groups.keys()]:Object.keys(data.groups).filter(g=>groups.has(g));
 return order.map((g,i)=>block(g,groups.get(g),i)).join('');
}
'''+s[b:]
    one("function officialCell(m){","""const officialExactIds=new Set(Object.values(official.exact||{}).flatMap(Object.keys));
function officialEntry(m){
 const byVendor=Object.hasOwn(official.exact||{},m.vendor)?official.exact[m.vendor]:null;
 const record=m.record||m;
 const ids=[...new Set([record.id,m.name,record.modelId].filter(Boolean))];
 const candidates=byVendor?ids.map(id=>Object.hasOwn(byVendor,id)?byVendor[id]:null).filter(x=>x?.media===m.media):[];
 if(new Set(candidates.map(x=>x.modelId)).size>1)return {status:'unverified',note:'报价型号标识冲突，未核实同款官方价'};
 if(candidates.length)return candidates[0];
 if(ids.some(id=>officialExactIds.has(id)))return null;
 const id=record.id||m.name;
 return !(record.ref||m.quote?.ref)&&Object.hasOwn(official.models,id)?official.models[id]:null;
}
function officialStatus(p){
 return ({retired:'官方已下架',no_comparable:'无可比官方价',unverified:'官方价未核实'})[p?.status]||'官方价未核实';
}
function officialCell(m){""")
    one("const p=Object.hasOwn(official.models,m.name)?official.models[m.name]:null;", """const p=officialEntry(m);
 if(!p?.lines?.length&&m.quote?.ref&&!p?.status){
  const r=m.quote;
  return '<td class="official-price"><strong>'+esc(r.ref)+'</strong><div class="official-meta">站方列出的参考基准 · '+esc(r.basis)+' · '+link(r.link||station.source,'来源 ↗')+'</div></td>';
 }""")
    one("if(!p)return '<td class=\"official-price official-empty\">未核实同名官方报价</td>';", """if(!p?.lines?.length){
  const title=officialStatus(p), url=p?.url||official.sources[p?.source];
  return '<td class="official-price official-empty"><strong>'+esc(title)+'</strong>'+
   '<div class="official-meta">'+[esc(p?.note),link(url,'来源 ↗')].filter(Boolean).join(' · ')+'</div></td>';
 }""")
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
function row(m,groupPrices){""")
    a=s.index("return '<tr data-model'")
    b=s.index('<img class="vendor-icon model-mark"',a)
    s=s[:a]+'''return '<tr data-model><td class="model-col">'''+s[b:]
    one("""+(control?'<div>'+control+'</div>':'')""",'')
    one("const rule=(mobile=false)=>tiered?", "const rule=(mobile=false)=>m.quote?stationNotes(m.quote):tiered?")
    one("""+'<span class="mobile-billing">""", """+compareLink(m.record)+'<span class="mobile-billing">""")
    one("if(token)price=[0,1,2]", "if(m.quote)price=stationPrice(m.quote,token);\nelse if(token)price=[0,1,2]")
    # Same label appears once on narrow screens and once in the desktop billing column.
    assert s.count("esc(kinds[m.kind]||m.kind)")==2
    s=s.replace("esc(kinds[m.kind]||m.kind)", "esc(m.media==='video'?'视频':m.media==='image'?'生图':kinds[m.kind]||m.kind)")
    one("const prices=ms.map(m=>official.models[m.name])","const prices=ms.map(officialEntry)")
    one("const groupPrices=groupPriceInfo.groups[section], standLabel=groupPrices?'千千叶分组价':'千千叶标准价';", """const groupPrices=station?null:groupPriceInfo.groups[section], standLabel=station?esc(station.name+' 报价'):groupPrices?'千千叶分组价':'千千叶标准价';
const priceUnit=station?[...new Set(ms.map(m=>m.quote?.basis).filter(Boolean).map(b=>station.credit&&!b.startsWith('站内额度')?'站内额度 / '+b:b))].join(' · '):(token?unit:kind==='request'?'每次':'每条视频');""")
    assert s.count("+unit+'</span></th>'")==2
    s=s.replace("+unit+'</span></th>'","+esc(priceUnit)+'</span></th>'")
    one('scope="col">输入</th><th class="price" scope="col">输出</th>',"""scope="col">'+(ms.every(m=>m.media==='image')?'图像输入':'输入')+'</th><th class="price" scope="col">'+(ms.every(m=>m.media==='image')?'图像输出':'输出')+'</th>""")
    one("const k=sortKey(m.name);","const k=sortKey((m.sortName||m.name).toLowerCase());")
    # No historical rows, disclosure buttons or hidden counts in the output.
    a=s.index('// Only fold clear versions')
    b=s.index('function block(',a)
    s=s[:a]+s[b:]
    one("function pricingTable(ms,kind,i,section,tableId,shouldFold)", "function pricingTable(ms,kind,i,section)")
    one("versionRows(ms,section,kind,tableId,shouldFold,groupPrices)", "ms.map(m=>row(m,groupPrices)).join('')")
    one("function block(g,ms,i,shouldFold){const mult=data.groups[g]", "function block(g,ms,i){const mult=station?null:data.groups[g]")
    one("pricingTable(sortModels(items),k,j,g,i+'-'+j,shouldFold)", "pricingTable(sortModels(items),k,j,g)")
    one("Object.hasOwn(groupPriceInfo.groups,g)?","!station&&Object.hasOwn(groupPriceInfo.groups,g)?")
    a=s.index('function render(){const q=',s.index('function block('))
    b=s.index("const b=e.target.closest('button[data-copy]')",a)
    s=s[:a]+"get('results').addEventListener('click',async e=>{"+s[b:]
    one("setTimeout(()=>get('toast').hidden=true,2500)});render();","""setTimeout(()=>get('toast').hidden=true,2500)});
window.modelPlazaStation=Object.freeze({show:onStation,canonicalVendor,primaryVendors,vendorSrc,officialEntry,officialStatus,officialSources:official.sources,officialAsOf:official.asOf});""")
    return s
