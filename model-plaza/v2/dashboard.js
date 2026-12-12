(() => {
 'use strict';
 const $=id=>document.getElementById(id), parse=id=>JSON.parse($(id).textContent);
 const qdata=parse('data'), qp=parse('group-price-data'), or=parse('mp-catalog'), extra=parse('mp-extra');
 const sources={
  qianqianye:{name:'千千叶',asOf:qdata.asOf,source:qdata.source,models:qdata.models.length,note:'已审核分组人民币报价，保留长上下文及峰谷条件。'},
  ...extra.sources, openrouter:{name:'OpenRouter',asOf:or.asOf,source:'https://openrouter.ai/models',models:or.models.length+new Set(extra.rows.filter(r=>r.origin==='openrouter').map(r=>r.modelId)).size,note:'公开文本基础价，以及专用端点可核实的图像 Token 费率。'}
 };
 const order=Object.keys(sources);
 const parents=['claude','gpt','gemini'], domestic=['deepseek','glm','kimi','minimax','step','qwen'];
 const names={claude:'Claude 5.x',gpt:'GPT 6.x',gemini:'Gemini 4.x',deepseek:'DeepSeek',glm:'GLM',kimi:'Kimi',minimax:'MiniMax',step:'Step',qwen:'Qwen'};
 const pageTitle={overview:'首页总览',compare:'文本对比',domestic:'国模精选',image:'生图', ...Object.fromEntries(order.map(x=>[x,sources[x].name]))};
 const esc=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
 const num=new Intl.NumberFormat('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:12});
 const sym=c=>c==='CNY'?'¥':c==='USD'?'US$':'';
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
 function family(r){
  if(r.media==='image')return '';
  const n=r.id.toLowerCase(),v=(r.vendor||'').toLowerCase();
  if(/^claude-(fable|opus|sonnet|haiku)-5(?:[.:-]|$)/.test(n)&&/anthropic/.test(v))return 'claude';
  if(/^gpt-6(?:[.:-]|$)/.test(n)&&/openai/.test(v))return 'gpt';
  if(/^gemini-4(?:[.:-]|$)/.test(n)&&/google/.test(v))return 'gemini';
  for(const k of domestic){
   if(new RegExp('^'+k+'(?:[.:-]|\\d|$)','i').test(n))return k;
  }
  return '';
 }
 // For domestic models, limit the overview to selected release lines, not everything matching a brand.
 function pick(r){
  const n=r.id.toLowerCase();
  return /^(deepseek-(?:v4(?:\.\d+)?|r1)|glm-5(?:[.:-]|$)|kimi-k[23](?:[.:-]|$)|minimax-m[34](?:[.:-]|$)|step[-.]?(?:3|4)(?:[.:-]|$)|qwen(?:3\.\d+-max|4)(?:[.:-]|$))/.test(n);
 }
 rows.forEach(x=>{x.vendor=canon(x.vendor);x.family=family(x);});
 // Use the collector's exact ID. modelId is the station's displayed route.
 function key(r){
  return JSON.stringify([r.vendor,r.id,r.media||'text',r.vendor==='未标注'?r.origin:'']);
 }
 const quotes=new Map();
 for(const row of rows){
  const k=key(row);
  if(!quotes.has(k))quotes.set(k,[]);
  quotes.get(k).push(row);
 }
 function getCount(f,isDom=false){return new Set(rows.filter(r=>r.kind==='token'&&r.family===f&&(!isDom||pick(r))).map(key)).size;}
 const sourceLink=(href,label)=>'<a href="'+esc(href)+'" target="_blank" rel="noopener noreferrer">'+label+'</a>';
 const viewURL=(v,f)=>'?view='+encodeURIComponent(v)+(f?'&family='+encodeURIComponent(f):'');
 let view, activeFamily='', activeSite='', limit=12;
 const q=$('mp-query'), filter=$('mp-filter'), mode=$('mp-family');
 const opts=(vals,labels,heading)=>'<option value="">'+heading+'</option>'+vals.map(x=>'<option value="'+esc(x)+'">'+esc(labels(x))+'</option>').join('');
 const focusBlurb={
  overview:'先看三条重点模型线，再按站核对币种、计费条件和数据时点。',
  compare:'仅重点三系列。相同厂商与精确模型 ID 可以并排查看；不同币种、额度口径和渠道不作最低价排名。',
  domestic:'只看各家的代表性较新版本，保留峰谷、缓存及账号分组提示。价格口径不同，不给「国模最低价」总排名。',
  image:'仅列可核实的图像 Token 费率。图片输入与输出分开，未披露费用不按零计。',
  aisz:'公开分组的站内美元额度报价。未验证购买实付或专属渠道；长上下文档按完整输入计。',
  relaxy:'公开文本报价，保留缓存读写、上下文阶梯及分时倍率。站内 USD 报价不等于套餐实付。',
  packy:'当前没有可核实的精确 Token 实价。保留源站入口，不展示折扣推算价。',
  openrouter:'公开文本基础价和专用生图端点报价；缺失费项显示「—」。'
 };
 const countBlock=(id,note)=>'<a class="dash-lane" href="'+viewURL(domestic.includes(id)?'domestic':'compare',id)+'"><span>'+esc(names[id])+'</span><strong>'+getCount(id,domestic.includes(id))+' <small>个精确模型</small></strong><small>'+esc(note)+'</small></a>';
 function home(){
  $('mp-out').innerHTML='<div class="dash-feature">'+parents.map((p,i)=>countBlock(p,['Fable · Opus · Sonnet · Haiku','Astra · Sol · Terra · Luna','Carbon · Argon · Neon · Hydrogen'][i])).join('')+'</div>'+
   '<h3>覆盖中转站</h3><div class="dash-sources">'+order.map(k=>{const s=sources[k];return '<a class="dash-source-card" href="'+viewURL(k)+'"><strong>'+esc(s.name)+'</strong><small>'+s.models+' 个公开模型'+(s.apiOnly?' · '+s.apiOnly+' 个仅接口列名':'')+'</small><span>'+esc(s.note)+'</span></a>'}).join('')+'</div>'+
   '<div class="dash-secondary"><section><h3>国模精选</h3><p>看各家代表型号，不混排不透明渠道。</p><div class="dash-family-links">'+domestic.map(k=>'<a href="'+viewURL('domestic',k)+'">'+esc(names[k])+'</a>').join('')+'</div></section>'+
   '<section><h3>生图</h3><p>单独对照图像输入与输出 Token；不混入按张计费。</p><div class="dash-family-links"><a href="'+viewURL('image')+'">查看生图报价</a></div></section></div>';
 }
 function price(row){
   if(row.ref)return '<strong>官方基准 '+esc(row.ref)+'</strong> <span class="dash-basis">'+esc(row.basis)+'</span><div class="dash-basis">相对官方：'+esc(row.detail)+'；非实付报价</div>';
   if(row.tiers.length)return '<span class="dash-basis">'+esc(row.basis)+'</span>'+row.tiers.map(t=>'<div class="dash-price-tier">'+(t.label?'<small>'+esc(t.label)+'</small>':'')+'<div>'+token(t.p,row.currency,t.extra,row.media)+'</div></div>').join('');
   if(Array.isArray(row.range)&&row.range[0]!=null){const [a,b]=row.range;return '<strong>'+money(a,row.currency)+(b!=null&&b!==a?'–'+money(b,row.currency):'')+'</strong> / '+esc(row.basis);}
   return '<span class="dash-basis">未核实，不填估价</span>';
 }
 function groupRows(list,grouped){
   if(!grouped)return list.map(r=>({id:r.modelId||r.id,items:[r]}));
   const groups=new Map();
   for(const row of list){const k=key(row);if(!groups.has(k))groups.set(k,{id:row.id,items:[]});groups.get(k).items.push(row);}
   const xs=[...groups.values()];
   function rank(id){
    const s=id.toLowerCase();
    for(const [levels,exp] of [
     [['fable','opus','sonnet','haiku'],/^claude-(fable|opus|sonnet|haiku)-/],
     [['astra','sol','terra','luna'],/^gpt-6(?:[.-]\d+)*-(astra|sol|terra|luna)(?:[-:.]|$)/],
     [['carbon','argon','neon','hydrogen','flash-lite','flash'],/^gemini-4(?:[.-]\d+)*-(carbon|argon|neon|hydrogen|flash-lite|flash)(?:[-:.]|$)/],
    ]){const m=exp.exec(s);if(m)return levels.length-levels.indexOf(m[1]);}
    return 0;
   }
   return xs.sort((a,b)=>a.items[0].family.localeCompare(b.items[0].family)||rank(b.id)-rank(a.id)||b.id.localeCompare(a.id,undefined,{numeric:true}));
 }
 const knownVendors=new Set(window.modelPlazaStation.primaryVendors);
 const vendorsFrom=url=>[...new Set(url.searchParams.getAll('vendor').map(v=>v.trim()).filter(Boolean).map(canon).filter(v=>knownVendors.has(v)))];
 function stationURL(k,vendors,type='',query=''){
  const p=new URLSearchParams({view:k});
  for(const vendor of vendors)p.append('vendor',vendor);
  if(type)p.set('type',type);
  if(query)p.set('q',query);
  return '?'+p;
 }
 function drawStationPicker(vendors,type,query){
  $('station-sites').innerHTML=order.map(k=>'<a class="pill station-pill" href="'+esc(stationURL(k,vendors,type,query))+'"'+(k===view?' aria-current="true"':'')+' data-station="'+esc(k)+'">'+esc(sources[k].name)+'</a>').join('');
 }
 function drawCrossSite(valid){
  const el=$('mp-filter');
  if(!el.childElementCount){
   el.innerHTML=['',...order].map(k=>'<button type="button" class="pill station-pill" data-site="'+esc(k)+'">'+(k?esc(sources[k].name):'全部')+'</button>').join('');
  }
  for(const b of el.children){
   const k=b.dataset.site;
   b.disabled=Boolean(k)&&k!==activeSite&&!valid.has(k);
   b.title=b.disabled?'当前条件下该站没有匹配报价':'';
   b.setAttribute('aria-pressed',String(k===activeSite));
  }
 }
 function draw(){
  $('mp-caption').textContent=focusBlurb[view]||sources[view]?.note||'';
  const simple=view==='overview';
  $('mp-cross-site').hidden=simple;$('mp-controls').hidden=simple;$('mp-count').hidden=simple;$('mp-more').hidden=true;
  if(view==='overview'){home();return;}
  const term=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  let ts=rows.filter(r=>term.every(w=>[r.id,r.modelId,r.vendor,r.group,sources[r.origin].name].join(' ').toLowerCase().includes(w)));
  if(view==='compare')ts=ts.filter(r=>parents.includes(r.family)&&(!activeFamily||r.family===activeFamily));
  else if(view==='domestic')ts=ts.filter(r=>domestic.includes(r.family)&&pick(r)&&(!activeFamily||r.family===activeFamily));
  else if(view==='image')ts=ts.filter(r=>r.media==='image');
  drawCrossSite(new Set(ts.map(r=>r.origin)));
  if(activeSite)ts=ts.filter(r=>r.origin===activeSite);
  const groups=groupRows(ts,true);
  $('mp-count').textContent=groups.length+' 个模型 · '+ts.length+' 条来源／分组记录';
  const html=groups.slice(0,limit).map(({id,items},idx)=>{
    const seen=order.filter(k=>items.some(r=>r.origin===k));
    const sorted=items.slice().sort((a,b)=>order.indexOf(a.origin)-order.indexOf(b.origin)||a.group.localeCompare(b.group,'zh-CN',{numeric:true}));
    return '<details class="dash-model"'+(idx===0||term.length&&idx<6?' open':'')+'><summary><strong>'+esc(id)+'</strong><small>'+seen.map(k=>esc(sources[k].name)).join(' · ')+'<span> · '+items.length+' 条</span></small></summary><div class="dash-records">'+
     sorted.map(r=>'<div class="dash-record"><div>'+sourceLink(r.link||sources[r.origin].source,esc(sources[r.origin].name)+' ↗')+'<div class="dash-basis">'+esc(r.group||r.vendor||'公开目录')+'</div></div><div>'+price(r)+(r.notes?.length?'<div class="dash-notes">'+r.notes.map(esc).join('；')+'</div>':'')+'</div></div>').join('')+'</div></details>';
  }).join('');
  $('mp-out').innerHTML=html||'<p class="empty">没有匹配记录。换个筛选，或查看源站。</p>';
  $('mp-more').hidden=groups.length<=limit;
 }
 // Keep credits and estimates separate even when the displayed symbol is USD.
 const qianTerms=$('station-notice').textContent;
 const creditSites=new Set(['aisz','flyrouter','relaxy','cloudflare']);
 function billing(r){
  if(creditSites.has(r.origin))return '站内额度 · '+r.currency+' / '+r.basis.replace(/^站内额度 \/ /,'');
  return (r.markupPct?'':'公开报价 · ')+r.currency+' / '+r.basis;
 }
 function officialQuote(row){
  const {officialEntry,officialSources}=window.modelPlazaStation;
  const p=officialEntry({name:row.id,vendor:row.vendor,media:row.media||'text'});
  if(!p?.lines?.length)return '<div class="compare-official">官方价格　—　'+esc(p?.note||'未核实同款官方价')+'</div>';
  const amounts=p.lines.map(([k,v])=>'<span>'+esc(k)+' <b>'+esc(v)+'</b></span>').join('');
  return '<div class="compare-official"><strong>官方价格</strong> '+esc(p.unit)+amounts+
   '<small>'+[esc(p.note),esc(p.checkedOn),sourceLink(p.url||officialSources[p.source],'官方来源 ↗')].filter(Boolean).join(' · ')+'</small></div>';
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
 function drawComparison(params,back){
  const id=params.get('model'),vendor=params.get('maker'),media=params.get('media');
  const head='<div class="compare-tools"><a href="'+esc(back)+'">← 返回 '+esc(sources[view].name)+'</a>';
  const list=quotes.get(key({id,vendor,media,origin:view}));
  if(!['text','image'].includes(media)||!list?.some(r=>r.origin===view)){
   comparison.innerHTML=head+'</div><p class="empty">当前快照没有这条精确报价，请返回分站重新选择模型。</p>';
   return;
  }
  const sections=new Map();
  // Keep the originating station first, then other public rates, estimates and credits.
  const priority=r=>r.origin===view?0:creditSites.has(r.origin)?3:r.markupPct?2:1;
  for(const r of [...list].sort((a,b)=>priority(a)-priority(b))){
   const k=billing(r);
   if(!sections.has(k))sections.set(k,[]);
   sections.get(k).push(r);
  }
  const blocks=Array.from(sections,([label,items])=>'<section class="compare-block"><h3>'+esc(label)+'</h3>'+
   items.map(compareRecord).join('')+'</section>');
  const sites=new Set([...sections.values()].flat().map(r=>r.origin));
  const jump=sites.size>1?'<select id="jump-station" aria-label="跳到站点">'+opts([...sites],k=>sources[k].name,'跳到站点')+'</select>':'';
  comparison.innerHTML=head+jump+'<button type="button" class="pill" id="copy-comparison" aria-live="polite">复制对照链接</button></div>'+
   '<input hidden readonly aria-label="手动复制对照链接" id="manual-link">'+
   '<h2 tabindex="-1">'+esc(id)+'</h2><p class="compare-meta">'+esc(vendor)+' · '+(media==='image'?'生图':'文本')+
   '　'+sites.size+' 站 · '+list.length+' 条分组报价</p>'+
   (vendor==='未标注'?'<p>厂商未标注，仅展示本站报价。</p>':sites.size===1?'<p>仅此站有精确报价，其他站暂无匹配。</p>':'')+
   '<p class="compare-note">仅对照同厂商、同 ID、同类型的报价。币种不换算，站内额度不等于实付，— 表示未披露。</p>'+
   officialQuote(list[0])+blocks.join('');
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
 const comparison=document.createElement('section');
 comparison.id='comparison';
 $('mp-qian').before(comparison);
 let syncSearch;
 $('q').addEventListener('input',()=>syncSearch?.());
 function set(){
  const u=new URL(location.href); view=u.searchParams.get('view')||'overview';
  if(!Object.hasOwn(pageTitle,view))view='overview';
  activeFamily=u.searchParams.get('family')||'';
  const types=view==='compare'?parents:view==='domestic'?domestic:[];
  if(!types.includes(activeFamily))activeFamily='';
  const stationView=Object.hasOwn(sources,view);
  const comparing=stationView&&u.searchParams.has('model');
  comparison.hidden=!comparing;
  $('mp-qian').hidden=!stationView||comparing;$('mp-other').hidden=stationView;
  syncSearch=null;
  document.querySelectorAll('.mp-nav a').forEach(a=>a.dataset.view===view?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
  if(stationView){
   const vendors=vendorsFrom(u), rawType=u.searchParams.get('type');
   let picked=vendors,type=['text','image'].includes(rawType)?rawType:'';
   const query=u.searchParams.get('q')||'';
   if(comparing){
    drawComparison(u.searchParams,stationURL(view,picked,type,query));
    return;
   }
   drawStationPicker(picked,type,query);
   function syncStationURL(){
    const text=$('q').value;
    history.replaceState(null,'',stationURL(view,picked,type,text));
    for(const a of $('station-sites').children)a.href=stationURL(a.dataset.station,picked,type,text);
   }
   syncSearch=syncStationURL;
   function compareLink(m){
    const row=m.quote||{id:m.name,vendor:m.vendor,origin:view,media:m.media};
    const sites=new Set(quotes.get(key(row)).map(r=>r.origin));
    const params=new URLSearchParams({model:row.id,maker:row.vendor,media:m.media});
    const href=stationURL(view,picked,type,$('q').value)+'&'+params;
    return '<a class="compare-link" href="'+esc(href)+'" aria-label="'+esc(row.id)+' 跨站对照，'+sites.size+' 站">跨站对照 · '+sites.size+' 站</a>';
   }
   window.modelPlazaStation.show(view==='qianqianye'?null:sources[view],rows.filter(r=>r.origin===view),{query,vendors,type,compareLink,onVendors:list=>{picked=list;syncStationURL()},onType:value=>{type=value;syncStationURL()}});
   return;
  }
  $('mp-heading').textContent=pageTitle[view];
  $('mp-family-wrap').hidden=!types.length;
  mode.innerHTML=opts(types,x=>names[x],'全部系列');mode.value=activeFamily;
  activeSite=u.searchParams.get('site')||'';
  if(!Object.hasOwn(sources,activeSite))activeSite='';
  q.value='';limit=12;
  draw();
 }
 mode.addEventListener('change',()=>{const u=new URL(location.href);if(mode.value)u.searchParams.set('family',mode.value);else u.searchParams.delete('family');history.replaceState(null,'',u);activeFamily=mode.value;limit=12;draw();});
 q.addEventListener('input',()=>{limit=12;draw();});
 filter.addEventListener('click',e=>{
  const b=e.target.closest('button[data-site]');
  if(!b||b.disabled)return;
  activeSite=b.dataset.site===activeSite?'':b.dataset.site;
  const u=new URL(location.href);
  if(activeSite)u.searchParams.set('site',activeSite);else u.searchParams.delete('site');
  history.replaceState(null,'',u);limit=12;draw();
 });
 $('mp-more').addEventListener('click',()=>{limit+=12;draw();});
 document.addEventListener('click',e=>{
  const a=e.target.closest('a[href^="?view="]');
  if(!a||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||e.button!==0)return;
  e.preventDefault();
  if(a.dataset.station){
   if(a.dataset.station===view)return;
   history.pushState(null,'',a.href);set();
   $('station-sites').querySelector('[aria-current="true"]')?.focus({preventScroll:true});
   return;
  }
  const returnFrom=comparison.contains(a)?location.href:null;
  history.pushState(null,'',a.href);set();
  if(returnFrom){
   const link=Array.from($('results').querySelectorAll('.compare-link')).find(el=>el.href===returnFrom&&el.getClientRects().length);
   (link||$('q')).scrollIntoView({block:'center'});
   link?.focus({preventScroll:true});
  }else if(!comparison.hidden){
   comparison.querySelector('h2')?.focus({preventScroll:true});
   comparison.scrollIntoView();
  }else window.scrollTo({top:0,behavior:'instant'});
 });
 window.addEventListener('popstate',()=>set());
 $('mp-source-list').innerHTML=order.map(k=>{const s=sources[k];return '<li>'+sourceLink(s.source,esc(s.name))+' · '+esc(s.asOf)+'</li>'}).join('')+'<li>'+sourceLink('https://api.muteki.site/model-plaza','Muteki')+' · 待核，未列报价</li>';
 set();
})();
