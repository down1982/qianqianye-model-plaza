"""Compare exact public Inference.net catalog SKUs with the per-SKU HTML rate cards."""
from datetime import datetime,timedelta
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
import json,re,sys
from token_scope import qualified

BASE="https://inference.net"
CATALOG=BASE+"/models.json"
KEY="inference-net"
MODELS=[
 ("moonshotai/kimi-k3.1-pro","kimi-k3-1-pro","Moonshot AI","Moonshot","pro"),
 ("deepseek-v4.1-flash-1017","deepseek-v4-1-flash-1017","DeepSeek","DeepSeek","flash1017"),
 ("glm-5.3-flash","glm-5-3-flash","Z.ai","智谱","glm"),
]
class Text(HTMLParser):
 def __init__(self):
  super().__init__(); self.nodes=[]; self.hidden=0
 def handle_starttag(self,t,a):
  if t in {"script","style"}:self.hidden+=1
 def handle_endtag(self,t):
  if t in {"script","style"}:self.hidden-=1
 def handle_data(self,s):
  if self.hidden==0 and s.strip():self.nodes.append(s.strip())

def rate(s):
 if isinstance(s,bool) or not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,6})?",str(s)) or Decimal(str(s))<=0:
  raise ValueError("Invalid rate")
 return Decimal(str(s))
def hero(html,ident):
 p=Text();p.feed(html); text=p.nodes
 marker="LIVE API PRICING · PER 1M TOKENS"
 if text.count(marker)!=1 or ident not in text: raise ValueError("Missing live card or exact ID")
 card=text[text.index(marker):text.index(marker)+23]
 if not any(re.match(r"\$10 PAYG\b",x) for x in card): raise ValueError("Unconfirmed public PAYG card")
 a=[]
 for label in ("Input","Output","Cache read"):
  if card.count(label)!=1: raise ValueError("Missing labeled rate")
  pos=card.index(label)
  if label=="Cache read":
   if not (card[pos+1].isdigit() and card[pos+2]=="% off"): raise ValueError("Cache card changed")
   pos+=2
  value=card[pos+1]
  if not value.startswith("$"): raise ValueError("Invalid USD rate")
  a.append(rate(value[1:]))
 return a
def build(c,html,stamp):
 st=datetime.fromisoformat(stamp); gen=datetime.fromisoformat(c["generatedAt"])
 if st.utcoffset() is None or gen.utcoffset() is None or not timedelta(minutes=-2)<=st-gen<=timedelta(hours=24):
  raise ValueError("Stale or future capture")
 if c["schemaVersion"]!="1.0" or c["provider"]["url"]!=BASE+"/" or c["catalogStatus"]!="fresh" or c["currency"]!="USD" or c["pricingUnit"]!="per_1m_tokens" or len(c["models"])!=c["modelCount"]:
  raise ValueError("Invalid catalog")
 rows=[]
 for ident,slug,maker,vendor,key in MODELS:
  matches=[m for m in c["models"] if m["apiId"]==ident]
  if len(matches)!=1: raise ValueError("Missing or duplicate exact SKU")
  m=matches[0]; url=f"{BASE}/models/{slug}/"
  if m["slug"]!=slug or m["url"]!=url or m["maker"]!=maker or m["requiresApprovedAccess"] is not False or m["modalities"]["output"]!=["text"] or "text" not in m["modalities"]["input"] or not m["regions"]:
   raise ValueError("Unknown identity, modality or eligibility")
  q=m["pricingUsdPer1M"]
  if set(q)!={"input","output","cachedInput","cacheSavingsPercent"}: raise ValueError("New pricing field not reviewed")
  p=[rate(q[k]) for k in ("input","output","cachedInput")]
  if p!=hero(html[key],ident) or p[2]>p[0]:
   raise ValueError("Live card and catalog disagree")
  row=dict(origin=KEY,id=ident,modelId=ident,vendor=vendor,kind="token",media="text",currency="USD",basis="百万 Token",group="Hosted PAYG",tiers=[dict(label="",p=[*map(str,p),None],extra={})],notes=["仅对应本行精确型号。缓存写入未公开，不按零计。"],link=url)
  if not qualified(row): raise ValueError("Not in token scope")
  rows.append(row)
 return dict(sources={KEY:dict(name="Inference.net",source=CATALOG,asOf=stamp,models=len(rows),note="仅收录公开 Hosted PAYG 文本报价，逐项对照近期目录和模型实时价卡；不含订阅、赠金、其它路线或企业协议价。")}, rows=rows)

if __name__=="__main__":
 root,st,out=sys.argv[1:]
 root=Path(root)
 c=json.loads((root/"models.json").read_text(),parse_float=Decimal)
 h={x[-1]:(root/(x[-1]+".html")).read_text() for x in MODELS}
 Path(out).write_text(json.dumps(build(c,h,st),ensure_ascii=False,indent=2)+"\n")
