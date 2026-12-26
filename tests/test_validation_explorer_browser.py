# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Open the validation explorer and check that it stays offline."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "examples" / "validation" / "explorer.html"


@pytest.fixture(scope="module")
def page():
    playwright_sync = pytest.importorskip("playwright.sync_api")
    if not HTML.is_file():
        pytest.fail("examples/validation/explorer.html is missing")
    manager = playwright_sync.sync_playwright().start()
    try:
        try:
            browser = manager.chromium.launch(channel="chrome", headless=True)
        except Exception:
            browser = manager.chromium.launch(headless=True)
    except Exception as exc:
        manager.stop()
        pytest.fail(f"could not start a headless browser: {exc}")
    tab = browser.new_page()
    requests = []
    errors = []
    tab.on("request", lambda req: requests.append(req.url))
    tab.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    tab.on("pageerror", lambda err: errors.append(str(err)))
    tab.goto(HTML.as_uri())
    tab.wait_for_function("window.__explorer && window.__explorer.ready", timeout=30000)
    yield tab, requests, errors
    browser.close()
    manager.stop()


def test_validation_explorer_has_no_network_and_no_console_errors(page):
    tab, requests, errors = page
    assert errors == []
    assert tab.evaluate("window.__explorerErrors") == []
    remote = [url for url in requests if url.startswith("http://") or url.startswith("https://")]
    assert remote == []
    text = HTML.read_text(encoding="utf-8")
    assert "http://" not in text
    assert "https://" not in text
    body = tab.locator("#app").inner_text()
    assert "Analysis, not financial advice." in body
    assert "Copyright 2026 Roy Woods" in body
    assert "Clock FX" in body or "clock" in body.lower()
    tab.locator("#tab-b").click()
    panel = tab.locator("#panel-b").inner_text()
    assert "0.56" in panel
    assert "gap=21" in panel
