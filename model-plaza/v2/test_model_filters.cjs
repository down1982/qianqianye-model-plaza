const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const filters=vm.runInNewContext(fs.readFileSync(path.join(__dirname,'model_filters.js'),'utf8')+'\nmodelFilters;');
const row=(id,vendor='Anthropic',media='text')=>({id,vendor,media});
const latest=entries=>filters.latestRows(entries.map(r=>({...r,release:filters.release(r)}))).map(r=>r.id);
const ids=(vendor,...list)=>latest(list.map(id=>row(id,vendor)));

test('Claude subfamilies stay distinct and older releases disappear',()=>{
 assert.deepEqual(ids('Anthropic','claude-fable-5','claude-opus-4-8','claude-sonnet-5','claude-haiku-4-5-20251001',
  'claude-fable-5-2','claude-opus-5-5','claude-sonnet-5-5','claude-haiku-5-5'),
  ['claude-fable-5-2','claude-opus-5-5','claude-sonnet-5-5','claude-haiku-5-5']);
});
test('compare numerical versions, ignoring a trailing snapshot date',()=>{
 assert.deepEqual(ids('Anthropic','claude-opus-5-9-20251201','claude-opus-5.10','claude-opus-5-10','claude-opus-5'),
  ['claude-opus-5.10','claude-opus-5-10']);
 assert.deepEqual(ids('Anthropic','claude-sonnet-4-20250514','claude-sonnet-4-5'),['claude-sonnet-4-5']);
});
test('all quotes at the latest version stay, regardless of station or group',()=>{
 const rows=[{...row('claude-fable-5-1'),origin:'A',group:'a'},{...row('claude-fable-5-2'),origin:'B',group:'b'},
  {...row('claude-fable-5-2'),origin:'B',group:'c'},{...row('claude-fable-5.2'),origin:'C'}];
 assert.deepEqual(latest(rows),['claude-fable-5-2','claude-fable-5-2','claude-fable-5.2']);
 assert.deepEqual(latest(rows.filter(r=>r.origin==='A')),['claude-fable-5-1']);
});
test('high, pro, batch and tee routes have their own version sequences',()=>{
 assert.deepEqual(ids('Anthropic','claude-opus-4-6-high','claude-opus-5','claude-opus-4.5:batch','claude-opus-5:batch','claude-opus-5-5'),
  ['claude-opus-4-6-high','claude-opus-5:batch','claude-opus-5-5']);
 assert.deepEqual(ids('OpenAI','gpt-5.6-sol','gpt-6-sol-pro','gpt-6.1-sol','gpt-6.2-sol','gpt-6-luna','gpt-6.1-terra','gpt-6.2-astra'),
  ['gpt-6-sol-pro','gpt-6.2-sol','gpt-6-luna','gpt-6.1-terra','gpt-6.2-astra']);
 assert.deepEqual(ids('智谱','glm-5.1:tee','glm-5.2','glm-5.3-flash','glm-5.4'),['glm-5.1:tee','glm-5.3-flash','glm-5.4']);
});
test('different editions, sizes and unrecognized names stay visible',()=>{
 assert.deepEqual(ids('Google','gemini-3.1-flash-lite','gemini-3.6-flash','gemini-3.8-flash','gemini-4-neon-high','gemini-4-neon'),
  ['gemini-3.1-flash-lite','gemini-3.8-flash','gemini-4-neon-high','gemini-4-neon']);
 assert.deepEqual(ids('阿里巴巴','qwen3.5-27b','qwen3.5-35b-a3b','qwen3.8-27b','qwen3.8-max-0902','qwen4-max'),
  ['qwen3.5-35b-a3b','qwen3.8-27b','qwen4-max']);
 assert.deepEqual(ids('DeepSeek','deepseek-v4-flash-0731','deepseek-v4-pro','deepseek-v4.1-flash-1017','deepseek-v4.1-flash-all-time'),
  ['deepseek-v4-pro','deepseek-v4.1-flash-1017','deepseek-v4.1-flash-all-time']);
 assert.equal(filters.release(row('claude-sonnet-latest')),null);
 assert.equal(filters.release(row('claude-sonnet-5.5:batch:tee')),null);
});
test('unknown vendors, separate makers and image billing remain independent',()=>{
 const list=[row('glm-5.2','未标注'),row('glm-5.4','智谱'),row('glm-4.7','Other'),row('glm-4.6','智谱','image')];
 assert.deepEqual(latest(list),list.map(r=>r.id));
 assert.equal(filters.seriesOf(row('deepseek-r1t2-chimera','TNG')),'');
 assert.equal(filters.seriesOf(row('parasail-kimi-k31-pro','Moonshot')),'kimi');
 assert.equal(filters.seriesOf(row('gemini-3.1-flash-image','Google','image')),'gemini-image');
 assert.equal(filters.seriesOf(row('gpt-5.4-image-2','OpenAI','image')),'gpt-image');
});
test('the three bulk selections are disjoint and individually editable',()=>{
 assert.equal(new Set(filters.all).size,filters.all.length);
 assert.equal(filters.groups.compare.length,12);
 assert.equal(filters.groups.domestic.length,6);
 assert.equal(filters.groups.image.length,2);
 assert.equal(filters.seriesOf(row('anthropic/claude-fable-5.2')),'fable');
 assert.equal(filters.seriesOf(row('openai/gpt-6.2-sol','OpenAI')),'sol');
 assert.equal(filters.seriesOf(row('google/gemini-4-neon','Google')),'neon');
});

