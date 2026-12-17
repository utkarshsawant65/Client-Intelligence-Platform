"""Dev tool: capture README screenshots of the running UI (needs `pip install playwright` + `playwright install
chromium`; not a runtime requirement).

    streamlit run streamlit_app.py      # in another terminal
    python scripts/capture_screenshots.py
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8501"
OUT = Path(__file__).resolve().parents[1] / "docs" / "images"


def settle(page, ms=2500):
    page.wait_for_timeout(ms)
    page.wait_for_selector('[data-testid="stStatusWidget"]', state="hidden", timeout=60000)
    page.wait_for_timeout(600)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        page.goto(URL)
        page.get_by_text("Client Intelligence Workbench").wait_for(timeout=60000)
        settle(page)
        page.locator('[data-testid="stSidebar"] [data-testid="stSelectbox"]').first.click()   # no client preselected
        page.keyboard.type("Halden Bet")
        page.keyboard.press("Enter")
        settle(page)
        page.get_by_text("At risk", exact=True).first.click()
        settle(page)
        page.get_by_text("Halden Bet").first.wait_for()
        page.screenshot(path=OUT / "briefing.png", full_page=True)
        page.get_by_role("tab", name="How it was checked").click()
        settle(page, 1500)
        page.screenshot(path=OUT / "verifier_audit.png", full_page=False)
        page.get_by_role("tab", name="More detail").click()
        for name in ("Consumption", "Commercial"):                         # pages inside "More detail"
            page.locator('[data-testid="stRadio"]').filter(has_text="Run trace").get_by_text(name, exact=True).click()
            settle(page, 1500)
            page.screenshot(path=OUT / f"{name.lower()}.png", full_page=False)
        page.get_by_text("Portfolio Radar", exact=True).first.click()
        settle(page)
        page.screenshot(path=OUT / "portfolio_radar.png", full_page=False)
        browser.close()
    print("Saved:", ", ".join(sorted(f.name for f in OUT.glob("*.png"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
