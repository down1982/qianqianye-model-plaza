(() => {
 'use strict';
 const $=id=>document.getElementById(id), parse=id=>JSON.parse($(id).textContent);
 const qdata=parse('data'), qp=parse('group-price-data'), or=parse('mp-catalog'), extra=parse('mp-extra');
 const sources={
  qianqianye:{name:'千千叶',asOf:qdata.asOf,source:qdata.source,models:qdata.models.length,note:'已审核分组人民币报价，保留长上下文及峰谷条件。'},
  ...extra.sources, ...(!extra.archivedStations?.includes('openrouter')?{openrouter:{name:'OpenRouter',asOf:or.asOf,source:'https://openrouter.ai/models',models:or.models.length+new Set(extra.rows.filter(r=>r.origin==='openrouter').map(r=>r.modelId)).size,note:'公开文本基础价，以及专用端点可核实的图像 Token 费率。'}}:{})
 };
 const order=Object.keys(sources);
 const esc=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
 const num=new Intl.NumberFormat('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:12});
 const sym=c=>c==='CNY'?'¥':c==='USD'?'US$':c==='EUR'?'€':'';
 const money=(p,c)=>p!=null && p!=='' && Number.isFinite(Number(p)) && Number(p)>=0?sym(c)+num.format(p):'—';
 const token=(v,c,extra,media)=>[...(media==='image'?['图像输入','图像输出','缓存读','缓存写']:['输入','输出','缓存读','缓存写']).map((k,i)=>[k,v[i]]),...Object.entries(extra||{})].map(([k,n])=>'<span>'+esc(k)+' <b>'+money(n,c)+'</b></span>').join('');
 const qRows=qdata.models.flatMap(m=>m.groups.map(group=>{
   const p=qp.groups[group]?.[m.name];const kind=m.kind;
   return {origin:'qianqianye',id:m.name,vendor:m.vendor,group,kind,currency:'CNY',basis:kind==='token'?'百万 Token':kind==='video'?'条视频':'次',
   tiers:kind==='token'?(p?.tiers?.map(([label,p])=>({label,p}))||(Array.isArray(p)?[{label:'',p}]:[])):[],
   range:kind==='token'?null:p,notes:p?.rule?[p.rule]:[]};
 }));
 const canon=window.modelPlazaStation.canonicalVendor;
 const orRows=or.models.map(a=>{const [provider,id]=a[0].split('/');return{origin:'openrouter',id,modelId:a[0],vendor:provider,kind:'token',currency:'USD',basis:'百万 Token',group:'公开目录',
 tiers:[{label:'',p:a.slice(1,4)}],notes:a[4]?['目录基础价，另有计价条件']:[],link:'https://openrouter.ai/'+a[0].split('/').map(encodeURIComponent).join('/')};});
 const rows=[...qRows,...extra.rows,...orRows];
 const {groups,series,all,labels,seriesOf,release,latestRows}=modelFilters;
 const stationUI=window.modelPlazaStation;
 const vendors=stationUI.primaryVendors;
 const scopes=['models',...order];
 const scopeName=k=>k==='models'?'全部站点':sources[k].name;
 const sourceLink=(href,label)=>'<a href="'+esc(href)+'" target="_blank" rel="noopener noreferrer">'+label+'</a>';
 const opts=(vals,label,heading)=>'<option value="">'+heading+'</option>'+vals.map(k=>'<option value="'+esc(k)+'">'+esc(label(k))+'</option>').join('');
 const comparison=$('comparison');
 // Exact price identity is independent of display series and version grouping.
 const key=r=>JSON.stringify([r.vendor,r.id,r.media,r.vendor==='未标注'?r.origin:'']);
 const quotes=new Map();
 for(const r of rows){
  r.vendor=canon(r.vendor);
  r.media=r.media||'text';
  r.key=key(r);
  r.series=seriesOf(r);
  r.release=release(r);
  r.search=[r.id,r.modelId,r.vendor,r.group,sources[r.origin].name].join(' ').toLowerCase();
  if(!quotes.has(r.key))quotes.set(r.key,[]);
  quotes.get(r.key).push(r);
 }
 const siteCounts=new Map([...quotes].map(([key,items])=>[key,new Set(items.map(r=>r.origin)).size]));
 const catalog=new Map(scopes.map(k=>{
  const list=k==='models'?rows:rows.filter(r=>r.origin===k);
  return [k,{list,latest:latestRows(list)}];
 }));
 const distinct=list=>new Set(list.map(r=>r.key)).size;
 const seriesNames={claude:'Claude',gpt:'GPT',gemini:'Gemini',domestic:'国模',image:'生图'};
 function home(){
  const comparable=[...siteCounts.values()].filter(n=>n>1).length;
  $('mp-count').textContent=order.length+' 个站点 · '+quotes.size+' 个型号 · '+comparable+' 个可跨站对照';
  $('mp-out').innerHTML='<div class="dash-feature">'+['claude','gpt','gemini'].map(k=>{
   const n=distinct(catalog.get('models').latest.filter(r=>groups[k].includes(r.series)));
   return '<a class="dash-lane" href="?view=models&amp;pick='+k+'"><strong>'+seriesNames[k]+'</strong><small>'+n+' 个型号 →</small><span>'+Object.values(series[k]).join(' · ')+'</span></a>';
  }).join('')+'</div><div class="dash-sources">'+order.map(k=>{
   const s=sources[k];
   return '<a class="dash-source-card" href="?view='+k+'"><strong>'+esc(s.name)+'</strong><small>'+s.models+' 个公开模型</small><span>'+esc(s.note)+'</span></a>';
  }).join('')+'</div>';
 }

 let view,state,limit;
 function readState(params){
  const route=params.get('view')||'overview';
  const legacy=['compare','domestic','image'].includes(route);
  view=legacy?(order.includes(params.get('site'))?params.get('site'):'models'):scopes.includes(route)?route:extra.archivedStations?.includes(route)?'models':'overview';
  let picked=(params.get('pick')||'').split(',');
  if(legacy){
   const f=params.get('family');
   const validFamily=route==='compare'?['claude','gpt','gemini'].includes(f):route==='domestic'&&groups.domestic.includes(f);
   picked=[validFamily?f:route];
  }
  const selected=new Set(picked.flatMap(k=>Object.hasOwn(groups,k)?groups[k]:all.includes(k)?[k]:[]));
  const type=params.get('type');
  return {selected,vendors:new Set(params.getAll('vendor').map(canon).filter(v=>vendors.includes(v))),
   type:['text','image'].includes(type)?type:'',query:params.get('q')||'',
   latest:params.get('versions')!=='all',multi:params.get('multi')==='1'};
 }
 function quoteURL(k){
  const p=new URLSearchParams({view:k});
  for(const v of vendors)if(state.vendors.has(v))p.append('vendor',v);
  if(state.type)p.set('type',state.type);
  if(state.query)p.set('q',state.query);
  if(!state.latest)p.set('versions','all');
  if(state.multi)p.set('multi','1');
  if(state.selected.size){
   const remaining=new Set(state.selected),picked=[];
   for(const name of ['compare',...Object.keys(series)]){
    if(groups[name].every(k=>remaining.has(k))){
     picked.push(name);
     for(const k of groups[name])remaining.delete(k);
    }
   }
   p.set('pick',picked.concat(all.filter(k=>remaining.has(k))).join(','));
  }
  return '?'+p;
 }
 function compareLink(row){
  const params=new URLSearchParams({model:row.id,maker:row.vendor,media:row.media});
  if(view==='models'&&row.vendor==='未标注')params.set('origin',row.origin);
  const href=quoteURL(view)+'&'+params,n=siteCounts.get(row.key);
  const label=view==='models'?'完整对照':'跨站对照';
  return '<a class="compare-link" href="'+esc(href)+'" data-key="'+esc(row.key)+'" aria-label="'+esc(row.id)+' '+label+'，'+n+' 站">'+
   label+(view==='models'?' →':' · '+n+' 站')+'</a>';
 }

 function controls(){
  $('station-sites').innerHTML=scopes.map(k=>'<a class="pill station-pill" data-station="'+k+'">'+esc(scopeName(k))+'</a>').join('');
  const chip=(value,label,icon='')=>'<button type="button" class="pill'+(icon?' vendor-pill':'')+'" data-value="'+esc(value)+'">'+icon+esc(label)+'</button>';
  $('vendor').innerHTML=chip('','全部')+vendors.map(v=>chip(v,v,'<img class="vendor-icon" src="'+stationUI.vendorSrc(v)+'" alt="">')).join('');
  $('kind').innerHTML=chip('','全部类型')+chip('text','文本')+chip('image','生图');
  $('series-list').innerHTML=Object.keys(series).map(k=>
   '<div class="series-row"><button type="button" class="series-group" data-batch="'+k+'" title="整组选择或取消">'+seriesNames[k]+'</button><div class="chips">'+
    groups[k].map(id=>'<button type="button" class="pill" data-series="'+id+'">'+labels[id]+'</button>').join('')+'</div></div>'
  ).join('');
 }
 function updateButtons(container,selected,available){
  for(const b of $(container).children){
   const k=b.dataset.value,checked=k?selected.has(k):!selected.size;
   b.setAttribute('aria-pressed',String(checked));
   b.disabled=!!k&&!checked&&!available.has(k);
  }
 }
 function updateSelection(available){
  const picked=state.selected;
  for(const b of document.querySelectorAll('[data-batch]')){
   const k=b.dataset.batch,ids=groups[k]||[];
   const n=ids.filter(id=>picked.has(id)).length;
   b.setAttribute('aria-pressed',k==='all'?String(!picked.size):n===ids.length?'true':n?'mixed':'false');
   b.disabled=k!=='all'&&!n&&!ids.some(id=>available.has(id));
  }
  for(const b of document.querySelectorAll('[data-series]')){
   const id=b.dataset.series;
   b.setAttribute('aria-pressed',String(picked.has(id)));
   b.disabled=!picked.has(id)&&!available.has(id);
  }
  $('choose-series').innerHTML='自选<span>系列</span>'+(picked.size?' · '+picked.size:'');
 }
 function selectSeries(ids){
  const selected=state.selected;
  if(!ids)selected.clear();
  else if(ids.every(id=>selected.has(id)))ids.forEach(id=>selected.delete(id));
  else ids.forEach(id=>selected.add(id));
  change(true);
 }
 function filtered(base,update=true){
  const terms=state.query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const makers=new Set(),types=new Set(),choices=new Set(),matches=[];
  for(const r of base){
   if(state.multi&&siteCounts.get(r.key)<2||!terms.every(w=>r.search.includes(w)))continue;
   const maker=!state.vendors.size||state.vendors.has(r.vendor);
   const kind=!state.type||r.media===state.type;
   const picked=!state.selected.size||state.selected.has(r.series);
   if(kind&&picked)makers.add(r.vendor);
   if(maker&&picked)types.add(r.media);
   if(maker&&kind)choices.add(r.series);
   if(maker&&kind&&picked)matches.push(r);
  }
  if(update){
   updateButtons('vendor',state.vendors,makers);
   updateButtons('kind',new Set(state.type?[state.type]:[]),types);
   updateSelection(choices);
  }
  return matches;
 }

 function modelName(id){
  // Color only portions of the real ID. Text selection preserves it verbatim.
  const [,prefix,name,suffix]=/^([^/]+\/)?(.*?)((?:-high|-pro)?(?::[\w-]+)?)$/i.exec(id);
  return (prefix?'<span class="route-prefix">'+esc(prefix)+'</span>':'')+esc(name)+
   (suffix?'<span class="id-suffix">'+esc(suffix)+'</span>':'');
 }
 function familyTitle(row){
  const seriesName=labels[row.series];
  if(!seriesName)return row.vendor==='未标注'?scopeName(row.origin)+' · 未标注':row.vendor;
  const parent=['claude','gpt','gemini'].find(k=>groups[k].includes(row.series));
  return (parent?seriesNames[parent]+' ':'')+seriesName;
 }
 function modelList(list){
  const {opened,target}=history.state||{};
  const {page,shown,total}=modelFilters.catalogPage(list,limit,target);
  limit=shown;
  $('mp-more').hidden=shown===total;
  $('mp-more').textContent='显示更多 · 还有 '+(total-shown)+' 个型号';
  function modelRow({row,items,sites}){
   const line=[...sites].map(k=>esc(scopeName(k))).join(' · ');
   const open=opened?opened.includes(row.key):target?target===row.key:total===1;
   return '<details class="dash-model"'+(open?' open':'')+'><summary>'+
    '<strong>'+modelName(row.id)+'</strong>'+
    '<span class="site-total'+(sites.size>1?' multiple':'')+'" title="当前筛选匹配的站点数">'+sites.size+' 站</span>'+
    '<span class="site-names">'+line+'</span></summary>'+
    '<div class="prices">'+compareLink(row)+briefRates(row,items)+'</div></details>';
  }
  return page.map(({row,count,size,releases})=>{
   const title=familyTitle(row);
   const maker=title===row.vendor?(row.media==='image'?'生图':'文本'):row.vendor;
   const single=releases.size===1?releases.keys().next().value:'';
   const heading='<div class="family-info"><div class="family-maker"><img class="vendor-icon" alt="" src="'+
    stationUI.vendorSrc(row.vendor)+'">'+esc(maker)+'</div><h2>'+esc(title)+
    (single?' <span class="family-version">'+esc(single)+'</span>':'')+'</h2>'+
    '<small>'+size+' 个型号 · '+count+' 条报价</small></div>';
   const models=Array.from(releases,([v,entries])=>{
    const group=releases.size>1?'<h3 class="version-heading">'+(v?'版本 '+esc(v):'其他型号')+'</h3>':'';
    return group+entries.map(modelRow).join('');
   }).join('');
   return '<section class="model-family'+(size<=2?' compact-family':'')+'" data-family="'+esc(row.series)+'" aria-label="'+esc(title)+'">'+
    '<div class="family-rail">'+heading+'</div><div class="family-rows">'+models+'</div></section>';
  }).join('');
 }
 function draw(){
  const scope=catalog.get(view),isAll=view==='models',s=sources[view];
  const list=filtered(state.latest?scope.latest:scope.list);
  $('latest').checked=state.latest;
  $('multi').checked=state.multi;
  $('reset').disabled=!(state.query||state.type||state.vendors.size||state.selected.size||!state.latest||state.multi);
  for(const a of $('station-sites').children){
   const k=a.dataset.station;
   a.setAttribute('href',quoteURL(k));
   if(k===view)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current');
  }
  $('station-title').textContent=scopeName(view)+' · 模型报价';
  $('count').textContent=scopeName(view)+' · '+distinct(list)+' 个型号 · '+list.length+' 条报价';
  $('terms').querySelector('summary').innerHTML='计费说明'+(isAll?'':'<span>· '+esc(s.asOf)+'</span>');
  $('station-notice').innerHTML=isAll?'仅对照同厂商、同 ID、同类型的报价。各站按原顺序展示首档，点档数查看其他分组和阶梯。额度不等于实付，— 表示未披露。完整对照包含缓存价、适用条件和来源。':
   (view==='qianqianye'?qianNotice:esc(s.note))+' '+sourceLink(s.source,'源站定价 ↗');
  $('mp-more').hidden=true;
  if(!scope.list.length){
   $('results').innerHTML='<p class="empty">'+esc(s.note)+' '+sourceLink(s.source,'查看源站 ↗')+'</p>';
  }else if(!list.length){
   const hasOlder=state.latest&&filtered(scope.list,false).length>0;
   $('results').innerHTML='<p class="empty">'+(hasOlder?'仅早期版本符合条件。<button class="reset" id="include-older">查看全部版本</button>':'当前条件下没有匹配型号。')+'<button class="reset" id="clear-empty">重置筛选</button></p>';
  }else{
   $('results').innerHTML=isAll?modelList(list):stationUI.show(view==='qianqianye'?null:s,list,compareLink,creditSites.has(view));
  }
 }
 function change(push=false){
  const url=quoteURL(view);
  if(location.search!==url)history[push?'pushState':'replaceState'](null,'',url);
  limit=12;
  draw();
 }
 // Keep credits and estimates separate even when the displayed symbol is USD.
 const qianNotice=$('station-notice').innerHTML;
 const qianTerms=$('station-notice').textContent;
 const creditSites=new Set(['aisz','flyrouter','relaxy','cloudflare']);
 function billing(r){
  if(creditSites.has(r.origin))return '站内额度 · '+r.currency+' / '+r.basis.replace(/^站内额度 \/ /,'');
  return (r.markupPct?'':'公开报价 · ')+r.currency+' / '+r.basis;
 }
 const officialFor=row=>stationUI.officialEntry(row);
 function officialQuote(row){
  const p=officialFor(row);
  if(!p?.lines?.length)return '<div class="compare-official"><strong>'+esc(stationUI.officialStatus(p))+'</strong> '+
   [esc(p?.note),sourceLink(p?.url||stationUI.officialSources[p?.source],'官方来源 ↗')].filter(Boolean).join(' · ')+'</div>';
  const amounts=p.lines.map(([k,v])=>'<span>'+esc(k)+' <b>'+esc(v)+'</b></span>').join('');
  return '<div class="compare-official"><strong>官方价格</strong> '+esc(p.unit)+amounts+
   '<small>'+[esc(p.note),esc(p.checkedOn),sourceLink(p.url||stationUI.officialSources[p.source],'官方来源 ↗')].filter(Boolean).join(' · ')+'</small></div>';
 }
 function compareRecord(r){
  const s=sources[r.origin];
  const notes=[r.origin==='qianqianye'?qianTerms:s.note,...(r.notes||[]),...(r.extraCharges||[])];
  const tiers=r.tiers.map(t=>'<div class="compare-tier">'+
   '<small>'+esc(t.label)+'</small>'+token(t.p,r.currency,t.extra,r.media)+'</div>').join('');
  return '<article data-origin="'+esc(r.origin)+'"><div class="compare-site">'+
   sourceLink(r.link||s.source,esc(s.name)+' ↗')+'<span>'+esc(r.group)+'</span>'+
   '<details><summary>适用条件</summary>'+esc(r.modelId||r.id)+' · '+esc(s.asOf)+'<br>'+notes.map(esc).join('<br>')+'</details>'+
   '</div><div>'+tiers+'</div></article>';
 }
 function priceSections(list,bySite=false){
  const sections=new Map();
  // Keep the originating station first, then other public rates, estimates and credits.
  const priority=r=>r.origin===view?0:creditSites.has(r.origin)?3:r.markupPct?2:1;
  for(const r of [...list].sort((a,b)=>priority(a)-priority(b))){
   const k=bySite?JSON.stringify([r.origin,billing(r)]):billing(r);
   if(!sections.has(k))sections.set(k,[]);
   sections.get(k).push(r);
  }
  return sections;
 }
 function priceBlocks(list){
  const blocks=Array.from(priceSections(list),([label,items])=>'<section class="compare-block"><h3>'+esc(label)+'</h3>'+
   items.map(compareRecord).join('')+'</section>');
  return blocks.join('');
 }
 // Show the first matching quote in source order, never a synthetic minimum.
 function briefSite(items){
  const first=items[0],name=scopeName(first.origin);
  const rates=items.flatMap(r=>r.tiers.map((tier,i)=>({row:r,tier,firstTier:i===0})));
  const multiGroup=quotes.get(first.key).filter(r=>r.origin===first.origin).length>1;
  const rateKey=JSON.stringify([first.key,first.origin,billing(first)]);
  const open=history.state?.expandedRates?.includes(rateKey)??false;
  const toggle=rates.length>1?'<button type="button" class="rate-toggle" data-rate-key="'+esc(rateKey)+'" aria-expanded="'+open+'" aria-label="'+
   esc(name)+' 的 '+rates.length+' 档报价">'+rates.length+' 档</button>':'';
  const currency={CNY:'人民币',USD:'美元',EUR:'欧元'}[first.currency]||first.currency;
  const label=creditSites.has(first.origin)?'站内额度':first.markupPct?'含 '+first.markupPct+'% 估算':currency;
  const lines=rates.map(({row:r,tier:t,firstTier},index)=>{
   const condition=[multiGroup?r.group:'',t.label].filter(Boolean).join(' · ');
   const site=index?'':sourceLink(r.link||sources[r.origin].source,esc(name));
   const note=(index?'':toggle)+esc(condition);
   return '<tr'+(firstTier?' data-origin="'+esc(r.origin)+'"':'')+(index&&!open?' hidden':'')+'>'+
    '<th scope="row">'+site+(note?'<small>'+note+'</small>':'')+'</th>'+
    '<td>'+esc(label)+'</td><td>'+money(t.p[0],r.currency)+'</td><td>'+money(t.p[1],r.currency)+'</td></tr>';
  });
  return '<tbody>'+lines.join('')+'</tbody>';
 }
 function briefOfficial(row,unit){
  const p=officialFor(row);
  const currency=p?.unit?.split(' / ')[0];
  if(!p?.lines?.length||row.media!=='text'||!['美元','人民币','欧元'].includes(currency)||p.unit!==currency+' / '+unit)return '';
  const values=Object.fromEntries(p.lines);
  if(values['输入']==null||values['输出']==null)return '';
  const note=p.note&&p.note!=='Anthropic 直连'?'<small>'+esc(p.note)+'</small>':'';
  return '<tbody class="rate-official"><tr><th scope="row">'+sourceLink(p.url||stationUI.officialSources[p.source],'官方参考')+
   note+'</th><td>'+esc(currency)+'</td><td>'+esc(values['输入'])+'</td><td>'+esc(values['输出'])+'</td></tr></tbody>';
 }
 function briefRates(row,items){
  const units=new Map();
  for(const group of priceSections(items,true).values()){
   const r=group[0];
   const unit=r.basis.replace(/^站内额度 \/ /,'').replace(/（含 [\d.]+% 估算）$/,'');
   if(!units.has(unit))units.set(unit,[]);
   units.get(unit).push(briefSite(group));
  }
  return Array.from(units,([unit,sites])=>'<table class="brief-rates" aria-label="'+esc(row.id)+' 每'+esc(unit)+'">'+
   '<thead><tr><th scope="col"><span>站点</span><small>每'+esc(unit)+'</small></th><th scope="col">计费</th>'+
   '<th scope="col">输入</th><th scope="col">输出</th></tr></thead>'+
   briefOfficial(row,unit)+sites.join('')+'</table>').join('');
 }
 function drawComparison(params,back){
  const id=params.get('model'),vendor=params.get('maker'),media=params.get('media');
  const head='<div class="compare-tools"><a href="'+esc(back)+'">← 返回 '+esc(scopeName(view))+'</a>';
  const list=quotes.get(key({id,vendor,media,origin:view==='models'?params.get('origin'):view}));
  if(!['text','image'].includes(media)||!list||(view!=='models'&&!list.some(r=>r.origin===view))){
   comparison.innerHTML=head+'</div><p class="empty">当前快照没有这条精确报价，请返回分站重新选择模型。</p>';
   return;
  }
  const sites=new Set(list.map(r=>r.origin));
  document.title=id+' · 跨站对照 · Model Plaza';
  const jump=sites.size>1?'<select id="jump-station" aria-label="跳到站点">'+opts([...sites],k=>sources[k].name,'跳到站点')+'</select>':'';
  comparison.innerHTML=head+jump+'<button type="button" class="pill" id="copy-comparison" aria-live="polite">复制对照链接</button></div>'+
   '<input hidden readonly aria-label="手动复制对照链接" id="manual-link">'+
   '<h2 tabindex="-1">'+esc(id)+'</h2><p class="compare-meta">'+esc(vendor)+' · '+(media==='image'?'生图':'文本')+
   '　'+sites.size+' 站 · '+list.length+' 条分组报价</p>'+
   (vendor==='未标注'?'<p>厂商未标注，仅展示本站报价。</p>':sites.size===1?'<p>仅此站有精确报价，其他站暂无匹配。</p>':'')+
   '<p class="compare-note">仅对照同厂商、同 ID、同类型的报价。币种不换算，站内额度不等于实付，— 表示未披露。</p>'+
   officialQuote(list[0])+priceBlocks(list);
  comparison.querySelector('.compare-tools a').dataset.key=list[0].key;
  const button=$('copy-comparison'),manual=$('manual-link');
  $('jump-station')?.addEventListener('change',e=>{
   const target=comparison.querySelector('[data-origin="'+e.target.value+'"]');
   if(!target)return;
   target.scrollIntoView();
   target.querySelector('a').focus({preventScroll:true});
   e.target.value='';
  });
  button.onclick=async()=>{
   const url=location.href;
   try{
    await navigator.clipboard.writeText(url);
    button.textContent='已复制链接';
    setTimeout(()=>button.textContent='复制对照链接',2000);
   }catch{
    button.textContent='请手动复制';
    manual.value=url;manual.hidden=false;manual.select();
   }
  };
 }
 function updateEdge(strip){
  strip.classList.toggle('more-right',strip.scrollLeft+strip.clientWidth<strip.scrollWidth-1);
 }
 function keepVisible(strip){
  updateEdge(strip);
  const active=strip.querySelector('[aria-current=true],[aria-pressed=true]');
  if(!active||strip.scrollWidth<=strip.clientWidth)return;
  const box=strip.getBoundingClientRect(),item=active.getBoundingClientRect();
  if(item.left<box.left||item.right>box.right)strip.scrollLeft+=item.left-box.left-6;
 }
 function rememberList(){
  if(view!=='models'||$('mp-qian').hidden)return;
  const opened=Array.from($('results').querySelectorAll('.dash-model[open] .compare-link'),a=>a.dataset.key);
  const expandedRates=Array.from($('results').querySelectorAll('.rate-toggle[aria-expanded=true]'),b=>b.dataset.rateKey);
  history.replaceState({limit,opened,expandedRates},'');
 }
 function set(){
  const params=new URL(location.href).searchParams;
  state=readState(params);
  const overview=view==='overview',comparing=!overview&&params.has('model');
  document.title=(overview?'站点总览':scopeName(view)+' · 模型报价')+' · Model Plaza';
  comparison.hidden=!comparing;
  $('mp-qian').hidden=overview||comparing;
  $('mp-other').hidden=!overview;
  document.querySelectorAll('.mp-nav a').forEach(a=>a.dataset.view===(overview?'overview':'models')?
   a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
  $('mp-datasources').open=false;
  $('terms').open=false;
  comparison.replaceChildren();
  $('results').replaceChildren();
  if(overview){home();return;}
  if(comparing){drawComparison(params,quoteURL(view));return;}
  $('q').value=state.query;
  limit=history.state?.limit||12;
  draw();
  keepVisible($('station-sites'));
  keepVisible($('vendor'));
 }
 $('q').addEventListener('input',()=>{state.query=$('q').value;change();});
 $('latest').addEventListener('change',()=>{state.latest=$('latest').checked;change(true);});
 $('multi').addEventListener('change',()=>{state.multi=$('multi').checked;change(true);});
 $('vendor').addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  const v=b.dataset.value;
  if(!v)state.vendors.clear();
  else if(state.vendors.has(v))state.vendors.delete(v);
  else state.vendors.add(v);
  change();
 });
 $('kind').addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  state.type=state.type===b.dataset.value?'':b.dataset.value;
  change();
 });
 function showSeries(open){
  $('series-list').hidden=!open;
  $('choose-series').setAttribute('aria-expanded',String(open));
 }
 $('choose-series').addEventListener('click',()=>showSeries($('series-list').hidden));
 $('mp-qian').addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b||b.disabled)return;
  if(b.classList.contains('rate-toggle')){
   const open=b.getAttribute('aria-expanded')!=='true';
   b.setAttribute('aria-expanded',String(open));
   for(const line of b.closest('tbody').querySelectorAll('tr+tr'))line.hidden=!open;
   return;
  }
  if(b.dataset.batch)selectSeries(groups[b.dataset.batch]);
  if(b.dataset.series)selectSeries([b.dataset.series]);
  if(b.classList.contains('expand')){
   const on=b.getAttribute('aria-expanded')!=='true';
   const strip=$(b.getAttribute('aria-controls'));
   strip.classList.toggle('wrap',on);
   b.setAttribute('aria-expanded',String(on));
   b.setAttribute('aria-label',(on?'收起':'展开')+(strip.id==='vendor'?'厂商':'站点'));
   if(!on)keepVisible(strip);
  }
  if(b.id==='include-older'){state.latest=false;change(true);}
  if(b.id==='clear-empty'||b.id==='reset'){
   showSeries(false);
   history.pushState(null,'','?view='+view);set();$('q').focus({preventScroll:true});
  }
 });
 $('mp-more').addEventListener('click',()=>{limit+=12;rememberList();draw();});
 document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&$('mp-datasources').open){
   $('mp-datasources').open=false;$('mp-datasources').querySelector('summary').focus();
  }
 });
 document.addEventListener('click',e=>{
  if(!e.target.closest('#mp-datasources'))$('mp-datasources').open=false;
  const a=e.target.closest('a[href^="?view="]');
  if(!a||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||e.button!==0)return;
  e.preventDefault();
  if(a.dataset.station===view)return;
  const returnFrom=comparison.contains(a);
  rememberList();
  if(a.dataset.view==='overview'||a.classList.contains('brand'))showSeries(false);
  history.pushState(returnFrom?{target:a.dataset.key}:null,'',a.href);set();
  if(a.dataset.station){
   $('station-sites').querySelector('[aria-current=true]').focus({preventScroll:true});
  }else if(returnFrom){
   const link=Array.from($('results').querySelectorAll('.compare-link')).find(el=>el.dataset.key===a.dataset.key);
   (link||$('q')).scrollIntoView({block:'center'});
   link?.focus({preventScroll:true});
  }else if(!comparison.hidden){
   comparison.querySelector('h2')?.focus({preventScroll:true});
   comparison.scrollIntoView();
  }else window.scrollTo({top:0,behavior:'instant'});
 });
 window.addEventListener('popstate',set);
 controls();
 for(const strip of [$('station-sites'),$('vendor')]){
  strip.addEventListener('scroll',()=>updateEdge(strip),{passive:true});
  window.addEventListener('resize',()=>keepVisible(strip));
 }
 $('mp-source-list').innerHTML='<li>厂商官方价 · '+esc(stationUI.officialAsOf)+' · 各型号附核价来源</li>'+
  order.map(k=>{const s=sources[k];return '<li>'+sourceLink(s.source,esc(s.name))+' · '+esc(s.asOf)+'</li>'}).join('')+'<li>'+sourceLink('https://api.muteki.site/model-plaza','Muteki')+' · 待核，未列报价</li>';
 set();
})();
