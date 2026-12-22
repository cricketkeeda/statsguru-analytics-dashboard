"""Fetching, parsing and cleaning of Statsguru results tables.

Everything in this module is free of Streamlit calls so it can be unit-tested
and reused from notebooks or scripts. Caching and progress UI live in app.py.

Responsible-use notes
---------------------
* ESPNcricinfo's terms restrict automated access. This project has NOT asked
  for or received permission to access their data. See DISCLAIMER.md.
* The live fetcher identifies itself as an automated browser (no stealth or
  bot-detection evasion), waits between requests, caps the number of pages and
  only talks to Statsguru hosts.
* Live fetch is the default. Uploading pages saved from your own browser is
  the fallback when live fetching is disabled or refused.
"""

from __future__ import annotations

import re
import time
from io import StringIO
from typing import Callable, Iterable
from urllib.parse import urlsplit

import pandas as pd

from config import ALLOWED_HOSTS, MAX_PAGES, REQUEST_DELAY_SECONDS, ROWS_PER_PAGE

# Columns that identify a Statsguru *results* table (as opposed to the
# navigation / filter-summary tables on the same page).
RESULT_TABLE_MARKERS = (
    "Player", "Partners", "Official", "Team", "Grouping", "Year", "Season",
    "Decade", "Ground", "Opposition", "Bowling style", "Dismissal",
)

# Text columns that must never be coerced to numbers.
TEXT_COLUMNS = {
    "Player", "For", "Team", "Opposition", "Ground", "Start Date", "Span",
    "Grouping", "Partners", "Official", "BBI", "BBM", "Dismissal", "Result",
    "Margin", "Toss", "Bat", "Year", "Season", "Decade", "Bowling style",
}

# Cell values Statsguru uses for "nothing to report" (did not bat, absent...).
PLACEHOLDER_VALUES = {"-", "", "DNB", "TDNB", "absent", "sub", "nan"}

NO_RECORDS_PATTERN = re.compile(r"no records available", re.IGNORECASE)


class StatsguruFetchError(RuntimeError):
    """Raised when a page could not be fetched or parsed."""


# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------
def is_allowed_url(url: str) -> bool:
    parts = urlsplit(url.strip())
    return parts.scheme in {"http", "https"} and parts.hostname in ALLOWED_HOSTS


def page_url(base_url: str, page: int) -> str:
    """Return base_url for a given page, replacing any existing page= param."""
    url = base_url.split("#", 1)[0].rstrip(";&")
    url = re.sub(r"[;&]page=\d+", "", url)
    sep = ";" if "?" in url else "?"
    return f"{url}{sep}page={page}"


# ---------------------------------------------------------------------------
# HTML parsing
# ---------------------------------------------------------------------------
def extract_results_table(html: str) -> pd.DataFrame:
    """Pick the main results table out of a Statsguru HTML page.

    Returns an empty DataFrame when the page reports no records.
    """
    try:
        tables = pd.read_html(StringIO(html))
    except ValueError:  # no <table> elements at all
        return pd.DataFrame()

    candidates = []
    for table in tables:
        cols = [str(c) for c in table.columns]
        if not any(marker in cols for marker in RESULT_TABLE_MARKERS) or table.empty:
            continue
        # Statsguru renders "No records available to match this query" as a
        # one-row table with the same headers. Treat it as empty.
        first_cell = str(table.iloc[0, 0])
        if len(table) == 1 and NO_RECORDS_PATTERN.search(first_cell):
            continue
        candidates.append(table)

    if not candidates:
        return pd.DataFrame()
    return max(candidates, key=len)


def parse_saved_pages(html_pages: Iterable[str]) -> pd.DataFrame:
    """Parse one or more Statsguru pages the user saved from their own browser."""
    frames = [extract_results_table(html) for html in html_pages]
    frames = [f for f in frames if not f.empty]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


