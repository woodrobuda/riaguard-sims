# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Open the self-contained explorer and check that it stays offline."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "examples" / "study" / "explorer.html"


@pytest.fixture(scope="module")
def page():
    playwright_sync = pytest.importorskip("playwright.sync_api")
    if not HTML.is_file():
        pytest.fail("examples/study/explorer.html is missing")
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
    tab.wait_for_function("window.__explorer && window.__explorer.payload", timeout=30000)
    yield tab, requests, errors
    browser.close()
    manager.stop()


def test_explorer_has_no_network_and_no_console_errors(page):
    tab, requests, errors = page
    assert errors == []
    assert tab.evaluate("window.__explorerErrors") == []
    remote = [url for url in requests if url.startswith("http://") or url.startswith("https://")]
    assert remote == []
    text = HTML.read_text(encoding="utf-8")
    assert "http://" not in text
    assert "https://" not in text


def test_default_view_is_where_the_rule_hurt(page):
    tab, _requests, _errors = page
    assert tab.locator("#mode").input_value() == "hurt"
    visible = tab.evaluate("window.__explorer.visibleIds")
    hurt_ids = tab.evaluate(
        """(() => {
          const payload = window.__explorer.payload;
          const rule = payload.default_rule;
          return payload.rules[rule].business.summaries.filter(row => row.hurt).map(row => row.id);
        })()"""
    )
    assert sorted(visible) == sorted(hurt_ids)
    if hurt_ids:
        assert tab.locator("#detail").is_visible()
        body = tab.locator("#alerts").inner_text()
        assert "score=" in body or "No direction-change" in body


def test_rule_table_lists_every_rule_and_switches(page):
    tab, _requests, _errors = page
    table = tab.locator("#compare").inner_text()
    for rule_id in ("fixed_share_on_direction", "gradual_steps", "vol_scaled", "timed_reentry", "severity_gate"):
        assert rule_id in table
    tab.locator("#rule-pick").select_option("vol_scaled")
    stamp = tab.locator("#stamp").inner_text()
    assert "vol_scaled" in stamp
    assert tab.locator("#mode").input_value() == "hurt"
    visible = tab.evaluate("window.__explorer.visibleIds")
    hurt_ids = tab.evaluate(
        """(() => {
          const payload = window.__explorer.payload;
          return payload.rules.vol_scaled.business.summaries.filter(row => row.hurt).map(row => row.id);
        })()"""
    )
    assert sorted(visible) == sorted(hurt_ids)
