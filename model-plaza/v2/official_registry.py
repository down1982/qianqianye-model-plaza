"""Load the shared manufacturer price register with deterministic exact-ID lookups."""
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._/-]*')
MONEY = re.compile(r'[0-9]+(?:\.[0-9]+)?')
LABELS = {'text': {'输入', '输出', '缓存读', '缓存写'},
          'image': {'文本输入', '图像输入', '图像输出', '文本输出', '缓存读'}}


def parse(data):
    if not isinstance(data, dict) or set(data) != {'asOf', 'sources', 'models', 'exact'}:
        raise ValueError('Official price registry fields do not match schema')
    date.fromisoformat(data['asOf'])
    result = dict(asOf=data['asOf'], sources=data['sources'], models=data['models'], exact={})
    for vendor, entries in data['exact'].items():
        if not isinstance(entries, dict) or not entries:
            raise ValueError(f'No exact entries: {vendor}')
        table = {}
        for ident, row in entries.items():
            if not isinstance(row.get('aliases'), list):
                raise ValueError(f'Alias list required: {ident}')
            url = urlsplit(row['url'])
            if url.scheme != 'https' or not url.hostname or url.username or url.password:
                raise ValueError(f'Official HTTPS source required: {ident}')
            date.fromisoformat(row['checkedOn'])
            media = row['media']
            if media not in LABELS:
                raise ValueError(f'Invalid media: {ident}')
            if row.get('status'):
                if row['status'] not in {'retired', 'no_comparable', 'unverified'} or row.get('lines') or row.get('unit') or not row.get('note'):
                    raise ValueError(f'Bad non-price status: {ident}')
                for name in [ident, *row['aliases']]:
                    if not ID.fullmatch(name) or name in table:
                        raise ValueError(f'Duplicate or malformed exact alias: {vendor}/{name}')
                    table[name] = {k:v for k,v in row.items() if k != 'aliases'} | {'modelId':ident}
                continue
            if row['unit'] not in {'美元 / 百万 Token', '人民币 / 百万 Token', '欧元 / 百万 Token'}:
                raise ValueError(f'Exact prices must be quoteable per million tokens: {ident}')
            currency = {'美元': '$', '人民币': '¥', '欧元': '€'}[row['unit'].split(' / ')[0]]
            lines = row['lines']
            keys = [a for a, b in lines]
            mandatory = {'输入','输出'} if media=='text' else {'图像输出'}
            if media not in LABELS or set(keys) - LABELS[media] or len(keys)!=len(set(keys)) or not mandatory.issubset(keys):
                raise ValueError(f'Bad price dimensions: {ident}')
            def valid_money(value):
                parts = value.split('–')
                return (1 <= len(parts) <= 2
                        and all(p.startswith(currency) and MONEY.fullmatch(p[1:]) for p in parts)
                        and (len(parts) == 1 or float(parts[0][1:]) <= float(parts[1][1:])))
            if not all(valid_money(b) for _,b in lines):
                raise ValueError(f'Invalid amount or currency: {ident}')
            for name in [ident, *row['aliases']]:
                if not ID.fullmatch(name) or name in table:
                    raise ValueError(f'Duplicate or malformed exact alias: {vendor}/{name}')
                table[name] = {k:v for k,v in row.items() if k != 'aliases'} | {'modelId':ident}
        result['exact'][vendor] = table
    return result


def read(path=Path('official-prices.json')):
    def no_duplicate(pairs):
        out = {}
        for key, val in pairs:
            if key in out:
                raise ValueError(f'Duplicate JSON key: {key}')
            out[key] = val
        return out
    return parse(json.loads(path.read_text(), object_pairs_hook=no_duplicate))