# ---------------------------------------------------------------------------
# Live fetching (optional, local use only)
# ---------------------------------------------------------------------------
def fetch_pages(
    base_url: str,
    pages: int,
    on_progress: Callable[[int, int], None] | None = None,
    delay_seconds: float = REQUEST_DELAY_SECONDS,
) -> tuple[pd.DataFrame, list[str]]:
    """Fetch up to `pages` result pages for a Statsguru query.

    Returns (data, messages). Stops early at the last page of results.
    """
    if not is_allowed_url(base_url):
        raise StatsguruFetchError(
            "Only Statsguru URLs (stats.espncricinfo.com) can be fetched."
        )

    pages = max(1, min(int(pages), MAX_PAGES))
    messages: list[str] = []
    frames: list[pd.DataFrame] = []

    # Imported lazily so the rest of the app (and the tests) work without
    # Playwright browsers installed.
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            try:
                for i in range(1, pages + 1):
                    target = page_url(base_url, i)
                    response = page.goto(target, wait_until="domcontentloaded", timeout=30_000)
                    status = response.status if response else None
                    if status in {403, 429}:
                        messages.append(
                            f"Statsguru refused the request (HTTP {status}) on page {i}. "
                            "Stopping. Please don't retry repeatedly; use the "
                            "'Upload saved HTML' option instead."
                        )
                        break

                    table = extract_results_table(page.content())
                    if table.empty:
                        if i == 1:
                            messages.append("No matching records found for this query.")
                        break

                    frames.append(table)
                    if on_progress:
                        on_progress(i, pages)

                    if len(table) < ROWS_PER_PAGE:
                        break  # last page reached
                    if i < pages:
                        time.sleep(delay_seconds)
                else:
                    if pages == MAX_PAGES:
                        messages.append(
                            f"Stopped at the {MAX_PAGES}-page limit. Narrow the query "
                            "with server-side filters to get the rows you need."
                        )
            finally:
                browser.close()
    except PlaywrightError as exc:
        raise StatsguruFetchError(
            f"Browser automation failed: {exc}. Did you run 'playwright install chromium'?"
        ) from exc

    data = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return data, messages


# ---------------------------------------------------------------------------
# Cleaning
# ---------------------------------------------------------------------------
def _to_number(series: pd.Series) -> pd.Series:
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace("*", "", regex=False)
        .str.replace("+", "", regex=False)
        .str.replace(",", "", regex=False)
        .replace({v: None for v in PLACEHOLDER_VALUES})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def clean_dataframe(raw_df: pd.DataFrame | None) -> pd.DataFrame:
    """Normalise a raw Statsguru table into analysis-ready columns.

    * drops spacer columns
    * splits "L Hutton (ENG)" into Player="L Hutton" and For="ENG"
    * strips the "v " prefix from Opposition
    * adds a boolean `Not Out` column from the "*" marker on Runs (innings views)
    * converts numeric-looking columns to numbers
    * parses Start Date and splits Span into Span From / Span To
    """
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [" ".join(str(x) for x in col if "Unnamed" not in str(x)).strip()
                      for col in df.columns]
    df.columns = df.columns.astype(str).str.strip()
    df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed:") or c == ""],
                 errors="ignore")

    if "Player" in df.columns:
        player = df["Player"].astype(str)
        team = player.str.extract(r"\(([^()]+)\)\s*$")[0]
        df["Player"] = player.str.replace(r"\s*\([^()]+\)\s*$", "", regex=True).str.strip()
        if "For" not in df.columns:
            df.insert(df.columns.get_loc("Player") + 1, "For", team.fillna("Unknown"))

    if "Opposition" in df.columns:
        df["Opposition"] = df["Opposition"].astype(str).str.replace(r"^v\s+", "", regex=True)

    # Not-out flag must be captured before Runs becomes numeric. Only meaningful
    # for innings-by-innings batting lists (career tables have a NO column).
    if "Runs" in df.columns and "NO" not in df.columns:
        runs_text = df["Runs"].astype(str).str.strip()
        if runs_text.str.endswith("*").any():
            df.insert(df.columns.get_loc("Runs") + 1, "Not Out", runs_text.str.endswith("*"))

    for col in df.columns:
        # pandas >= 3 uses a dedicated string dtype, so check "not numeric"
        # rather than "is object".
        if col in TEXT_COLUMNS or col == "Not Out" or pd.api.types.is_numeric_dtype(df[col]) \
                or pd.api.types.is_bool_dtype(df[col]) or pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        numeric = _to_number(df[col])
        non_blank = df[col].notna() & ~df[col].astype(str).str.strip().isin(PLACEHOLDER_VALUES)
        # Convert when the column is overwhelmingly numeric.
        if non_blank.any() and numeric[non_blank].notna().mean() >= 0.8:
            df[col] = numeric

    if "Start Date" in df.columns:
        df["Start Date"] = pd.to_datetime(df["Start Date"], errors="coerce", format="mixed")

    if "Span" in df.columns:
        span = df["Span"].astype(str).str.extract(r"(\d{4})\s*-\s*(\d{4})")
        df.insert(df.columns.get_loc("Span") + 1, "Span From", pd.to_numeric(span[0], errors="coerce"))
        df.insert(df.columns.get_loc("Span From") + 1, "Span To", pd.to_numeric(span[1], errors="coerce"))

    df = df.dropna(how="all")

    # In innings lists, rows with no runs are DNB / absent entries. Drop them,
    # but keep innings with missing balls-faced data (common before the 1990s).
    if "Runs" in df.columns and pd.api.types.is_numeric_dtype(df["Runs"]):
        df = df[df["Runs"].notna()]

    return df.reset_index(drop=True)
