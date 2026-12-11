"""Read GroqCloud's public production table and exact model-card prices. No API calls."""
import json
import re
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from lxml import html
from token_scope import qualified

SOURCE = "https://console.groq.com/docs/models"
MODELS = {
    "openai/gpt-oss-120b": ("OpenAI", True),
    "openai/gpt-oss-20b": ("OpenAI", True),
}
DOLLARS = r"\$([0-9]+\.[0-9]{2,6})"

def normalized(obj):
    return " ".join(" ".join(obj.itertext()).split())

def one(values, what):
    if len(values) != 1:
        raise ValueError("Missing or duplicate " + what)
    return values[0]

def money(value):
    if not re.fullmatch(r"[0-9]+\.[0-9]{2,6}", value) or Decimal(value) <= 0:
        raise ValueError("Unverified positive USD price")
    return value

def catalog(raw, ident):
    doc = html.fromstring(raw)
    eligible = []
    for table in doc.xpath("//table"):
        section = table.xpath("preceding::*[self::h2 or self::h3][1]")
        if section and normalized(section[0]) == "Production Models":
            h = [normalized(x) for x in table.xpath("./thead//th")]
            if h[:4] == ["MODEL ID", "SPEED (T/SEC)", "PRICE PER 1M TOKENS", "RATE LIMITS (DEVELOPER PLAN)"]:
                eligible.append(table)
    table = one(eligible, "production per-million table")
    row = one([x for x in table.xpath("./tbody/tr") if x.xpath("./td[1]") and ident in
               {s.strip() for s in x.xpath("./td[1]//text()")}], ident)
    cell = normalized(one(row.xpath("./td[3]"), "model price column"))
    m = re.fullmatch(DOLLARS + r" input " + DOLLARS + r" output", cell, re.I)
    if not m:
        raise ValueError("Unexpected public price format")
    return tuple(money(v) for v in m.groups())

def card(raw, ident, cached_expected):
    doc = html.fromstring(raw)
    info = one(doc.xpath("//h3[normalize-space()='PRICING']"), "pricing block")
    if ident not in {x.strip() for x in doc.xpath("//code/text()")}:
        raise ValueError("Model card does not confirm exact ID")
    labels = {}
    for item in info.getparent().xpath("./div/div"):
        t = [s.strip() for s in item.itertext() if s.strip()]
        if len(t) != 4 or t[0] not in {"Input", "Output", "Cached Input"} or t[0] in labels or not re.fullmatch(DOLLARS,t[1]) or t[-1] != "/ $1":
            raise ValueError("Unexpected model card price or label")
        labels[t[0]] = money(t[1][1:])
    expected = {"Input", "Output"} | ({"Cached Input"} if cached_expected else set())
    if set(labels) != expected:
        raise ValueError("Card scope or cached input changed")
    return labels["Input"], labels["Output"], labels.get("Cached Input")

def build(public_catalog, cards, stamp):
    if datetime.fromisoformat(stamp).utcoffset() is None or set(cards) != set(MODELS):
        raise ValueError("Missing timestamp or exact model cards")
    rows = []
    for ident,(vendor,cached_expected) in MODELS.items():
        v = card(cards[ident], ident, cached_expected)
        if tuple(map(Decimal, v[:2])) != tuple(map(Decimal, catalog(public_catalog, ident))):
            raise ValueError("Model card and production catalog disagree: " + ident)
        notes = ["公开标准同步 API 报价；不包含 Batch、Flex、专享容量或额外工具费用。"]
        if v[2] is not None:
            notes.append("缓存读取仅在命中时计价，以型号卡 Cached Input 的明示单价为准。")
        row = dict(origin="groq",id=ident,modelId=ident,vendor=vendor,kind="token",media="text",currency="USD",basis="百万 Token",
                   group="标准同步 API",tiers=[dict(label="",p=[*v,None],extra={})],link=SOURCE.replace("/models","/model/")+ident,
                   notes=notes)
        if not qualified(row):
            raise ValueError("Not in Token scope")
        rows.append(row)
    return dict(sources=dict(groq=dict(name="GroqCloud",source=SOURCE,asOf=stamp,models=len(rows),note="公开 Production Models 表和各型号卡交叉核价。")),rows=rows)

if __name__ == "__main__":
    cat,a,b,stamp,out = sys.argv[1:]
    cards = {k:Path(p).read_bytes() for k,p in zip(MODELS, [a,b])}
    Path(out).write_text(json.dumps(build(Path(cat).read_bytes(),cards,stamp),ensure_ascii=False,indent=2)+"\n")
