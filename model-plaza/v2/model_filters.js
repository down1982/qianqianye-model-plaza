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
 return {series,groups,all,labels,seriesOf,release,compare,latestRows};
})();
