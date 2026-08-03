"""Verify Gauge's working browser state at the three committed widths."""

from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SCREENSHOTS = ROOT / "docs" / "screenshots"


def assert_in_view(page: Page, selector: str, width: int) -> None:
    box = page.locator(selector).bounding_box()
    if box is None:
        raise AssertionError(f"{selector} has no rendered box")
    if box["x"] < -0.5 or box["x"] + box["width"] > width + 0.5:
        raise AssertionError(f"{selector} escapes the {width}px viewport: {box}")


def verify_width(browser, base_url: str, width: int, height: int) -> dict:
    page = browser.new_page(viewport={"width": width, "height": height})
    console_errors: list[str] = []
    page.on(
        "console",
        lambda message: console_errors.append(message.text) if message.type == "error" else None,
    )
    page.goto(base_url, wait_until="networkidle")
    page.locator("#stageTitle").wait_for(state="visible")
    page.wait_for_function("document.querySelector('#stageTitle').textContent.startsWith('REJECT')")

    overflow = page.evaluate(
        "({scroll: document.documentElement.scrollWidth, inner: window.innerWidth})"
    )
    if overflow["scroll"] > overflow["inner"]:
        raise AssertionError(f"horizontal overflow at {width}px: {overflow}")

    for selector in (".lintel", ".infeed", ".optical-stage", ".signal-tower", ".control-console"):
        assert_in_view(page, selector, width)

    screenshot = SCREENSHOTS / f"gauge-station-{width}.png"
    page.screenshot(path=str(screenshot), full_page=width == 390)
    result = {
        "width": width,
        "decision": page.locator("#stageTitle").text_content(),
        "regions": page.locator("#regionCount").text_content(),
        "screenshot": str(screenshot.relative_to(ROOT)),
        "console_errors": console_errors,
    }

    if width == 1440:
        page.locator('[data-mode="heat"]').click()
        if "active" not in (page.locator('[data-mode="heat"]').get_attribute("class") or ""):
            raise AssertionError("heat image mode did not become active")

        page.locator("#faultToggle").check()
        page.locator("#runButton").click()
        page.wait_for_function("!document.querySelector('#retryButton').hidden")
        if "MODEL_UNAVAILABLE" not in page.locator("#statusToast").text_content():
            raise AssertionError("fault injection did not surface a bounded model error")
        page.locator("#retryButton").click()
        page.wait_for_function("document.querySelector('#stageTitle').textContent.startsWith('REJECT')")

        page.locator('[data-fixture-id="defective-scratch_018"]').click()
        page.locator("#runButton").click()
        page.wait_for_function("document.querySelector('#stageTitle').textContent.startsWith('HOLD')")
        page.locator("#passButton").click()
        page.wait_for_function(
            "document.querySelector('#consoleHint').textContent.includes('Human disposition recorded: PASS')"
        )
        result["interactions"] = ["heat", "model fault", "retry", "HOLD", "review PASS"]

    page.close()
    unexpected_errors = [message for message in console_errors if "503 (Service Unavailable)" not in message]
    if unexpected_errors:
        raise AssertionError(f"browser console errors at {width}px: {unexpected_errors}")
    result["console_errors"] = unexpected_errors
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    args = parser.parse_args()
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            results = [
                verify_width(browser, args.url, 1440, 1000),
                verify_width(browser, args.url, 1024, 900),
                verify_width(browser, args.url, 390, 844),
            ]
        finally:
            browser.close()
    for result in results:
        print(result)


if __name__ == "__main__":
    main()
