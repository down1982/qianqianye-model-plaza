"""Parse exact public Cloudflare Unified Billing cards captured as Markdown; no network."""
from datetime import datetime
from decimal import Decimal
from pathlib import Path
import json,re,sys
from html import unescape
from token_scope import qualified

BASE="https://developers.cloudflare.com"
POLICY=BASE+"/ai-gateway/features/unified-billing/"
KEY="cloudflare"
MODELS=[
 ("fable","anthropic/claude-fable-5.2","anthropic","Anthropic",True),
 ("neon","google/gemini-4-neon","google-vertex-ai","Google",False),
 ("sol","openai/gpt-6.2-sol","openai","OpenAI",True),
]
FEE="A 5% fee is applied to all credits purchased through Unified Billing."
PASS="Inference pricing from providers is passed through with no markup"
THRESHOLD=r"For requests with more than 272K input tokens, input and cache rates double and output costs 1\.5 times the short-context rate for the full request\."
def one(xs, name):
 if len(xs)!=1: raise ValueError(name)
 return xs[0]
def usd(s):
 m=re.fullmatch(r'\$([0-9]+\.[0-9]{2,6})',s)
 if not m or Decimal(m[1])<=0: raise ValueError("Invalid USD amount")
 return m[1]
def build(d,stamp):
 if datetime.fromisoformat(stamp).utcoffset() is None: raise ValueError("Timezone required")
 policy=d['billing']
 if FEE not in policy or PASS not in policy or any(s not in policy for s in ("Anthropic","Google Vertex AI","OpenAI")):
  raise ValueError("Unconfirmed Unified Billing policy")
 rows=[]
 for slug,ident,provider,vendor,write in MODELS:
  raw=d[slug]
  if not re.search(r'^\s*\x60'+re.escape(ident)+r'\x60(?: Copy)?[ \t]*$',raw,re.M) or "Text Generation" not in raw:
   raise ValueError("Wrong model or modality: "+ident)
  part=one(re.findall(r'^## Providers\s*\n(.+?)^## ',raw,re.M|re.S),"Missing provider section")
  head=one(re.findall(r'^\| Provider \| .*$',part,re.M),"Missing header")
  r=one([x for x in part.splitlines() if re.match(r'^\| (?!Provider|---)',x)],"Missing or additional provider")
  cells=r.strip('|').split('|')
  if cells[1].strip()!=f'`{provider}`': raise ValueError("Unexpected provider")
  if slug=='sol':
   if head!="| Provider | ID | Pricing |" or len(cells)!=3: raise ValueError("Changed context pricing format")
   official=unescape(re.sub(r'<[^>]*>',' ',d['sol-official']))
   if not re.search(THRESHOLD,' '.join(official.split())) or "gpt-6.2-sol" not in official:
    raise ValueError("Unverified context boundary")
   tags=re.fullmatch(r'\s*<ul>((?:<li>[^<>]+</li>){8})</ul>\s*',cells[2])
   if not tags: raise ValueError("Changed pricing bands")
   prices={}
   for name,n in re.findall(r'<li>([^:]+): (\$[0-9.]+) per 1M tokens</li>',tags[1]):
    if name in prices: raise ValueError("Duplicate rate")
    prices[name]=usd(n)
   bands=("Short-context","Long-context"); fields=("input","output","cached input","cache write")
   if set(prices)!={b+' '+f for b in bands for f in fields}: raise ValueError("Missing billing field")
   tiers=[dict(label=label,p=[prices[b+' '+f] for f in fields],extra={}) for b,label in zip(bands,["≤272K 输入","＞272K 输入"])]
   notes=["超过 272K 输入 Token 后，整次请求按长上下文档计价。分界依据 OpenAI 同型号官方文档。","缓存写入列为此路由公开单价，不套用其它保留期或服务档。"]
  else:
   if "Token prices are in USD per 1M tokens." not in part: raise ValueError("Missing unit")
   if head!="| Provider | ID | Input | Cached input | "+("Cache write | " if write else "")+"Output |" or len(cells)!=5+int(write): raise ValueError("Changed fields")
   vals=[usd(x.strip()) for x in cells[2:]]
   tiers=[dict(label="",p=[vals[0],vals[-1],vals[1],vals[2] if write else None],extra={})]
   notes=["缓存写入为该路由公开单价，未在此型号卡确认保留期。" if write else "该路由未列缓存写入单价，不按零计。"]
  path="ai/models/"+ident
  row=dict(origin=KEY,id=ident,modelId=ident,vendor=vendor,kind="token",media="text",currency="USD",basis="百万 Token",group="Unified Billing · "+provider,tiers=tiers,notes=notes,link=BASE+"/"+path+"/")
  if not qualified(row): raise ValueError("Not in Token scope")
  rows.append(row)
 return dict(sources={KEY:dict(name="Cloudflare AI Gateway",source=POLICY,asOf=stamp,models=len(rows),note="仅 Cloudflare 托管统一账单，不含自带密钥、Workers AI 或企业协议价。下表为推理扣额；自助预充另收 5%（付 US$105 得 US$100 额度），未加到 Token 栏。")},rows=rows)

if __name__=="__main__":
 root,stamp,out=sys.argv[1:]
 d={s:(Path(root)/(s+(".html" if s=="sol-official" else ".md"))).read_text() for s in ("billing","fable","neon","sol","sol-official")}
 Path(out).write_text(json.dumps(build(d,stamp),ensure_ascii=False,indent=2)+"\n")