function quote(id,origin='A',vendor='Anthropic',media='text'){
 const r={...row(id,vendor,media),origin};
 return {...r,key:JSON.stringify([vendor,id,media,vendor==='未标注'?origin:'']),
  series:filters.seriesOf(r),release:filters.release(r)};
}
test('display groups keep exact spellings, editions, duplicate site groups and counts',()=>{
 const rows=['claude-opus-5.5:batch','claude-opus-5-5-high','claude-opus-5.5','claude-opus-5-5'].map(id=>quote(id));
 rows.push(quote('claude-opus-5-5','B'),quote('claude-opus-5-5','B'));
 const {page,shown,total}=filters.catalogPage(rows,1);
 assert.equal(page.length,1);
 assert.equal(shown,4);
 assert.equal(total,4);
 assert.equal(page[0].count,6);
 const models=page[0].releases.get('5.5');
 assert.deepEqual(Array.from(models,m=>m.row.id),['claude-opus-5-5','claude-opus-5.5','claude-opus-5-5-high','claude-opus-5.5:batch']);
 assert.equal(models[0].items.length,3);
 assert.equal(models[0].sites.size,2);
});
test('older releases have ordered numeric headings only when included',()=>{
 const rows=['claude-fable-5.9','claude-fable-5-10','anthropic/claude-fable-5.10','claude-fable-5'].map(id=>quote(id));
 const releases=list=>filters.catalogPage(list,12).page[0].releases;
 assert.deepEqual(Array.from(releases(rows).keys()),['5.10','5.9','5']);
 assert.deepEqual(Array.from(releases(filters.latestRows(rows)).keys()),['5.10']);
 assert.equal(releases(rows).get('5.10').length,2);
});
test('catalog pagination stops between families and includes a late return target',()=>{
 const rows=['claude-fable-5-2','claude-opus-5-5','claude-opus-5-5-high','claude-sonnet-5-5','claude-haiku-5-5'].map(id=>quote(id));
 rows.push(quote('gpt-6.2-astra','B','OpenAI'));
 const first=filters.catalogPage(rows,2);
 assert.equal(first.shown,3);
 assert.equal(first.total,6);
 assert.equal(first.page.length,2);
 assert.equal(filters.catalogPage(rows,2,rows.at(-1).key).shown,6);
 assert.equal(filters.catalogPage(rows,2,'missing').shown,3);
});
test('unclassified model groups keep media, maker and unlabelled origins separate',()=>{
 const entries=[quote('unknown','A','未标注'),quote('unknown','B','未标注'),
  quote('unknown','A','Other'),quote('unknown','A','Other','image')];
 const {page,total}=filters.catalogPage(entries,12);
 assert.equal(page.length,4);
 assert.equal(total,4);
 assert.ok(page.every(f=>f.count===1&&f.releases.has('')));
});
