"""Compare exact DeepInfra text model public standard Token prices."""
import json
import re
import sys
from pathlib import Path

from collect_together import MONEY, clean, decimal_tuple, read
from token_scope import qualified

ORIGIN = 'https://deepinfra.com'
MODELS = {
    'deepseek': ('deepseek-ai/DeepSeek-V4-Pro-0813', 'DeepSeek'),
    'glm': ('zai-org/GLM-5.3-Flash', '智谱'),
}
HEADER = ['Model', 'Context', '$ per 1M input tokens', '$ per 1M output tokens', 'Actions']


def catalog_rate(catalog, ident):
    quotes = set()
    label = ident.split('/')[1]
    for table in catalog.xpath('//table'):
        rows = table.xpath('./thead/tr|./tbody/tr|./tr')
        if not rows or [clean(c.itertext()) for c in rows[0].xpath('./th')] != HEADER:
            continue
        for row in rows[1:]:
            cells = row.xpath('./td')
            if not cells or '/' + ident not in cells[0].xpath('.//a/@href'):
                continue
            values = [clean(c.itertext()) for c in cells]
            if len(values) != 5 or values[0] != label:
                raise ValueError(f'Nonstandard or promotional catalog row: {ident}')
            inp = re.fullmatch(MONEY + r' / ' + MONEY + r' cached', values[2])
            out = re.fullmatch(MONEY, values[3])
            if not inp or not out:
                raise ValueError(f'Nonstandard or promotional rates: {ident}')
            quotes.add(decimal_tuple((inp[1], out[1], inp[2])))
    if len(quotes) != 1:
        raise ValueError(f'Missing or ambiguous exact catalog rate: {ident}')
    return quotes.pop()


def detail_rate(page, ident):
    owner, label = ident.split('/')
    headings = page.xpath('//h1')
    if not headings or clean(headings[0].itertext()) != label:
        raise ValueError(f'Unexpected exact detail heading: {ident}')
    hero = headings[0].xpath('ancestor::*[3]')[0]
    categories = hero.xpath('.//a[@href="/models?type=text-generation"]')
    if len(categories) != 1 or clean(categories[0].itertext()) != 'Text Generation':
        raise ValueError(f'Not an exact text generation detail: {ident}')
    words = clean(hero.xpath('.//text()[not(ancestor::script or ancestor::style)]'))
    prefix = 'Models Text Generation ' + owner + ' / ' + label
    match = re.match(re.escape(prefix) + ' ' + MONEY + r' in ' + MONEY +
                     r' out ' + MONEY + r' cached / 1M tokens(?: |$)', words)
    if not match:
        raise ValueError(f'Missing standard USD Token detail rate: {ident}')
    return decimal_tuple(match.groups())


def build(path, stamp):
    pricing = ORIGIN + '/pricing'
    catalog = read(path / 'pricing.html', pricing)
    quotes = []
    for key, (ident, vendor) in MODELS.items():
        url = ORIGIN + '/' + ident
        rates = detail_rate(read(path / (key + '.html'), url), ident)
        if rates != catalog_rate(catalog, ident):
            raise ValueError(f'Public price pages disagree: {ident}')
        note = '公开标准价；缓存写入未公开，未验证实扣。'
        if key == 'deepseek':
            note += '另有 Priority 和 Flex 服务档位，此处不混入标准价格。'
        row = dict(origin='deepinfra', id=ident.split('/')[1].lower(), modelId=ident,
                   vendor=vendor, kind='token', currency='USD', basis='百万 Token',
                   group='标准', tiers=[dict(label='', p=[format(v.normalize(),'f')
                   for v in rates]+[None], extra={})], link=url, notes=[note])
        if not qualified(row):
            raise ValueError(f'Outside supported Token scope: {ident}')
        quotes.append(row)
    return dict(sources={'deepinfra': dict(name='DeepInfra', source=pricing, asOf=stamp,
                note='仅列定价表与型号详情一致的标准美元 Token 价。促销与非标准档位不混入；实际扣费以站方为准。',
                models=len(quotes))}, rows=quotes)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('usage: collect_deepinfra.py CAPTURE_DIR SNAPSHOT_TIME OUTPUT')
    output = build(Path(sys.argv[1]), sys.argv[2])
    Path(sys.argv[3]).write_text(json.dumps(output, ensure_ascii=False, indent=2)+'\n')
