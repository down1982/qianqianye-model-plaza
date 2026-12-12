"""Cross-check dated public Parasail shared Serverless rates against exact SKU cards."""
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import json
import re
import sys

from collect_inference_net import Text
from token_scope import qualified

BASE = "https://www.parasail.io"
SOURCE = BASE + "/pricing"
MODELS = (
    ("Kimi K3.1 Pro", "kimi-k31-pro", "parasail-kimi-k31-pro", "Moonshot"),
    ("GLM-5.3 Flash", "glm-53-flash", "parasail-glm-53-flash", "智谱"),
    ("MiniMax M3.1 Flash", "minimax-m31-flash", "parasail-minimax-m31-flash", "MiniMax"),
)
USD = r"[0-9]+(?:\.[0-9]{1,6})?"

def nodes(html):
    p = Text()
    p.feed(html)
    return p.nodes

def one(a, marker):
    if a.count(marker) != 1:
        raise ValueError(f"Missing or duplicate marker: {marker}")
    return a.index(marker)

def positive(values):
    if any(Decimal(v) <= 0 for v in values) or Decimal(values[2]) > Decimal(values[0]):
        raise ValueError("Invalid rate")
    return tuple(values)

def shared_table(html, day):
    a = nodes(html)
    start = one(a, "Serverless endpoints")
    end = one(a, "Elastic Endpoints · New")
    section = a[start:end]
    one(section, f"Rates as of {day} (UTC).")
    if not any(section[i:i+3] == ["Input", "Output", "Cache read"] for i in range(len(section))):
        raise ValueError("Missing rate headers")
    if not any("1M tokens" in v for v in section):
        raise ValueError("Unknown token unit")
    return section

def table_price(section, label):
    i = one(section, label)
    raw = section[i+1:i+4]
    if len(raw) != 3 or not all(re.fullmatch(r"\$"+USD,v) for v in raw):
        raise ValueError("Incomplete USD rate")
    return positive(tuple(v[1:] for v in raw))

def card_price(html, label, ident, day):
    a = nodes(html)
    end = one(a, "Endpoint")
    start = one(a, "Model details")
    one(a[:start],label)
    if start >= end or a[end+1] != ident or "Per 1M tokens" not in a[:start]:
        raise ValueError("Different endpoint or unit")
    pattern = rf"\$({USD}) in · \$({USD}) out · \$({USD}) cache read \(as of {re.escape(day)} UTC\)"
    matches = [m.groups() for v in a[start:end] if (m := re.fullmatch(pattern,v))]
    if len(matches) != 1:
        raise ValueError("Incomplete or stale SKU card")
    return positive(matches[0])

def build(pricing, cards, stamp):
    date = datetime.fromisoformat(stamp)
    if date.utcoffset() is None:
        raise ValueError("Timezone required")
    day = date.astimezone(timezone.utc).date().isoformat()
    section = shared_table(pricing,day)
    rows = []
    for label, slug, ident, vendor in MODELS:
        prices = table_price(section,label)
        if tuple(map(Decimal,prices)) != tuple(map(Decimal,card_price(cards[slug],label,ident,day))):
            raise ValueError("Pricing and card disagree")
        row = dict(origin="parasail", id=ident, modelId=ident, vendor=vendor, kind="token",
                   media="text",currency="USD",basis="百万 Token",group="Serverless",
                   tiers=[dict(label="",p=[*prices,None],extra={})],
                   notes=["共享 Serverless 价；缓存写入未公开，不按零计。"],link=f"{BASE}/models/{slug}")
        if not qualified(row):
            raise ValueError("Not in token scope")
        rows.append(row)
    return dict(sources={"parasail":dict(name="Parasail",source=SOURCE,asOf=stamp,models=len(rows),
                note="仅收录共享 Serverless；单价与同日精确 Endpoint 型号卡一致。不含 Elastic、企业协议、促销或专享端点。")},rows=rows)

if __name__ == "__main__":
    directory, stamp, out = sys.argv[1:]
    path = Path(directory)
    cards={m[1]:(path/(m[1]+".html")).read_text() for m in MODELS}
    Path(out).write_text(json.dumps(build((path/"pricing.html").read_text(),cards,stamp),ensure_ascii=False,indent=2)+"\n")
