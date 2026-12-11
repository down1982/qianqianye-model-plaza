"""Read an anonymous SambaCloud pricing table and public model catalog."""
import json
import re
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from lxml import html
from token_scope import qualified

PRICE = "https://cloud.sambanova.ai/plans/pricing"
API = "https://api.sambanova.ai/v1/models"
CAT = "https://docs.sambanova.ai/docs/en/models/sambacloud-models"
RATE = re.compile(r"((?:0|[1-9][0-9]*)\.[0-9]{2,6}) USD")
PRICE_COLS = ("Model", "Cached Input Tokens", "Input (per 1M tokens)", "Output (per 1M tokens)")
CAT_COLS = ("Developer", "Model ID", "Context length", "Supported modalities", "View on Hugging Face")
MODELS = {
    "GLM-5.3": ("Z.ai", "智谱", "Text"),
    "MiniMax-M3.1-Flash": ("MiniMax", "MiniMax", "Text, Image, Video"),
    "gemma-4-31B-it": ("Google", "Google", "Text, Image"),
    "gpt-oss-120b": ("OpenAI", "OpenAI", "Text"),
}

def unique_rows(raw, header, idx):
    doc = html.fromstring(raw)
    tables = []
    for table in doc.xpath("//table"):
        rows = [tuple(" ".join(c.text_content().split()) for c in tr.xpath("./th|./td"))
                for tr in table.xpath(".//tr")]
        if rows and rows[0] == header:
            tables.append(rows[1:])
    if len(tables) != 1 or not tables[0]:
        raise ValueError("Missing or ambiguous expected table")
    rows = tables[0]
    if any(len(r) != len(header) or not r[idx] for r in rows):
        raise ValueError("Malformed table row")
    by_id = {r[idx]: r for r in rows}
    if len(by_id) != len(rows):
        raise ValueError("Duplicate exact model ID")
    return by_id

def rate(value):
    m = RATE.fullmatch(value)
    if not m or float(m[1]) <= 0:
        raise ValueError("Unknown currency or invalid price")
    return m[1]

def build(price, catalog, stamp, public_json=None):
    if datetime.fromisoformat(stamp).utcoffset() is None:
        raise ValueError("Snapshot requires timezone")
    q = unique_rows(price, PRICE_COLS, 0)
    live = unique_rows(catalog, CAT_COLS, 1)
    public = {}
    if public_json is not None:
        for item in json.loads(public_json)["data"]:
            ident = item["id"]
            if ident in public:
                raise ValueError("Duplicate API model ID")
            public[ident] = item["pricing"]
    rows = []
    for ident, (maker, vendor, modalities) in MODELS.items():
        if ident not in q or ident not in live or live[ident][0] != maker or live[ident][3] != modalities:
            raise ValueError(f"Unverified model or changed modality: {ident}")
        _, cache, inp, out = q[ident]
        if cache != "N/A":
            rate(cache)  # The public header lacks a multiplier. Do not publish the amount.
        inp, out = rate(inp), rate(out)
        cache_value = None
        if public_json is not None:
            pricing = public[ident]
            for key, expected in (("prompt", inp), ("completion", out)):
                if Decimal(pricing[key])*1000000 != Decimal(expected):
                    raise ValueError("API input/output and price card differ")
            read = pricing.get("input_cache_read")
            if cache == "N/A":
                if read is not None:
                    raise ValueError("Unexpected API cache read where card says N/A")
            elif read is None or Decimal(read)*1000000 != Decimal(rate(cache)):
                raise ValueError("API cache read and price card differ")
            else:
                cache_value = rate(cache)
        notes = ["常规公开标价：USD／百万 Token；未用账户实际扣费验证。"]
        if cache_value is not None:
            notes.append("缓存读取由公开 API 单 Token 值和官方价目表交叉核对；缓存写入未报价。")
        elif cache != "N/A":
            notes.append("缓存栏倍率未交叉核实，暂不计入。")
        if modalities != "Text":
            notes.append("多模态输入、文本输出；只对比文本报价，不按生图或视频报价。")
        row = dict(origin="sambanova",id=ident.lower(),modelId=ident,vendor=vendor,kind="token",
                   media="text",currency="USD",basis="百万 Token",group="公开按量",
                   tiers=[dict(label="",p=[inp,out,cache_value,None],extra={})],link=PRICE,notes=notes)
        if not qualified(row):
            raise ValueError("Out of scope")
        rows.append(row)
    return dict(sources=dict(sambanova=dict(name="SambaNova",source=PRICE,asOf=stamp,models=len(rows),
       note="官方公开价与在售模型 ID 逐项核对；缓存读仅收双源一致项；不推断缓存写入或多模态输入价格。")),rows=rows)

if __name__ == "__main__":
    if len(sys.argv) not in (5,6):
        raise SystemExit("usage: collect_sambanova.py pricing.html models.html timezone-aware-ISO8601 output.json [public-models.json]")
    price, models, stamp, out = sys.argv[1:5]
    public = Path(sys.argv[5]).read_bytes() if len(sys.argv) == 6 else None
    data = build(Path(price).read_bytes(), Path(models).read_bytes(), stamp, public)
    Path(out).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
