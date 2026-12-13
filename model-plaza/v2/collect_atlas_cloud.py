"""Extract exact on-demand USD text prices from a saved Atlas Cloud public page."""
from datetime import datetime
from pathlib import Path
import json
import re
import sys
from urllib.parse import parse_qs, urljoin, urlparse
from lxml import html

URL = 'https://www.atlascloud.ai/pricing/models'
PICKS = {
    'DeepSeek V4.1 Flash 1017': ('deepseek-ai/deepseek-v4.1-flash-1017', 'DeepSeek'),
    'DeepSeek V4.1 Flash': ('deepseek-ai/deepseek-v4.1-flash', 'DeepSeek'),
    'GLM 5.4': ('zai-org/glm-5.4', '智谱'),
    'GLM 5.3 Flash': ('zai-org/glm-5.3-flash', '智谱'),
}
LABELS = ('Input tokens', 'Output tokens', 'Cache read')
NOTE = 'Atlas Cloud 公开按量 USD 价。缓存写入未披露；不含 Coding Plan、赠金、专用算力或定制折扣。'


def norm(text):
    return ' '.join(text.split())


def parse(markup, stamp):
    if datetime.fromisoformat(stamp).tzinfo is None:
        raise ValueError('Snapshot timezone is required')
    root = html.fromstring(markup)
    quotes = []
    for name, (model_id, vendor) in PICKS.items():
        cards = root.xpath('//article[.//h3[normalize-space(.)=$name]]', name=name)
        if len(cards) != 1:
            raise ValueError(f'Missing or ambiguous model card: {name}')
        card, = cards
        links = card.xpath('.//a[starts-with(@href,"/pricing/models/calculator?")]/@href')
        if len(links) != 1 or parse_qs(urlparse(links[0]).query).get('model') != [model_id]:
            raise ValueError(f'Unverified exact model ID: {name}')
        labels = {
            'LLM', 'Billed by the token', 'Our Price (USD)', 'per 1M tokens',
        }
        if not labels.issubset({norm(t) for t in card.itertext()}):
            raise ValueError(f'Unverified text billing or USD unit: {name}')
        prices = {}
        for row in card.xpath('.//div[contains(@class,"__tableRow")]'):
            vals = [norm(e.text_content()) for e in row]
            if not vals or vals[0] not in LABELS:
                continue
            if len(vals) != 7:
                raise ValueError(f'Unexpected price row: {name}')
            label, _, unit, price, base, discount, _ = vals
            if (label in prices or unit != '/1M tokens' or price != base or discount != '-'
                    or not re.fullmatch(r'\$[0-9]+(?:\.[0-9]+)?', price)):
                raise ValueError(f'Ambiguous or discounted price row: {name} {label}')
            prices[label] = price[1:]
        if set(prices) != set(LABELS):
            raise ValueError(f'Missing named price rows: {name}')
        quotes.append(dict(origin='atlas-cloud', id=model_id, modelId=model_id, vendor=vendor,
                           kind='token', media='text', currency='USD', basis='百万 Token',
                           group='Atlas Cloud On-Demand',
                           tiers=[dict(label='', p=[prices[k] for k in LABELS]+[None], extra={})],
                           notes=[NOTE], link=urljoin(URL, links[0])))
    return dict(sources={'atlas-cloud': dict(name='Atlas Cloud',source=URL,asOf=stamp,
                       models=len(quotes),note=NOTE)}, rows=quotes)


if __name__ == '__main__':
    src, stamp, output = sys.argv[1:]
    data = parse(Path(src).read_text(), stamp)
    Path(output).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
