"""Read exact public Model APIs USD token quotes from saved FriendliAI model pages."""
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import re
import sys

from lxml import html

BASE = 'https://friendli.ai/models/'
SOURCE = 'https://friendli.ai/pricing?product=serverless-endpoints'
IDS = ('zai-org/GLM-5.4', 'zai-org/GLM-5.3', 'zai-org/GLM-5.3-Flash',
       'zai-org/GLM-5.2', 'google/gemma-4-31B-it')
NOTE = 'FriendliAI 公开 Model APIs 美元价；缓存未列为未知。不含 Dedicated Endpoints、BYOG 或定制合同。'
LABELS = ('Input', 'Output', 'Cached Input')


def only(values):
    if len(values) != 1:
        raise ValueError('Missing or ambiguous expected element')
    return values[0]


def parse(markup, model_id):
    root = html.fromstring(markup)
    if only(root.xpath('//link[@rel="canonical"]/@href')) != BASE + model_id:
        raise ValueError('Unexpected model ID')
    output = only(root.xpath('//p[normalize-space(.)="Output Modalities"]')).getparent()
    if output.xpath('.//span[@class="badge-label"]/text()') != ['Text']:
        raise ValueError('Not text output')
    header = only(root.xpath('//p[normalize-space(.)="Pricing - Model APIs"]'))
    fields = header.getparent().getparent()
    badges = fields.xpath('./div[1]//span[@class="badge-label"]/text()')
    if badges not in ([], ['10% OFF']) or (badges and model_id != IDS[1]):
        raise ValueError('Unexpected promotion')
    normal, promo = {}, {}
    for line in list(fields)[1:]:
        name, price = line.xpath('./p')
        label = name.text_content().strip()
        if label not in LABELS or label in normal:
            raise ValueError('Unexpected or duplicate price component')
        amount, unit = list(price)
        if unit.text_content().strip() != '/ 1M tokens':
            raise ValueError('Unexpected price unit')
        values = [v.strip() for v in amount.itertext() if v.strip()]
        if len(values) != (2 if badges else 1) or not all(
                re.fullmatch(r'\$\d+(?:\.\d+)?', v) and Decimal(v[1:]) > 0 for v in values):
            raise ValueError('Invalid price')
        normal[label] = values[-1][1:]
        if badges:
            if Decimal(values[0][1:]) != Decimal(normal[label]) * Decimal('0.90'):
                raise ValueError('Unexpected discount amount')
            promo[label] = values[0][1:]
    if not {'Input', 'Output'} <= normal.keys() or (badges and 'Cached Input' not in normal):
        raise ValueError('Missing disclosed price')
    def tier(label, rates):
        return dict(label=label, p=[rates.get(key) for key in LABELS] + [None], extra={})
    tiers = [tier('', normal)] if not badges else [
        tier('官网限时 9 折 · 截止日未公布', promo), tier('常规价', normal)]
    vendor = '智谱' if model_id.startswith('zai-org/') else 'Google'
    return dict(origin='friendli-ai', id=model_id, modelId=model_id, vendor=vendor,
                kind='token', media='text', currency='USD', basis='百万 Token',
                group='FriendliAI Model APIs', tiers=tiers, notes=[NOTE], link=BASE+model_id)


def collect(folder, stamp):
    if datetime.fromisoformat(stamp).tzinfo is None:
        raise ValueError('Snapshot timezone is required')
    rows = [parse((folder / (model_id.split('/')[-1]+'.html')).read_bytes(), model_id) for model_id in IDS]
    return dict(sources={'friendli-ai': dict(name='FriendliAI', source=SOURCE,
                asOf=stamp, models=len(rows), note=NOTE)}, rows=rows)


if __name__ == '__main__':
    directory, timestamp, dest = sys.argv[1:]
    Path(dest).write_text(json.dumps(collect(Path(directory), timestamp), ensure_ascii=False, indent=2)+'\n')
