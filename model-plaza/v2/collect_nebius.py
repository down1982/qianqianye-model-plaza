"""Parse official public model detail HTML and exact December sunset IDs."""
import json
import re
import sys
from datetime import date
from pathlib import Path
from lxml import html
from token_scope import qualified

BASE = 'https://nebius.com/models/'
CATALOG = 'https://nebius.com/token-factory/models'
NOTICE = 'https://docs.tokenfactory.nebius.com/model-deprecations-december-2026.md'
MODELS = {
    'glm': ('zai-org/GLM-5.4', 'GLM-5.4', 'glm-5.4', '智谱'),
    'kimi': ('moonshotai/Kimi-K3.1-Pro', 'Kimi-K3.1-Pro', 'kimi-k3.1-pro', 'Moonshot'),
    'ds': ('deepseek-ai/DeepSeek-V4.1-Flash-1017', 'DeepSeek V4.1 Flash 1017', 'deepseek-v4.1-flash-1017', 'DeepSeek'),
}
LABELS = ('1M Input', '1M Output', '1M Cached')

def norm(text):
    return ' '.join(text.split())

def sunset(raw):
    if '# Model Deprecations: December 2026' not in raw or 'December 21, 2026' not in raw:
        raise ValueError('Missing expected December Serverless notice')
    ids = re.findall(r'^\|\s*`?\[`([^\x60]+)`\]\(', raw, re.M)
    if not ids or len(ids) != len(set(ids)):
        raise ValueError('Missing or ambiguous deprecating model IDs')
    return set(ids)

def price_block(dl):
    d = {}
    for field in dl.xpath('./div'):
        ks, vs = field.xpath('./dt'), field.xpath('./dd')
        if len(ks) != 1 or len(vs) != 1:
            raise ValueError('Malformed rates')
        k, v = norm(ks[0].text_content()), norm(vs[0].text_content())
        if k in d or k not in LABELS or re.fullmatch(r'\$(?:0|[1-9][0-9]*)\.[0-9]{2,6}', v) is None:
            raise ValueError('Unsupported billing unit, currency, rate or duplicate')
        from decimal import Decimal
        if Decimal(v[1:]) <= 0:
            raise ValueError('Nonpositive rate')
        d[k] = v[1:]
    if set(d) != set(LABELS):
        raise ValueError('Missing quote components')
    return [d[k] for k in LABELS]

def extract(raw, model_id, expected_title):
    doc = html.fromstring(raw)
    if (doc.xpath('//link[@rel="canonical"]/@href') != [BASE+model_id] or
            [norm(x.text_content()) for x in doc.xpath('//h1')] != [expected_title]):
        raise ValueError('Exact public model did not match')
    if not doc.xpath('//*[contains(@class,"heroEndpoint")][.//*[normalize-space(.)="Public endpoint"]]'):
        raise ValueError('No public endpoint card')
    hero = doc.xpath('//*[contains(@class,"heroEndpoint")][.//*[normalize-space(.)="Public endpoint"]]//dl[dt or div/dt]')
    base = doc.xpath('//*[contains(@class,"ModelDetail_flavor__")][.//*[starts-with(normalize-space(text()),"Base flavor")]]//dl[dt or div/dt]')
    if len(hero) != 1 or len(base) != 1:
        raise ValueError('Missing or ambiguous public standard-price blocks')
    p = price_block(hero[0])
    if p != price_block(base[0]):
        raise ValueError('Public card disagrees with Base flavor')
    return p + [None]

def build(folder, stamp):
    date.fromisoformat(stamp[:10])
    retiring = sunset((folder/'dep.md').read_text())
    rows = []
    for file, (model, title, canonical, vendor) in MODELS.items():
        if model in retiring:
            raise ValueError(f'Published Serverless retirement: {model}')
        p = extract((folder/(file+'.html')).read_bytes(), model, title)
        row = dict(origin='nebius', id=canonical, modelId=model, vendor=vendor, kind='token',
          media='text',currency='USD',basis='百万 Token',group='公开端点 · Base',
          tiers=[dict(label='',p=p,extra={})],link=BASE+model,
          notes=['仅公共端点 Base 公开报价；缓存读为已缓存输入，不含 Fast、独享部署或账户折扣。未测实际扣费。'])
        if not qualified(row):
            raise ValueError('Outside Token scope')
        rows.append(row)
    return dict(sources=dict(nebius=dict(name='Nebius Token Factory',source=CATALOG,asOf=stamp,models=len(rows),
           note='公共端点价格与 Base 档同页明示数值一致；三条精确模型 ID 已核查 12 月停用通知。')),rows=rows)

if __name__ == '__main__':
    if len(sys.argv)!=4:
        raise SystemExit('usage: collect_nebius.py PUBLIC_CAPTURE_DIR SNAPSHOT_TIME OUTPUT')
    Path(sys.argv[3]).write_text(json.dumps(build(Path(sys.argv[1]),sys.argv[2]),ensure_ascii=False,indent=2)+'\n')
