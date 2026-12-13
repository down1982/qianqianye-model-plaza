"""Browser regression for EUR in station and exact-ID comparison views."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from urllib.parse import urlencode
import os
import sys

url = sys.argv[1] if len(sys.argv) > 1 else Path("index.html").resolve().as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("MP_CHROMIUM"), args=["--no-sandbox"])
    for width in (390, 1440):
        page = b.new_page(viewport={"width": width, "height": 920})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url + "?view=scaleway", wait_until="domcontentloaded")
        station = page.locator("#results")
        for term in ("deepseek-v4.1-flash-1017", "€0.60", "€1.80", "€0.12", "€5.50"):
            expect(station).to_contain_text(term)
        page.goto(url + "?" + urlencode(dict(view="models", q="glm-5.3", versions="all")), wait_until="domcontentloaded")
        card = page.locator(".dash-model").filter(has=page.get_by_text("glm-5.3", exact=True))
        if card.get_attribute("open") is None:
            card.locator("summary").click()
        expect(card.locator("tr[data-origin=scaleway]:visible td")).to_have_text(["欧元", "€1.80", "€5.50"])
        expect(card.locator("tr[data-origin=chutes]:visible")).to_contain_text("US$")
        card.locator(".compare-link").click()
        detail = page.locator("#comparison")
        expect(detail.locator("h2")).to_have_text("glm-5.3")
        expect(detail.locator(".compare-block").filter(has=page.locator("article[data-origin=scaleway]")).locator("h3")).to_contain_text("EUR")
        expect(detail.locator("article[data-origin=chutes]")).to_contain_text("US$")
        expect(detail.locator("article[data-origin=scaleway] .compare-tier b")).to_have_text(["€1.80", "€5.50", "—", "—"])
        for model, maker, origin, amount in (
            ("deepseek-v4.1-flash-1017", "DeepSeek", "scaleway", "€0.12"),
            ("DeepSeek-V4.1-Flash-1017", "DeepSeek", "ovhcloud", "US$0.31"),
        ):
            page.goto(url + "?" + urlencode(dict(view=origin, model=model, maker=maker, media="text")))
            expect(detail.locator("h2")).to_have_text(model)
            expect(detail.locator("article[data-origin=" + origin + "]")).to_contain_text(amount)
            expect(detail.locator("article[data-origin=" + ("ovhcloud" if origin == "scaleway" else "scaleway") + "]")).to_have_count(0)
        assert not errors, errors
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        print(width, "Scaleway EUR, USD separation, cache, and exact ID verified")
    b.close()
