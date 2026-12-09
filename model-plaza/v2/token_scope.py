"""Publication boundary: verified numeric token quotes and text/image outputs only."""
from decimal import Decimal, InvalidOperation
import re

NON_TEXT = re.compile(r'image|imagen|dall[.-]?e|banana|diffusion|(?:^|[-/])flux|(?:^|[-/])omni|(?:^|[-/])veo|sora|embedding|rerank|moderation|whisper|text.to.speech|tts|speech|lyria|audio|video|transcri', re.I)

def amount(x):
    if x is None or isinstance(x, bool):
        return False
    try:
        d = Decimal(str(x))
        return d.is_finite() and d >= 0
    except InvalidOperation:
        return False

def tiers_valid(tiers):
    return bool(tiers) and all(isinstance(t, dict) and len(t.get('p') or []) >= 2
        and amount(t['p'][1]) and all(v is None or amount(v) for v in t['p']) for t in tiers)

def qualified(row):
    if row.get('kind') != 'token' or row.get('ref') or not tiers_valid(row.get('tiers')):
        return False
    unit = row.get('basis', '')
    if row.get('media') == 'image':
        return unit == '百万图像 Token' and bool(row.get('link'))
    return row.get('media', 'text') == 'text' and 'Token' in unit and all(amount(t['p'][0]) for t in row['tiers']) and not NON_TEXT.search(row['id'])

def build_image_rows(doc, model, at):
    if doc.get('id') != model:
        raise ValueError('model identity mismatch')
    out = []
    for route in doc['endpoints']:
        if not any(v.get('type') == 'image' for v in route.get('output_modalities', [])):
            continue
        prices = route.get('pricing') or []
        if not prices or any(p.get('unit') != 'token' or p.get('billable') not in {'input_image','output_image'} or not amount(p.get('cost_usd')) for p in prices):
            continue
        keys = [p['billable'] for p in prices]
        if len(set(keys)) != len(keys) or 'output_image' not in keys:
            continue
        by = {p['billable']:format(Decimal(str(p['cost_usd'])) * 1_000_000, 'f') for p in prices}
        out.append(dict(origin='openrouter',id=model.split('/',1)[1],modelId=model,
            vendor={'google':'Google','openai':'OpenAI'}[model.split('/',1)[0]],
            group=route['provider_name']+" · "+route['provider_slug'],kind='token',media='image',
            currency='USD',basis='百万图像 Token',
            tiers=[dict(label='',p=[by.get('input_image'),by['output_image'],None,None])],
            notes=['专用生图端点 · 未列费项不按零计',f'采集：{at}'],
            link='https://openrouter.ai/api/v1/images/models/'+model+'/endpoints'))
    return out
