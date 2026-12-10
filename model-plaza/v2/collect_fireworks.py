"""Verify exact Fireworks Serverless USD Token rates from public HTML captures."""
import json
import re
import sys
from datetime import date
from pathlib import Path

from collect_together import MONEY, clean, decimal_tuple, read
from token_scope import qualified

WEB = 'https://fireworks.ai'
MODELS = {
    'kimi': ('Kimi K3.1 Pro', 'kimi-k3p1-pro', 'Moonshot AI', 'Moonshot',
             'moonshotai/Kimi-K3.1-Pro', 'kimi-k3.1-pro'),
    'glm': ('GLM 5.3 Flash', 'glm-5p3-flash', 'Z.ai', '智谱',
            'zai-org/GLM-5.3-Flash', 'glm-5.3-flash'),
}
HEADER = ['Model', 'Input', 'Cached input', 'Output', 'Priority (input / cached / output)']


def standard_rate(page, label):
    found = []
    for table in page.xpath('//table'):
        rows = [[clean(c.itertext()) for c in r.xpath('./th|./td')]
                for r in table.xpath('./thead/tr|./tbody/tr|./tr')]
        if not rows or rows[0] != HEADER:
            continue
        if [clean(c.itertext()) for c in table.xpath('./caption')] != [
                'Highlighted Serverless rates, Standard and Priority (USD per 1M tokens)']:
            continue
        for row in rows[1:]:
            if row[:1] != [label]:
                continue
            if len(row) != 5:
                raise ValueError(f'Unexpected columns: {label}')
            values = [re.fullmatch(MONEY, v) for v in row[1:4]]
            if any(v is None for v in values):
                raise ValueError(f'Not a measurable USD quote: {label}')
            i, c, o = [v[1] for v in values]
            found.append(decimal_tuple((i, o, c)))
    if len(found) != 1:
        raise ValueError(f'Missing or ambiguous Standard table row: {label}')
    return found[0]


def detail_rate(page, label, slug, provider, base):
    ident = 'accounts/fireworks/models/' + slug
    words = clean(page.xpath('//text()[not(ancestor::script or ancestor::style)]'))
    if ([clean(h.itertext()) for h in page.xpath('//h1')] != [label] or
            not re.search(r'\bmodel path:\s*' + re.escape(ident) + r'\s', words) or
            not re.search(r'\bProvider ' + re.escape(provider)
                          + r' Hugging\s?[Ff]ace ' + re.escape(base) + r'\s', words) or
            not re.search(r'\bServerless Supported\b', words)):
        raise ValueError(f'Wrong or unavailable exact model: {label}')
    rates = re.findall(r'\bAvailable Serverless (?:Run queries immediately, pay only for usage )?'
                       + MONEY + ' / ' + MONEY + ' / ' + MONEY +
                       r' (?:Run queries immediately, pay only for usage )?Per 1M Tokens \(input/cached input/output\)',
                       words)
    if len(rates) != 1:
        raise ValueError(f'Missing or ambiguous Serverless quote: {label}')
    i, c, o = rates[0]
    return decimal_tuple((i, o, c))


def build(path, stamp):
    date.fromisoformat(stamp[:10])
    source = WEB + '/pricing'
    pricing = read(path / 'pricing.html', source)
    result = []
    for key, (label, slug, provider, vendor, base, model) in MODELS.items():
        link = WEB + '/models/fireworks/' + slug
        rate = standard_rate(pricing, label)
        if rate != detail_rate(read(path / (key + '.html'), link), label, slug, provider, base):
            raise ValueError(f'Pricing and exact model pages disagree: {label}')
        row = dict(origin='fireworks', id=model, modelId='accounts/fireworks/models/' + slug,
                   vendor=vendor, kind='token', media='text', currency='USD', basis='百万 Token',
                   group='Serverless · 标准', tiers=[dict(label='', p=[format(v.normalize(), 'f')
                                                for v in rate] + [None], extra={})],
                   link=link, notes=['标准 Token 价；不含 Priority、Fast、Ultra-fast、Flex、Spot、美国专属或专用部署；缓存写入未公开，未验证实扣。支持图片输入不等于生图。'])
        if not qualified(row):
            raise ValueError(f'Outside supported Token scope: {label}')
        result.append(row)
    return dict(sources=dict(fireworks=dict(name='Fireworks AI', source=source, asOf=stamp,
                models=len(result), note='只列公开定价表与精确型号页一致的 Serverless 标准美元 Token 价。其他服务档位、地域、训练和促销不混入。')), rows=result)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('usage: collect_fireworks.py CAPTURE_DIR SNAPSHOT_TIME OUTPUT')
    out = build(Path(sys.argv[1]), sys.argv[2])
    Path(sys.argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
