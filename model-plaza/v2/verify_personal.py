"""Check the public artifact and exercise the production view at two widths."""
import json
import os
from pathlib import Path
import re
import sys

from playwright.sync_api import expect, sync_playwright

def read_data(html, key):
    return json.loads(re.search(r'id="' + re.escape(key) + r'">(.*?)</script>', html, re.S)[1])

html = Path('index.html').read_text()
archived = set(json.loads(Path('archived-stations.json').read_text()))
extra = read_data(html, 'mp-extra')
assert set(extra['archivedStations']) == archived
assert not archived.intersection(extra['sources'])
assert not archived.intersection(r['origin'] for r in extra['rows'])
assert not read_data(html, 'mp-catalog')['models']
assert read_data(html, 'official-data')['models']
assert Path('../../index.html').read_bytes() == Path('index.html').read_bytes()

url = sys.argv[1] if len(sys.argv) > 1 else Path('../../index.html').resolve().as_uri()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('MP_CHROMIUM'), args=['--no-sandbox'])
    for width in (390, 1440):
        page = browser.new_page(viewport={'width': width, 'height': 920})
        errors = []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.goto(url)
        expect(page.locator('.dash-source-card')).to_have_count(len(extra['sources']) + 1)
        page.locator('#mp-datasources summary').click()
        for station in archived:
            expect(page.locator(f'.dash-source-card[href="?view={station}"]')).to_have_count(0)
        for label in ('OpenRouter', 'Vercel AI Gateway', 'Cloudflare AI Gateway', 'Requesty', 'AIHubMix'):
            expect(page.locator('#mp-source-list')).not_to_contain_text(label)
        for station in archived:
            page.goto(url + f'?view={station}&q=claude-fable-5-2')
            expect(page.locator('#station-sites [data-station=models]')).to_have_attribute('aria-current', 'true')
            expect(page.locator('#q')).to_have_value('claude-fable-5-2')
            expect(page.locator(f'#station-sites [data-station="{station}"]')).to_have_count(0)
            expect(page.locator(f'#results [data-origin="{station}"]')).to_have_count(0)
        page.goto(url + '?view=flyrouter&q=claude-fable-5-2')
        expect(page.locator('#results')).to_contain_text('claude-fable-5-2')
        page.locator('#results .compare-link').first.click()
        detail = page.locator('#comparison')
        expect(detail.locator('h2')).to_have_text('claude-fable-5-2')
        expect(detail.locator('.compare-official')).to_contain_text('$8.00')
        expect(detail.locator('[data-origin=flyrouter]')).to_have_count(1)
        expect(detail.locator('[data-origin=qianqianye]')).to_have_count(1)
        for station in archived:
            expect(detail.locator(f'[data-origin="{station}"]')).to_have_count(0)
        page.goto(url + '?view=siliconflow&q=DeepSeek-V4-Pro')
        row = page.locator('#results tr[data-model]').filter(has_text='DeepSeek-V4-Pro')
        expect(row.locator('.official-price')).to_contain_text('¥4.50–¥9.00')
        expect(row.locator('.official-price')).to_contain_text('¥13.50–¥27.00')
        row.locator('.compare-link').click()
        expect(page.locator('#comparison .compare-official')).to_contain_text('¥4.50–¥9.00')
        page.goto(url + '?view=siliconflow&q=DeepSeek-V4.1-Flash')
        row = page.locator('#results tr[data-model]').filter(has_text='DeepSeek-V4.1-Flash')
        expect(row.locator('.official-price')).to_contain_text('¥0.02–¥0.04')
        expect(row.locator('.official-price')).to_contain_text('09:00–12:00')
        row.locator('.compare-link').click()
        expect(page.locator('#comparison .compare-official')).to_contain_text('¥1.00–¥2.00')
        page.goto(url + '?view=groq&q=gpt-oss')
        expect(page.locator('#results')).to_contain_text('无可比官方价')
        assert page.evaluate('''() => {
          const entry=window.modelPlazaStation.officialEntry;
          return !entry({id:"deepseek-v4-pro",vendor:"Google",media:"text"})
            && !entry({id:"deepseek-v4-pro",vendor:"DeepSeek",media:"image"})
            && !entry({id:"deepseek-flash:batch",vendor:"DeepSeek",media:"text"})
            && entry({id:"deepseek-v4-pro",modelId:"deepseek-flash",vendor:"DeepSeek",media:"text"}).status==="unverified";
        }''')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        assert not errors, errors
        print(width, 'passed: overview, source list, old URLs, comparison, official baseline')
    browser.close()
