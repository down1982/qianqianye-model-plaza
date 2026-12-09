// Canonical labels are presentation-only. Never derive ownership from a model-name prefix.
const vendorAliases = Object.freeze(Object.assign(Object.create(null), {
 '360':'360', 'alibaba':'阿里巴巴','alibaba cloud':'阿里巴巴','aliyun':'阿里巴巴','qwen':'阿里巴巴','通义千问':'阿里巴巴','阿里巴巴':'阿里巴巴',
 'anthropic':'Anthropic','openai':'OpenAI','open ai':'OpenAI','google':'Google','google deepmind':'Google','deepseek':'DeepSeek','minimax':'MiniMax',
 'moonshot':'Moonshot','moonshot ai':'Moonshot','moonshotai':'Moonshot','月之暗面':'Moonshot','z-ai':'智谱','z.ai':'智谱','zai-org':'智谱','zhipu':'智谱','zhipu ai':'智谱','智谱':'智谱','智谱ai':'智谱',
 'stepfun':'阶跃星辰','step fun':'阶跃星辰','阶跃星辰':'阶跃星辰','xai':'xAI','x-ai':'xAI','spacexsi':'xAI',
 'tencent':'腾讯','hunyuan':'腾讯','腾讯混元':'腾讯','腾讯':'腾讯','baidu':'百度','百度':'百度','xiaomi':'小米','xiaomi mimo':'小米','小米':'小米',
 'bytedance':'字节跳动','bytedance-seed':'字节跳动','字节跳动':'字节跳动','meta':'Meta','meta-llama':'Meta',
 'amazon':'Amazon','cohere':'Cohere','ibm-granite':'IBM','microsoft':'Microsoft','mistralai':'Mistral AI','nvidia':'NVIDIA','perplexity':'Perplexity','openrouter':'OpenRouter',
 'aion-labs':'AionLabs','fireworks':'Fireworks AI','inclusionai':'InclusionAI','nousresearch':'Nous Research','pixverse':'PixVerse','typesafe':'TypeSafe',
 'rekaai':'Reka','sakana':'Sakana AI','scaledown':'ScaleDown','thinkingmachines':'Thinking Machines','tngtech':'TNG','upstage':'Upstage','writer':'Writer','iflytek':'讯飞','讯飞':'讯飞','未标注':'未标注'
}));
function canonicalVendor(value){
 const label=String(value??'').normalize('NFKC').trim().replace(/\s+/g,' ');
 return vendorAliases[label.toLowerCase()]||label||'未标注';
}
// Same curated first-level filters in every station. Full catalog rows remain searchable.
const primaryVendors=Object.freeze(['Anthropic','OpenAI','Google','xAI','DeepSeek','智谱','Moonshot','MiniMax','阶跃星辰','阿里巴巴']);
