"""Verify public Chutes hosted USD Token rates against two same-run captures.

Never execute webpage script. Parse the plain JSON argument in the public
pricing page and the documented, credential-free GET /v1/models response.
"""
import json
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from lxml import html
from token_scope import qualified

WEB = 'https://chutes.ai/pricing'
API = 'https://llm.chutes.ai/v1/models'
MODELS = {
    'deepseek-ai/DeepSeek-V4.1-Flash-1017': ('deepseek-v4.1-flash-1017', 'DeepSeek'),
    'zai-org/GLM-5.3': ('glm-5.3', '智谱'),
    'Qwen/Qwen3.8-Max-0902': ('qwen3.8-max-0902', 'Qwen'),
}
DECODER = json.JSONDecoder(parse_float=Decimal)


def page_data(path):
    doc = html.fromstring(path.read_bytes())
    visible = ' '.join(' '.join(doc.xpath('//body//text()[not(ancestor::script or ancestor::style)]')).split())
    if not re.search(r'per 1M tokens', visible, re.I) or any(id not in visible for id in MODELS):
        raise ValueError('Missing visible model identifiers or Token units')
    results = []
    for raw in doc.xpath('//script/text()'):
        m = re.fullmatch(r'\s*self\.__next_f\.push\((\[.*\])\)\s*;?\s*', raw, re.S)
        if not m:
            continue
        packet = DECODER.decode(m[1])
        if len(packet) != 2 or packet[0] != 1 or not isinstance(packet[1], str):
            continue
        for pos in re.finditer(r'"data":\{"models":(?=\[)', packet[1]):
            result, _ = DECODER.raw_decode(packet[1], pos.end())
            if all(any(m.get('id') == key for m in result) for key in MODELS):
                results.append(result)
    if len(results) != 1:
        raise ValueError('Missing or ambiguous pricing data')
    return results[0]


def unique(records, key):
    matched = [r for r in records if r.get('id') == key]
    if len(matched) != 1:
        raise ValueError(f'Missing or duplicate exact model: {key}')
    return matched[0]


def usd(price, keys):
    values = [price.get(key, {}).get('usd') for key in keys]
    if not all(type(v) in (int, Decimal) and Decimal(v).is_finite() and v > 0 for v in values):
        raise ValueError('Missing or invalid exact USD prices')
    return tuple(map(Decimal, values))


def build(page, models, stamp):
    date.fromisoformat(stamp[:10])
    page_models = page_data(page)
    published = DECODER.decode(models.read_text())['data']
    rows = []
    for key, (canonical, vendor) in MODELS.items():
        listing, api = unique(page_models, key), unique(published, key)
        if (listing.get('tee') is not False or api.get('confidential_compute') is not False
                or api.get('owned_by') != 'chutes' or api.get('root') != key
                or api.get('parent') is not None or api.get('output_modalities') != ['text']
                or 'text' not in api.get('input_modalities', []) or api.get('discount_to_user') is not None):
            raise ValueError(f'Not a plain Chutes hosted text route: {key}')
        prices = usd(listing['price'], ('input', 'output', 'cachedInput'))
        if prices != usd(api['price'], ('input', 'output', 'input_cache_read')):
            raise ValueError(f'Public catalog and pricing page disagree: {key}')
        row = dict(origin='chutes', id=canonical, modelId=key, vendor=vendor, kind='token',
                   media='text', currency='USD', basis='百万 Token', group='公开托管 · 标准',
                   tiers=[dict(label='', p=[format(x.normalize(), 'f') for x in prices] + [None], extra={})],
                   link=WEB, notes=['仅 USD 即用即付公开托管价；不含 TEE、TAO、账户折扣、订阅或独享部署。缓存读仅适用符合条件的输入；未测实际扣费。'])
        if not qualified(row):
            raise ValueError(f'Outside supported Token scope: {key}')
        rows.append(row)
    return dict(sources=dict(chutes=dict(name='Chutes', source=WEB, asOf=stamp, models=len(rows),
                note='公开定价页精确数值与匿名模型目录一致；只列已核实的非 TEE 文本路由、USD / 百万 Token。')), rows=rows)


if __name__ == '__main__':
    if len(sys.argv) != 5:
        raise SystemExit('usage: collect_chutes.py PRICING_HTML MODELS_JSON SNAPSHOT_TIME OUTPUT')
    out = build(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
    Path(sys.argv[4]).write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
