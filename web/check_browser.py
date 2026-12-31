"""Optional CI acceptance checks for local file use in installed Chrome."""

import csv
import json
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "docs/UrbanFlowBench.html"


def check(page, out):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(5000)
    page.goto(HTML.as_uri())
    page.locator("#map svg").wait_for()
    expected = json.loads(page.locator("#model").text_content())["cases"]
    seen = set()
    for study, layouts, angles in [
        ("I", ["podium", "canopy", "windbreak"], [22.5, 45]),
        ("D", ["district"], [0, 22.5, 45]),
        ("C", ["2D", "1D"], [0, 22.5, 45]),
        ("A", ["A"], [0]),
    ]:
        page.select_option("#study", study)
        for layout in layouts:
            if len(layouts) > 1:
                page.select_option("#variant", layout)
            for angle in angles:
                key = layout if study == "A" else f"{layout}_{angle}"
                page.get_by_role("button", name=f"{angle}°", exact=True).click()
                points = expected[key]["points"]
                assert page.locator("#readings tbody tr").count() == len(points), key
                for field in ("3", "4", "5"):
                    page.select_option("#quantity", field)
                    assert page.locator(".dot").count() == len(points), key
                    assert page.locator(".selected").count() == 1
                page.locator(".dot").first.click()
                assert int(page.input_value("#probe")) == points[0][0]
                page.locator(".dot").first.press("ArrowRight")
                assert int(page.input_value("#probe")) == points[1][0]
                with page.expect_download() as download:
                    page.click("#download")
                assert download.value.suggested_filename == f"UrbanFlowBench_{key}.csv"
                with download.value.path().open(newline="") as stream:
                    exported = list(csv.reader(stream))[1:]
                assert len(exported) == len(points)
                for row, p in zip(exported, points, strict=True):
                    assert row[1] == key and int(row[4]) == p[0]
                    assert [float(row[6]), float(row[7]), *map(float, row[9:])] == p[1:]
                if key == "1D_0":
                    assert "Failed numerics" in page.inner_text("#metrics")
                if key == "district_0":
                    assert "Control failed" in page.inner_text("#metrics")
                if key in {"A", "1D_0", "district_0"}:
                    page.screenshot(path=out / f"{key}.png", full_page=True)
                seen.add(key)
    assert seen == set(expected)
    page.click("#reset")
    assert page.input_value("#probe") == "58"
    for width in (1360, 390, 320):
        page.set_viewport_size({"width": width, "height": 920})
        for section in ("explorer", "data", "report"):
            page.locator(f'nav a[href="#{section}"]').click()
            page.locator("#" + section).wait_for()
            assert page.evaluate(
                "document.documentElement.scrollWidth <= window.innerWidth"
            ), (width, section)
            if section == "explorer":
                assert page.locator(".numbers strong").evaluate_all(
                    "nodes=>new Set(nodes.map(n=>n.getBoundingClientRect().bottom)).size===1"
                )
                page.screenshot(path=out / f"view-{width}.png", full_page=True)
    page.set_viewport_size({"width": 1360, "height": 920})
    page.emulate_media(media="print")
    assert not page.locator("footer").is_visible()
    assert page.locator(".sheet .scroll").evaluate_all(
        "els=>els.every(e=>e.scrollWidth<=e.clientWidth+1)"
    )
    pdf = out / "UrbanFlowBench-report.pdf"
    page.pdf(path=pdf, prefer_css_page_size=True, print_background=True)
    pages = PdfReader(pdf).pages
    print("Print pages", len(pages))
    assert len(pages) == 2
    assert "28.8%" in pages[0].extract_text() and "700" in pages[1].extract_text()
    assert not errors, errors
    print(
        "Checked all 16 views, 48 map states, CSV values, keyboard controls, responsive layout and print."
    )


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(exist_ok=True, parents=True)
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome)
        try:
            check(browser.new_page(offline=True), target)
        finally:
            browser.close()
