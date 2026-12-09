(() => {
 'use strict';
 const $ = id => document.getElementById(id);
 const catalog = JSON.parse($('mp-catalog').textContent);
 const qData = JSON.parse($('data').textContent);
 const qPrice = JSON.parse($('group-price-data').textContent);
 const providers = {Anthropic:'anthropic', Google:'google', OpenAI:'openai', DeepSeek:'deepseek', xAI:'x-ai',MiniMax:'minimax',Moonshot:'moonshotai','智谱':'z-ai'};
 const usd = new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',minimumFractionDigits:2,maximumFractionDigits:8});
 const cny = new Intl.NumberFormat('zh-CN',{style:'currency',currency:'CNY',minimumFractionDigits:2,maximumFractionDigits:8});
 const esc = x => String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const unit = (v,fmt) => typeof v === 'number' && Number.isFinite(v) && v >= 0 ? fmt.format(v) : '—';
 const orURL = id => 'https://openrouter.ai/' + id.split('/').map(encodeURIComponent).join('/');
 const orMap = new Map(catalog.models.map(m=>[m[0],m]));
 const matches = qData.models.flatMap(m=>{
   if(m.kind!=='token'||!Object.hasOwn(providers,m.vendor))return [];
   const or = orMap.get(providers[m.vendor]+'/'+m.name);if(!or)return [];
   return m.groups.flatMap(g=>Object.hasOwn(qPrice.groups,g)&&Object.hasOwn(qPrice.groups[g],m.name)?[{m,g,or,p:qPrice.groups[g][m.name]}]:[]);
 });
 const links=Array.from(document.querySelectorAll('.mp-nav a'));
 const views=['qianqianye','openrouter','compare'];
 let selected='qianqianye', limit=70;
 const moneyLine=(v,fmt)=>['输入','输出','缓存读取'].map((k,i)=>'<span>'+k+' '+unit(v[i],fmt)+'</span>').join(' · ');
 const qValue=p=>Array.isArray(p?.tiers)?p.tiers.map(([label, v])=>'<div>'+esc(label)+' · '+moneyLine(v,cny)+'</div>').join('')+'<div class="mp-coverage">'+esc(p.rule)+'</div>':moneyLine(p,cny);
 const orNote=m=>m[4]?'<div class="mp-coverage">另有计价条件</div>':'';
 const faq='<p class="mp-note">仅展示公开目录中的文本 Token 基础价，缓存读取未列时是「—」，不是免费；不包含缓存写入、工具、媒体费用或充值手续费。上下文、路由、用量与折扣以源站为准。</p>';
 const titleLink=m=>'<a href="'+orURL(m[0])+'" target="_blank" rel="noopener noreferrer">'+esc(m[0])+'</a>';
 const table=(head,body)=>'<div class="mp-table" role="region" tabindex="0" aria-label="'+(selected==='compare'?'跨站模型报价':'OpenRouter 模型报价')+'"><table class="'+(selected==='compare'?'mp-compare-table':'mp-or-table')+'"><thead><tr>'+head.map(v=>'<th scope="col">'+v+'</th>').join('')+'</tr></thead><tbody>'+body+'</tbody></table></div>';
 const input=$('mp-query'), sel=$('mp-filter');
 const options=items=>'<option value="">全部</option>'+items.map(i=>'<option value="'+esc(i)+'">'+esc(i)+'</option>').join('');
 function draw(){
  if(selected==='qianqianye')return;
  const terms=input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const contains=x=>terms.every(w=>x.toLowerCase().includes(w));
  const f=sel.value, isCompare=selected==='compare';
  const rows=isCompare?matches.filter(a=>(!f||f===a.m.vendor)&&contains(a.m.name+' '+a.m.vendor+' '+a.g+' '+a.or[0])):catalog.models.filter(a=>(!f||a[0].split('/')[0]===f)&&contains(a[0]+' '+a[5]));
  const head=isCompare?['模型','千千叶分组','千千叶 · ¥ / 百万 Token','OpenRouter · US$ / 百万 Token']:['模型','输入 · US$','输出 · US$','缓存读取 · US$','口径'];
  const body=rows.slice(0,limit).map(a=>isCompare?'<tr><td>'+titleLink(a.or)+'</td><td>'+esc(a.g)+'</td><td class="mp-tokens">'+qValue(a.p)+'</td><td class="mp-tokens">'+moneyLine(a.or.slice(1,4),usd)+orNote(a.or)+'</td></tr>':'<tr><td>'+titleLink(a)+'<div class="mp-coverage">'+esc(a[5])+'</div></td>'+a.slice(1,4).map(v=>'<td class="mp-tokens">'+unit(v,usd)+'</td>').join('')+'<td>'+(a[4]?'基础价，另有计价条件':'目录基础价')+'</td></tr>').join('');
  $('mp-out').innerHTML=rows.length?table(head,body):'<p class="empty">没有匹配的报价，请调整筛选。</p>';
  $('mp-count').textContent=(isCompare?'分组与模型组合':'模型')+'：'+Math.min(limit,rows.length)+' / '+rows.length;
  $('mp-more').hidden=rows.length<=limit;
 }
 function current(){const v=new URL(location.href).searchParams.get('view');return views.includes(v)?v:'qianqianye';}
 function choose(v){
  if(!views.includes(v))v='qianqianye';selected=v;
  const isQ=v==='qianqianye',isCompare=v==='compare';
  $('mp-qian').hidden=!isQ;$('mp-other').hidden=isQ;
  for(const a of links)a.dataset.view===v?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current');
  if(isQ)return;
  input.value='';limit=70;
  $('mp-filter-label').textContent=isCompare?'模型厂商':'模型发布方';
  sel.innerHTML=options([...new Set(isCompare?matches.map(x=>x.m.vendor):catalog.models.map(x=>x[0].split('/')[0]))].sort((a,b)=>a.localeCompare(b,'zh-CN')));
  $('mp-caption').innerHTML=isCompare?'<p class="mp-note">只对照厂商和模型 ID 都精确相符的 Token 报价；千千叶按分组保留全部价格档。币种和快照时点不同，不做汇率换算或最低价排名，路由与服务不一定等价。</p>': '<p class="mp-note">公开模型目录快照。金额以美元显示，输入、输出、缓存读取均按每百万 Token。</p>';
  $('mp-scope').innerHTML=faq;
  draw();
 }
 links.forEach(a=>a.addEventListener('click',e=>{
  if(e.metaKey||e.shiftKey||e.ctrlKey||e.altKey||e.button!==0)return;
  e.preventDefault();const u=new URL(location.href);u.searchParams.set('view',a.dataset.view);history.pushState(null,'',u);choose(a.dataset.view);
 }));
 input.addEventListener('input',()=>{limit=70;draw()});
 sel.addEventListener('change',()=>{limit=70;draw()});
 $('mp-more').addEventListener('click',()=>{limit+=70;draw()});
 window.addEventListener('popstate',()=>choose(current()));
 $('mp-or-date').textContent=catalog.asOf;
 choose(current());
})();
