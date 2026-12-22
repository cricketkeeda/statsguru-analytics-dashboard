"""Tests for the live-fetch loop using a fake Playwright (no network access)."""

import sys
import types

import pytest

import scraper

HEADERS = ["Player", "Runs", "BF", "SR", "Inns", "Opposition", "Start Date"]


def make_page(rows: int) -> str:
    head = "".join(f"<th>{h}</th>" for h in HEADERS)
    body = "".join(
        f"<tr><td>P{i} (ENG)</td><td>{i}</td><td>{i + 1}</td><td>50</td><td>1</td>"
        f"<td>v India</td><td>1 Jan 2020</td></tr>"
        for i in range(rows)
    )
    return f'<table class="engineTable"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


class FakeResponse:
    def __init__(self, status):
        self.status = status


class FakePage:
    def __init__(self, pages, statuses, visited):
        self.pages, self.statuses, self.visited = pages, statuses, visited
        self.current = None

    def goto(self, url, **_):
        self.visited.append(url)
        n = int(url.rsplit("page=", 1)[1])
        self.current = self.pages.get(n, make_page(0))
        return FakeResponse(self.statuses.get(n, 200))

    def content(self):
        return self.current


def install_fake_playwright(monkeypatch, pages, statuses=None):
    visited, launches = [], []

    class Browser:
        def new_page(self):
            return FakePage(pages, statuses or {}, visited)

        def close(self):
            pass

    class Chromium:
        def launch(self, **kwargs):
            launches.append(kwargs)
            return Browser()

    class Manager:
        def __enter__(self):
            return types.SimpleNamespace(chromium=Chromium())

        def __exit__(self, *exc):
            return False

    fake = types.ModuleType("playwright.sync_api")
    fake.sync_playwright = Manager
    fake.Error = RuntimeError
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake)
    monkeypatch.setattr(scraper.time, "sleep", lambda s: None)
    return visited, launches


URL = "https://stats.espncricinfo.com/ci/engine/stats/index.html?class=1;type=batting;size=200"


def test_stops_after_last_partial_page(monkeypatch):
    visited, launches = install_fake_playwright(monkeypatch, {1: make_page(200), 2: make_page(37)})
    data, messages = scraper.fetch_pages(URL, pages=5)
    assert len(data) == 237
    assert len(visited) == 2, "should not request page 3 after a partial page"
    assert launches == [{"headless": True}], "no stealth / anti-detection flags"
    assert messages == []


def test_page_count_is_capped(monkeypatch):
    visited, _ = install_fake_playwright(monkeypatch, {i: make_page(200) for i in range(1, 100)})
    _, messages = scraper.fetch_pages(URL, pages=999)
    assert len(visited) == scraper.MAX_PAGES
    assert any("limit" in m for m in messages)


def test_stops_politely_when_refused(monkeypatch):
    visited, _ = install_fake_playwright(monkeypatch, {1: make_page(200)}, statuses={2: 429})
    data, messages = scraper.fetch_pages(URL, pages=5)
    assert len(data) == 200 and len(visited) == 2
    assert any("429" in m for m in messages)


def test_rejects_non_statsguru_hosts(monkeypatch):
    install_fake_playwright(monkeypatch, {})
    with pytest.raises(scraper.StatsguruFetchError):
        scraper.fetch_pages("https://example.com/?class=1", pages=1)
