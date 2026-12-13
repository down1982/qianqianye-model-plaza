"""Normalize saved public Baseten Model APIs list and exact model documentation."""
from datetime import datetime
from html import unescape
from pathlib import Path
import json
import re
import sys

PRICING = "https://www.baseten.co/pricing/"
MARK = "Token pricing ($ per 1M tokens)"
PICKS = (
    ("GLM-5.4", "zai-org/GLM-5.4", "智谱", "glm54", "resources/changelog/glm-54-available-on-baseten/"),
    ("GLM-5.3-Flash", "zai-org/GLM-5.3-Flash", "智谱", "glm53", "resources/changelog/glm-53-flash-available-on-baseten/"),
    ("Kimi K3.1 Pro", "moonshotai/Kimi-K3.1-Pro", "Moonshot", "kimi", "resources/changelog/kimi-k31-pro-available-on-baseten/"),
    ("DeepSeek V4.1 Flash 1017", "deepseek-ai/DeepSeek-V4.1-Flash-1017", "DeepSeek", "deepseek", "library/deepseek-v41-flash-1017/"),
)
NOTE = "Model APIs 公布的实时 Token 价，不含专用部署、训练和 Loops；未披露缓存写入。"

def visible(markup):
    markup = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", markup, flags=re.I | re.S)
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", markup)).split())

def parse(pricing, evidence, as_of):
    if datetime.fromisoformat(as_of).tzinfo is None:
        raise ValueError("Explicit snapshot timezone required")
    sections = re.findall(r"<h3\b[^>]*>(.*?)</h3>(.*?)(?=<h3\b|$)", pricing, re.S)
    bands = [html for title, html in sections if visible(title) == MARK]
    if len(bands) != 1:
        raise ValueError("Missing or ambiguous Model APIs USD section")
    by_name = {}
    for row in re.split(r'<div\b[^>]*\brole="row"[^>]*>', bands[0]):
        cells = re.findall(r'<div\b[^>]*\brole="(rowheader|cell)"[^>]*>(.*?)</div>', row, re.S)
        if len(cells) != 4 or [role for role, _ in cells] != ["rowheader", "cell", "cell", "cell"]:
            continue
        name = visible(cells[0][1]).removeprefix("Model ")
        values = [re.fullmatch(rf"{label} \$([0-9]+(?:\.[0-9]+)?)", visible(cell[1]))
                  for label, cell in zip(("Input", "Cache input", "Output"), cells[1:])]
        if all(values):
            i, c, o = (m[1] for m in values)
            by_name.setdefault(name, []).append([i, o, c, None])
    rows = []
    for name, model_id, vendor, file, path in PICKS:
        doc = visible(evidence[file])
        if not re.search(rf"(?<![\w./-]){re.escape(model_id)}(?![\w./-])", doc):
            raise ValueError(f"Exact documentation ID not found: {model_id}")
        prices = by_name.get(name, [])
        if len(prices) != 1:
            raise ValueError(f"Missing or ambiguous price: {name}")
        i,o,c,_ = prices[0]
        if file == "deepseek":
            if any(not re.search(rf"\b{label} \${re.escape(value)}(?![0-9.])", doc) for label,value in (("Input",i),("Cache input",c),("Output",o))) or "Output modalities Text" not in doc:
                raise ValueError("DeepSeek detail does not corroborate price or text output")
        rows.append(dict(origin="baseten", id=model_id, modelId=model_id, vendor=vendor,
                         kind="token", media="text", currency="USD", basis="百万 Token",
                         group="Baseten Model APIs", tiers=[dict(label="",p=prices[0],extra={})],
                         notes=[NOTE], link="https://www.baseten.co/" + path))
    return dict(sources=dict(baseten=dict(name="Baseten",source=PRICING,asOf=as_of,models=len(rows),note=NOTE)),rows=rows)

if __name__ == "__main__":
    root, stamp, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    p = parse((root/"baseten-pricing.html").read_text(),
              {file:(root/(file+".html")).read_text() for _,_,_,file,_ in PICKS}, stamp)
    out.write_text(json.dumps(p, ensure_ascii=False, indent=2)+"\n")
