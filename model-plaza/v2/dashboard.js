(() => {
 'use strict';
 const $=id=>document.getElementById(id), parse=id=>JSON.parse($(id).textContent);
 const qdata=parse('data'), qp=parse('group-price-data'), or=parse('mp-catalog'), extra=parse('mp-extra');
 const sources={
  qianqianye:{name:'千千叶',asOf:qdata.asOf,source:qdata.source,models:qdata.models.length,note:'已审核分组人民币报价，保留长上下文、峰谷与按次条件。'},
  ...extra.sources, openrouter:{name:'OpenRouter',asOf:or.asOf,source:'https://openrouter.ai/models',models:or.models.length,note:'公开文本目录基础美元报价；不含工具、缓存写入及媒体报价。'}
 };
 const order=Object.keys(sources);
 const parents=['claude','gpt','gemini'], domestic=['deepseek','glm','kimi','minimax','step','qwen'];
 const names={claude:'Claude 5.x',gpt:'GPT 6.x',gemini:'Gemini 4.x',deepseek:'DeepSeek',glm:'GLM',kimi:'Kimi',minimax:'MiniMax',step:'Step',qwen:'Qwen'};
 const pageTitle={overview:'首页总览',compare:'重点文本',domestic:'国模精选',image:'生图',video:'视频',packages:'套餐', ...Object.fromEntries(order.map(x=>[x,sources[x].name]))};
 const esc=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
 const num=new Intl.NumberFormat('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:12});
 const sym=c=>c==='CNY'?'¥':c==='USD'?'US$':'';
 const money=(p,c)=>p!=null && p!=='' && Number.isFinite(Number(p)) && Number(p)>=0?sym(c)+num.format(p):'—';
 const token=(v,c,extra)=>[...['输入','输出','缓存读','缓存写'].map((k,i)=>[k,v[i]]),...Object.entries(extra||{})].map(([k,n])=>'<span>'+esc(k)+' <b>'+money(n,c)+'</b></span>').join('');
 const qRows=qdata.models.flatMap(m=>m.groups.map(group=>{
   const p=qp.groups[group]?.[m.name];const kind=m.kind==='task'?'video':m.kind==='request'&&(/image-generation/.test(m.endpoint.join(' '))||/image|niji|nai-diffusion|grok-imagine|pro-image|banana/i.test(m.name))?'image':m.kind;
   return {origin:'qianqianye',id:m.name,vendor:m.vendor,group,kind,currency:'CNY',basis:kind==='token'?'百万 Token':kind==='video'?'条视频':'次',
   tiers:kind==='token'?(p?.tiers?.map(([label,p])=>({label,p}))||(Array.isArray(p)?[{label:'',p}]:[])):[],
   range:kind==='token'?null:p,notes:p?.rule?[p.rule]:[]};
 }));
 const canon=window.modelPlazaStation.canonicalVendor;
 const orRows=or.models.map(a=>{const [provider,id]=a[0].split('/');return{origin:'openrouter',id,modelId:a[0],vendor:provider,kind:'token',currency:'USD',basis:'百万 Token',group:'公开目录',
 tiers:[{label:'',p:a.slice(1,4)}],notes:a[4]?['目录基础价，另有计价条件']:[],link:'https://openrouter.ai/'+a[0].split('/').map(encodeURIComponent).join('/')};});
 const rows=[...qRows,...extra.rows,...orRows];
 const mediaKinds=new Set(['image','video','request','task']);
 function family(r){
  if(mediaKinds.has(r.kind))return '';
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
 function key(r){return [r.family||r.vendor,r.id].join('|');}
 function getCount(f,isDom=false){return new Set(rows.filter(r=>r.kind==='token'&&r.family===f&&(!isDom||pick(r))).map(key)).size;}
 const sourceLink=(href,label)=>'<a href="'+esc(href)+'" target="_blank" rel="noopener noreferrer">'+label+'</a>';
 const viewURL=(v,f)=>'?view='+encodeURIComponent(v)+(f?'&family='+encodeURIComponent(f):'');
 let view, activeFamily='', activeSite='', limit=12;
 let copy;
 const q=$('mp-query'), filter=$('mp-filter'), mode=$('mp-family');
 const opts=(vals,labels,heading)=>'<option value="">'+heading+'</option>'+vals.map(x=>'<option value="'+esc(x)+'">'+esc(labels(x))+'</option>').join('');
 const focusBlurb={
  overview:'先看三条重点模型线，再按站核对币种、计费条件和数据时点。',
  compare:'仅重点三系列。相同厂商与精确模型 ID 可以并排查看；不同币种、额度口径和渠道不作最低价排名。',
  domestic:'只看各家的代表性较新版本，保留峰谷、缓存及账号分组提示。价格口径不同，不给「国模最低价」总排名。',
  image:'只列可识别的生图条目，不把图片 Token、按次报价、尺寸和质量范围混成同一种单价。',
  video:'视频独立看每条、按次参考范围和规格条件。分辨率、时长或扣费口径没核准的，不折算成单秒价。',
  packages:'套餐实付人民币和站内额度分开。日额度、周额度是同时存在的上限，不能相加或当作美元现金。',
  aisz:'公开分组的站内美元额度报价。未验证购买实付或专属渠道；长上下文档按完整输入计。',
  relaxy:'公开文本报价，保留缓存读写、上下文阶梯及分时倍率。站内 USD 报价不等于套餐实付。',
  packy:'公开页面展示官方基准与相对折扣；账号实际分组、扣费、显示舍入均不能由区间直接反推。',
  openrouter:'公开目录的美元基础文本报价。缓存读取未公布时是「—」，未包含缓存写入、工具或媒体费用。'
 };
 const countBlock=(id,note)=>'<a class="dash-lane" href="'+viewURL(domestic.includes(id)?'domestic':'compare',id)+'"><span>'+esc(names[id])+'</span><strong>'+getCount(id,domestic.includes(id))+' <small>个精确模型</small></strong><small>'+esc(note)+'</small></a>';
 function home(){
  const caps=extra.packages.map(p=>'<span class="dash-inline-cap">'+esc(p.name)+' '+money(p.price,'CNY')+' / '+p.period+' 天</span>').join('');
  $('mp-out').innerHTML='<div class="dash-feature">'+parents.map((p,i)=>countBlock(p,['Fable · Opus · Sonnet · Haiku','Astra · Sol · Terra · Luna','Carbon · Argon · Neon · Hydrogen'][i])).join('')+'</div>'+
   '<h3>覆盖中转站</h3><div class="dash-sources">'+order.map(k=>{const s=sources[k];return '<a class="dash-source-card" href="'+viewURL(k)+'"><strong>'+esc(s.name)+'</strong><small>'+s.models+' 个公开模型'+(s.apiOnly?' · '+s.apiOnly+' 个仅接口列名':'')+'</small><span>'+esc(s.note)+'</span></a>'}).join('')+'</div>'+
   '<div class="dash-secondary"><section><h3>国模精选</h3><p>看各家代表型号，不混排不透明渠道。</p><div class="dash-family-links">'+domestic.map(k=>'<a href="'+viewURL('domestic',k)+'">'+esc(names[k])+'</a>').join('')+'</div></section>'+
   '<section><h3>生图、视频与套餐</h3><p>计费口径不同，放在各自视图比较。</p><div class="dash-family-links"><a href="'+viewURL('image')+'">生图</a><a href="'+viewURL('video')+'">视频</a><a href="'+viewURL('packages')+'">套餐</a></div>'+caps+'</section></div>';
 }
 function packages(){
  $('mp-out').innerHTML='<div class="dash-plan-grid">'+extra.packages.map(p=>'<article class="dash-plan"><h3>'+esc(p.name)+'</h3><p class="dash-plan-price">'+money(p.price,'CNY')+' <small>/ '+p.period+' 天实付标价</small></p><dl>'+
   (p.day?'<div><dt>日上限</dt><dd>US$'+p.day+' 站内额度</dd></div><div><dt>周上限</dt><dd>US$'+p.week+' 站内额度</dd></div>':'<div><dt>总额度</dt><dd>US$'+p.total+' 站内额度</dd></div>')+
   '<div><dt>明确支持</dt><dd>'+esc(p.model)+'</dd></div></dl><small>源页列 Plus / Pro 分组；叠加权益不延长原套餐。</small></article>').join('')+'</div><p class="mp-note">'+sourceLink(sources.relaxy.packages,'RelaxyCode 当期套餐页 ↗')+' · '+esc(sources.relaxy.packageAsOf)+'。旧索引曾出现 Claude PayGo，本次直读未列，不算在售。</p>';
 }
 function price(row){
   if(row.ref)return '<strong>官方基准 '+esc(row.ref)+'</strong> <span class="dash-basis">'+esc(row.basis)+'</span><div class="dash-basis">相对官方：'+esc(row.detail)+'；非实付报价</div>';
   if(row.tiers.length)return '<span class="dash-basis">'+esc(row.basis)+'</span>'+row.tiers.map(t=>'<div class="dash-price-tier">'+(t.label?'<small>'+esc(t.label)+'</small>':'')+'<div>'+token(t.p,row.currency,t.extra)+'</div></div>').join('');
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
 function stationURL(k,vendors){
  const p=new URLSearchParams({view:k});
  for(const vendor of vendors)p.append('vendor',vendor);
  return '?'+p;
 }
 function drawStationPicker(vendors){
  $('station-sites').innerHTML=order.map(k=>'<a class="pill station-pill" href="'+esc(stationURL(k,vendors))+'"'+(k===view?' aria-current="true"':'')+' data-station="'+esc(k)+'">'+esc(sources[k].name)+'</a>').join('');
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
  const simple=['overview','packages'].includes(view);
  $('mp-cross-site').hidden=simple;$('mp-controls').hidden=simple;$('mp-count').hidden=simple;$('mp-more').hidden=true;
  if(view==='overview'){home();return;}if(view==='packages'){packages();return;}
  const term=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  let ts=rows.filter(r=>term.every(w=>[r.id,r.modelId,r.vendor,r.group,sources[r.origin].name].join(' ').toLowerCase().includes(w)));
  if(view==='compare')ts=ts.filter(r=>parents.includes(r.family)&&(!activeFamily||r.family===activeFamily));
  else if(view==='domestic')ts=ts.filter(r=>domestic.includes(r.family)&&pick(r)&&(!activeFamily||r.family===activeFamily));
  else if(view==='image'||view==='video')ts=ts.filter(r=>r.kind===view);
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
 function set(reset=true,stationQuery=null){
  const u=new URL(location.href); view=u.searchParams.get('view')||'overview';
  if(!Object.hasOwn(pageTitle,view))view='overview';
  activeFamily=u.searchParams.get('family')||'';
  const types=view==='compare'?parents:view==='domestic'?domestic:[];
  if(!types.includes(activeFamily))activeFamily='';
  const stationView=Object.hasOwn(sources,view);
  $('mp-qian').hidden=!stationView;$('mp-other').hidden=stationView;
  document.querySelectorAll('.mp-nav a').forEach(a=>a.dataset.view===view?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
  if(stationView){
   const vendors=vendorsFrom(u);
   drawStationPicker(vendors);
   function onVendors(list){
    const next=new URL(location.href);
    next.searchParams.delete('vendor');
    for(const v of list)next.searchParams.append('vendor',v);
    history.replaceState(null,'',next);
    // Keep the controls mounted so a vendor click doesn't disturb navigation focus.
    for(const a of $('station-sites').children)a.href=stationURL(a.dataset.station,list);
   }
   window.modelPlazaStation.show(view==='qianqianye'?null:sources[view],rows.filter(r=>r.origin===view),{query:stationQuery||'',vendors,onVendors});
   return;
  }
  $('mp-heading').textContent=pageTitle[view];
  $('mp-family-wrap').hidden=!types.length;
  mode.innerHTML=opts(types,x=>names[x],'全部系列');mode.value=activeFamily;
  activeSite=u.searchParams.get('site')||'';
  if(!Object.hasOwn(sources,activeSite))activeSite='';
  if(reset){q.value='';limit=12;}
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
   const query=window.modelPlazaStation.query();
   history.pushState(null,'',a.href);set(true,query);
   $('station-sites').querySelector('[aria-current="true"]')?.focus({preventScroll:true});
   return;
  }
  history.pushState(null,'',a.href);set();window.scrollTo({top:0,behavior:'instant'});
 });
 window.addEventListener('popstate',()=>set());
 $('mp-source-list').innerHTML=order.map(k=>{const s=sources[k];return '<li>'+sourceLink(s.source,esc(s.name))+' · '+esc(s.asOf)+'</li>'}).join('')+'<li>'+sourceLink('https://api.muteki.site/model-plaza','Muteki')+' · 待核，未列报价</li>';
 set();
})();
