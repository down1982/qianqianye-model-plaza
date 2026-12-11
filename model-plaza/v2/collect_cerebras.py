"""Extract the exact public Developer Tier table without running page scripts."""
import json
import re
import sys
from pathlib import Path
from datetime import datetime
from lxml import html
from collect_sambanova import unique_rows
from token_scope import qualified

PRICE = "https://www.cerebras.ai/pricing"
CAT = "https://inference-docs.cerebras.ai/models/overview"
HEADER = ("Model Name", "Model ID", "Parameters", "Context (free / paid)", "Speed (tokens/s)")
MODELS = {
    "[OPENAI]GPT OSS 120B": ("gpt-oss-120b", "OpenAI GPT OSS", "OpenAI"),
    "[QWEN]Qwen 3.8 27B": ("qwen-3.8-27b", "Qwen 3.8 27B", "阿里巴巴"),
}
START = "self.__next_f.push("
def title(entry):
    if isinstance(entry, dict) and entry.get("style") == "h2":
        return "".join(c.get("text", "") for c in entry.get("children", []) if isinstance(c, dict))
    return ""
def tables(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from tables(v)
    elif isinstance(obj, list):
        for index, entry in enumerate(obj[:-1]):
            if title(entry) == "Developer Tier Pricing":
                nxt = obj[index+1]
                if not isinstance(nxt, dict) or nxt.get("_type") != "table":
                    raise ValueError("Missing Developer Tier table")
                yield nxt["rows"]
        for entry in obj:
            yield from tables(entry)
def parse(raw):
    doc = html.fromstring(raw)
    if len(doc.xpath("//h2[normalize-space()='Developer Tier Pricing']")) != 1:
        raise ValueError("Expected one Developer Tier heading")
    chunks = []
    for s in doc.xpath("//script/text()"):
        s = s.strip()
        if s.startswith(START) and s.endswith(")"):
            value = json.loads(s[len(START):-1])
            if len(value) > 1 and value[0] == 1 and isinstance(value[1], str):
                chunks.append(value[1])
    hits = []
    for record in "".join(chunks).splitlines():
        ident, sep, payload = record.partition(":")
        if sep and re.fullmatch(r"[a-f\d]+", ident) and "Developer Tier Pricing" in payload:
            hits.extend(tables(json.loads(payload)))
    if len(hits) != 1:
        raise ValueError("Missing or repeated Developer Tier evidence")
    lines = [x["cells"] for x in hits[0] if x.get("_type") == "tableRow"]
    if not lines or lines[0] != ["Model","Speed","Input","Output"]:
        raise ValueError("Unexpected pricing schema")
    result = {}
    for row in lines[1:]:
        if len(row)!=4 or row[0] in result:
            raise ValueError("Duplicate or malformed quote")
        result[row[0]]=row
    return result
def rate(value):
    match = re.fullmatch(r"\$\$([0-9]+\.[0-9]{2,6})/M tokens",value)
    if not match or float(match[1]) <= 0:
        raise ValueError("Unsupported price unit")
    return match[1]
def build(price, catalog, stamp):
    if datetime.fromisoformat(stamp).utcoffset() is None:
        raise ValueError("Snapshot requires timezone")
    raw = parse(price)
    cat = unique_rows(catalog, HEADER, 1)
    rows = []
    for label,(ident,official,vendor) in MODELS.items():
        if ident not in cat or cat[ident][0] != official or label not in raw:
            raise ValueError("Unverified exact SKU")
        _, _, inp, out = raw[label]
        row=dict(origin="cerebras",id=ident,modelId=ident,vendor=vendor,kind="token",media="text",currency="USD",basis="百万 Token",
            group="Developer Tier",tiers=[dict(label="",p=[rate(inp),rate(out),None,None],extra={})],link=PRICE,
            notes=["公开 Developer Tier：用于开发、评估和实验，非生产 SLA；仅列文本输入及输出，不包含赠金、专享部署或未公布的缓存单价。"])
        if not qualified(row):
            raise ValueError("Out of scope")
        rows.append(row)
    return dict(sources=dict(cerebras=dict(name="Cerebras",source=PRICE, asOf=stamp,models=len(rows),
       note="公开 Developer Tier 标价；以官方 Shared Inference 型号目录交叉核对。")),rows=rows)
if __name__ == "__main__":
    p,c,t,o=sys.argv[1:]
    Path(o).write_text(json.dumps(build(Path(p).read_bytes(),Path(c).read_bytes(),t),ensure_ascii=False,indent=2)+"\n")
