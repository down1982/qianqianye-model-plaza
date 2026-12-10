"""Synthetic guards for the Together public-page extractor."""
from decimal import Decimal
from unittest import TestCase
from lxml import html
from collect_together import from_catalog, from_detail

class Together(TestCase):
    title = 'Sample 5'
    row = ['Sample 5','$0.30 $0.006 (cached)','$1.20']
    other=['Sample 5 US geo-pinned','$0.375 $0.0075 (cached)','$1.50']
    id='org/Sample-5'
    block='Serverless Endpoint org/Sample-5 Input price $0.30 / 1M tokens $0.006 (cached) / 1M Output price $1.20 / 1M tokens Input modalities Text Image Output modalities Text Category Chat'

    def test_standard_dedupe_and_geo_exclusion(self):
        self.assertEqual(from_catalog([self.other,self.row,self.row],self.title), tuple(map(Decimal,('0.30','1.20','0.006'))))
    def test_reject_ambiguous_rows(self):
        with self.assertRaises(ValueError): from_catalog([self.row,['Sample 5','$0.30 $0.007 (cached)','$1.20']],self.title)
    def test_reject_promotion_and_missing_cache(self):
        for row in (['Sample 5 PROMO',self.row[1],self.row[2]],['Sample 5','$0.30','$1.20']):
            with self.assertRaises(ValueError): from_catalog([row],self.title)
    def detail(self, body):
        return from_detail(html.fromstring('<div>'+body+'</div>'),self.id)
    def test_text_output_even_if_image_input(self):
        self.assertEqual(self.detail(self.block),tuple(map(Decimal,('0.30','1.20','0.006'))))
    def test_wrong_id_output_or_unit_not_inferred(self):
        for body in (self.block.replace(self.id,self.id+'-alias'),self.block.replace('Output modalities Text','Output modalities Image'),self.block.replace('/ 1M tokens','/ image')):
            with self.assertRaises(ValueError): self.detail(body)
