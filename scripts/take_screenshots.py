r"""Take the README screenshots automatically with a headless browser.

1. Start the app in another window:   .\scripts\dev.ps1
2. Run from the project root:         python scripts/take_screenshots.py

One-time setup:  pip install playwright   and   python -m playwright install chromium
Writes docs/screenshots/overview.png, jobs.png, skills.png, predict.png and lab.png
"""

from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request

from skillscope.config import PROJECT_ROOT

WEB = "http://localhost:5173"
API_HEALTH = "http://127.0.0.1:8000/api/health"
OUT = PROJECT_ROOT / "docs" / "screenshots"


def reachable(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=5):
            return True
    except (urllib.error.URLError, OSError):
        return False


def wait_for(url: str, label: str, seconds: int = 60) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        if reachable(url):
            return True
        time.sleep(2)
    print(f"ERROR: {label} is not reachable at {url}. Start the app first with:  .\\scripts\\dev.ps1")
    return False


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is not installed. Run:  pip install playwright   and   python -m playwright install chromium")
        return 1

    if not (wait_for(API_HEALTH, "The API") and wait_for(WEB, "The web app")):
        return 1
    OUT.mkdir(parents=True, exist_ok=True)

    def open_page(page, route: str, ready_text: str) -> None:
        """Go to a page, wait for real data, fold the help boxes and let animations finish."""
        page.goto(f"{WEB}/#{route}")
        page.wait_for_selector(f"text={ready_text}")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.evaluate("document.querySelectorAll('details.howto').forEach(d => d.removeAttribute('open'))")
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(2200)

    def scroll_to_heading(page, name: str) -> None:
        page.get_by_role("heading", name=name, exact=True).evaluate("el => el.scrollIntoView({block: 'start'})")
        page.evaluate("window.scrollBy(0, -24)")
        page.wait_for_timeout(1500)

    def shot(page, name: str) -> None:
        target = OUT / f"{name}.png"
        page.screenshot(path=str(target))
        print(f"saved {target.relative_to(PROJECT_ROOT)}")

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            context = browser.new_context(
                viewport={"width": 1360, "height": 860}, device_scale_factor=1.25, color_scheme="dark"
            )
            page = context.new_page()
            page.set_default_timeout(30000)

            open_page(page, "/", "postings tracked")
            shot(page, "overview")

            open_page(page, "/jobs", "Showing")
            page.evaluate("window.scrollTo(0, 150)")
            page.wait_for_timeout(600)
            shot(page, "jobs")

            open_page(page, "/skills", "Which skills belong to which role")
            scroll_to_heading(page, "Which skills belong to which role")
            shot(page, "skills")

            open_page(page, "/predict", "Try an example")
            page.get_by_role("button", name="Data engineer", exact=True).click()
            page.get_by_role("button", name="Suggest roles").click()
            page.wait_for_selector("text=In plain words")
            page.wait_for_timeout(2600)
            shot(page, "predict")

            open_page(page, "/lab", "Always guessing the most common role")
            scroll_to_heading(page, "The models")
            shot(page, "lab")

            browser.close()
    except Exception as error:  # noqa: BLE001 - show a friendly hint for any browser problem
        print(f"Screenshot failed: {error}")
        print("If the browser is missing, run:  python -m playwright install chromium")
        return 1

    print(f"\nDone: 5 screenshots in {OUT.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())