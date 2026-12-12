// Display selections do not change the station ID, the quote key or the official price lookup.
const modelFilters=(()=>{
 const series={
  claude:{fable:'Fable',opus:'Opus',sonnet:'Sonnet',haiku:'Haiku'},
  gpt:{astra:'Astra',sol:'Sol',terra:'Terra',luna:'Luna'},
  gemini:{carbon:'Carbon',argon:'Argon',neon:'Neon',hydrogen:'Hydrogen'},
  domestic:{deepseek:'DeepSeek',glm:'GLM',kimi:'Kimi',minimax:'MiniMax',step:'Step',qwen:'Qwen'},
  image:{'gemini-image':'Gemini Image','gpt-image':'GPT Image'}
 };
 const groups=Object.fromEntries(Object.entries(series).map(([k,v])=>[k,Object.keys(v)]));
 groups.compare=[...groups.claude,...groups.gpt,...groups.gemini];
 const all=[...groups.compare,...groups.domestic,...groups.image];
 const labels=Object.assign({},...Object.values(series));
 const domestic={deepseek:'DeepSeek',glm:'智谱',kimi:'Moonshot',minimax:'MiniMax',step:'阶跃星辰',qwen:'阿里巴巴'};
 function seriesOf(r){
  if(r.media==='image')return r.vendor==='Google'?'gemini-image':r.vendor==='OpenAI'?'gpt-image':'';
  const id=r.id.toLowerCase();
  if(r.vendor==='Anthropic')return /^(?:anthropic\/)?claude-(fable|opus|sonnet|haiku)-\d/.exec(id)?.[1]||'';
  if(r.vendor==='OpenAI')return /^(?:openai\/)?gpt-\d+(?:\.\d+)*-(astra|sol|terra|luna)(?:[-:]|$)/.exec(id)?.[1]||'';
  if(r.vendor==='Google')return /^(?:google\/)?gemini-\d+(?:\.\d+)*-(carbon|argon|neon|hydrogen)(?:[-:]|$)/.exec(id)?.[1]||'';
  // Select the six domestic families by their recorded maker as well as name.
  // A third-party derivative such as deepseek-r1t2-chimera is not a DeepSeek release.
  const family=/^(?:moonshotai\/|parasail-)?(deepseek|glm|kimi|minimax|step|qwen)(?=[-.\d])/.exec(id)?.[1];
  return family&&domestic[family]===r.vendor?family:'';
 }

 // Recognize only explicit release components. The remaining SKU (including size,
 // high/pro, Flash Lite, preview and :batch/:tee) must match independently.
 const rules=[
  /^(?:anthropic\/)?(claude-(?:fable|opus|sonnet|haiku|mythos)-)(\d{1,3}(?:[.-]\d{1,3})*)(?:-\d{8})?(-high)?$/,
  /^(?:openai\/)?(gpt-)(\d+(?:\.\d+)*)(-(?:astra|sol|terra|luna|mini|nano|pro|chat|codex)(?:-pro|-max|-mini)?)?$/,
  /^(?:google\/)?(gemini-)(\d+(?:\.\d+)*)(-(?:carbon|argon|neon|hydrogen|flash-lite|flash|pro)(?:-high|-preview|-c)?)$/,
  /^(deepseek-v)(\d+(?:\.\d+)*)(-flash|-pro)(?:-\d{4})?$/,
  /^(glm-)(\d+(?:\.\d+)*)(-flash|-turbo|-air|v)?$/,
  /^(?:moonshotai\/)?(kimi-k|minimax-m|step-|grok-)(\d+(?:\.\d+)*)(-flash|-pro|-code)?$/,
  /^(qwen)-?(\d+(?:\.\d+)*)(-max|-plus|-flash|-\d+b(?:-a\d+b)?)(?:-\d{2}-\d{2}|-\d{4}|-\d{8})?$/
 ];
 function release(r){
  if(r.media==='image'||r.vendor==='未标注')return null;
  const id=r.id.toLowerCase(), [name,channel='']=id.split(':');
  if(id!==name+(channel?':'+channel:''))return null;
  for(const pattern of rules){
   const hit=pattern.exec(name);
   if(hit)return {line:JSON.stringify([r.vendor,hit[1],hit[3]||'',channel]),version:hit[2].split(/[.-]/).map(Number)};
  }
  return null;
 }
 function compare(a,b){
  for(let i=0;i<Math.max(a.length,b.length);i++){
   const diff=(a[i]||0)-(b[i]||0);
   if(diff)return diff;
  }
  return 0;
 }
 // Compute this once per station scope, before search, pricing groups or the
 // "multiple stations" filter can accidentally promote an earlier release.
 function latestRows(rows){
  const newest=new Map();
  for(const {release:r} of rows){
   if(r&&(!newest.has(r.line)||compare(r.version,newest.get(r.line))>0))newest.set(r.line,r.version);
  }
  return rows.filter(({release:r})=>!r||compare(r.version,newest.get(r.line))===0);
 }

 // Arrange already-filtered rows for display only. Each quote and comparison
 // still belongs to its exact key, including spelling, qualifiers and origin.
 function catalogPage(rows,minimum,target){
  const grouped=new Map();
  let total=0;
  for(const r of rows){
   const bucket=JSON.stringify([r.vendor,r.media,r.series,r.vendor==='未标注'?r.origin:'']);
   if(!grouped.has(bucket))grouped.set(bucket,{row:r,models:new Map(),count:0});
   const family=grouped.get(bucket);
   if(!family.models.has(r.key)){
    family.models.set(r.key,{row:r,items:[],sites:new Set()});
    total++;
   }
   const model=family.models.get(r.key);
   model.items.push(r);
   model.sites.add(r.origin);
   family.count++;
  }
  const rank=r=>r.series?all.indexOf(r.series):all.length;
  const families=[...grouped.values()].sort(({row:a},{row:b})=>
   rank(a)-rank(b)||a.vendor.localeCompare(b.vendor,'zh-CN')||a.media.localeCompare(b.media));
  const edition=id=>(id.includes(':')?2:0)+Number(/-(high|pro)(?=:|$)/i.test(id));
  const version=r=>r.series&&r.release?r.release.version:[];
  // A single Claude, GPT or Gemini selection fits in four families. For
  // longer lists, finish the last family and include a shared return target.
  const through=target?families.findIndex(f=>f.models.has(target)):-1;
  const page=[];
  let shown=0;
  for(const family of families){
   if(families.length>4&&shown>=minimum&&page.length>through)break;
   const models=[...family.models.values()].sort((a,b)=>
    compare(version(b.row),version(a.row))||edition(a.row.id)-edition(b.row.id)||
    b.sites.size-a.sites.size||a.row.id.localeCompare(b.row.id,'en',{numeric:true}));
   const releases=new Map();
   for(const m of models){
    const v=version(m.row).join('.');
    if(!releases.has(v))releases.set(v,[]);
    releases.get(v).push(m);
   }
   page.push({row:family.row,count:family.count,size:models.length,releases});
   shown+=models.length;
  }
  return {page,shown,total};
 }
 return {series,groups,all,labels,seriesOf,release,compare,latestRows,catalogPage};
})();
