#!/usr/bin/env python3
"""Offline normalize AIHubMix's public model detail snapshots for Model Plaza."""
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
import argparse
import json
from pathlib import Path
import re

BASE = 'https://aihubmix.com'
VENDORS = {'claude': 'Anthropic', 'gemini': 'Google', 'gpt': 'OpenAI'}
FIELD = ('input', 'output', 'cache read', 'cache write')
CACHE = {'cache write 5 minutes': '缓存写 5 分钟', 'cache write 1 hour': '缓存写 1 小时'}
MODEL = re.compile(r'(?:claude|gemini|gpt)-[a-z0-9.-]+')
DOLLAR = re.compile(r'\$([0-9]+(?:\.\d+)?)/M tokens', re.I)

class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables, self.codes = [], []
        self.table = self.row = self.cell = self.code = None

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            if self.table is not None:
                raise ValueError('nested table')
            self.table = []
        elif tag == 'tr' and self.table is not None:
            self.row = []
        elif tag in ('td','th') and self.row is not None:
            self.cell = []
        elif tag == 'code':
            self.code = []

    def handle_endtag(self, tag):
        if tag == 'table' and self.table is not None:
            self.tables.append(self.table)
            self.table = self.row = self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.table.append(self.row)
            self.row = self.cell = None
        elif tag in ('td','th') and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()))
            self.cell = None
        elif tag == 'code' and self.code is not None:
            self.codes.append(''.join(self.code).strip())
            self.code = None

    def handle_data(self, value):
        if self.cell is not None:
            self.cell.append(value)
        if self.code is not None:
            self.code.append(value)

def amount(s):
    if s in ('', '-', '—'):
        return None
    m = DOLLAR.fullmatch(s)
    if m is None:
        raise ValueError('unknown USD/1M token cell: '+s)
    return format(Decimal(m[1]), 'f')

def parse(model, raw):
    if MODEL.fullmatch(model) is None:
        raise ValueError('invalid model identifier')
    page = Tables()
    page.feed(raw)
    if model not in page.codes:
        raise ValueError('page does not display requested model ID')
    tables = [t for t in page.tables if t and {'input','output'} <= set(c.lower() for c in t[0])]
    if len(tables) != 1:
        raise ValueError('expected one public pricing table')
    head, *body = tables[0]
    head = [v.lower() for v in head]
    if len(set(head)) != len(head):
        raise ValueError('duplicate price headers')
    tiers, labels, side = [], set(), []
    for row in body:
        if [v.lower() for v in row] == head:
            continue
        if len(row) != len(head):
            raise ValueError('unexpected price row width')
        d = dict(zip(head,row))
        label = d.get('tier','')
        if label in labels or ('tier' in d and not label):
            raise ValueError('duplicate or empty tier')
        p = [amount(d.get(k,'')) for k in FIELD]
        if None in p[:2]:
            raise ValueError('missing input/output')
        extra = {cn: v for k,cn in CACHE.items() if (v:=amount(d.get(k,''))) is not None}
        tiers.append({'label':label,'p':p,'extra':extra})
        labels.add(label)
        for k,v in d.items():
            if k not in ('tier', *FIELD, *CACHE) and v not in ('', '-', '—'):
                side.append((label+' · ' if label else '')+k+': '+v)
    if not tiers:
        raise ValueError('no verified price rows')
    return dict(origin='aihubmix',id=model,modelId=model,vendor=VENDORS[model.split('-')[0]],
        kind='token',currency='USD',basis='百万 Token',group='公开模型页',
        tiers=tiers,notes=['站方公开报价；未试扣费，不包含单列工具费和多媒体输入费。'],
        link=BASE+'/model/'+model, extraCharges=side)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory',type=Path); ap.add_argument('--as-of',required=True)
    ap.add_argument('ids',nargs='+')
    args=ap.parse_intermixed_args()
    if len(set(args.ids)) != len(args.ids):
        ap.error('duplicate model IDs')
    rows=[parse(m,(args.directory/(m+'.html')).read_text()) for m in args.ids if MODEL.fullmatch(m)]
    if len(rows) != len(args.ids):
        ap.error('invalid model identifier')
    print(json.dumps({'sources':{'aihubmix':{'name':'AIHubMix','source':BASE+'/models',
        'asOf':args.as_of,'models':len(rows),'note':'首批重点文本型号；美元公开报价，保留长上下文、缓存。'}},'rows':rows},ensure_ascii=False,indent=2))

if __name__ == '__main__':
    main()
