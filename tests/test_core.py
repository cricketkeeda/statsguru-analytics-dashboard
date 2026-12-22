"""Unit tests for URL building, page parsing, cleaning and metrics.

Fixtures in tests/fixtures are small hand-written HTML pages that mimic the
shape of Statsguru tables. Values are illustrative; no real Statsguru pages
are stored in this repository.
"""

from pathlib import Path

import pandas as pd
import pytest

from metrics import batting_average, batting_average_by, economy, strike_rate
from scraper import (
    clean_dataframe,
    extract_results_table,
    is_allowed_url,
    page_url,
    parse_saved_pages,
)
from url_builder import build_statsguru_url

FIXTURES = Path(__file__).parent / "fixtures"


def minimal_cfg(**overrides):
    cfg = {
        "format_code": "1", "sort_code": "runs", "discipline_code": "batting", "view_code": "innings",
        "team_codes": [], "opp_codes": [], "host_codes": [], "continent_codes": [], "venue_codes": [],
        "result_codes": [], "innings_codes": [], "team_innings_codes": [], "dismissal_codes": [],
        "bowling_style_codes": [], "bat_hand": None, "bowl_hand": None, "bowl_type": None,
        "role_param": None, "milestone_param": None, "toss_code": None, "bat_field_code": None,
        "floodlit_code": None, "followon_code": None, "trophy_code": None,
        "bat_pos_min": 0, "bat_pos_max": 0, "bowl_pos_min": 0, "bowl_pos_max": 0,
        "qual1_field": None, "qual1_min": None, "qual1_max": None,
        "qual2_field": None, "qual2_min": None, "qual2_max": None,
        "start_dt": None, "end_dt": None,
    }
    cfg.update(overrides)
    return cfg


# --- URL building -----------------------------------------------------------
def test_basic_url():
    url = build_statsguru_url(minimal_cfg())
    assert url.startswith("https://stats.espncricinfo.com/ci/engine/stats/index.html?")
    for part in ["class=1", "type=batting", "view=innings", "orderby=runs", "size=200"]:
        assert part in url.split("?", 1)[1].split(";")


def test_multi_select_and_qualification():
    url = build_statsguru_url(minimal_cfg(team_codes=["1", "6"], qual1_field="runs", qual1_min=100))
    params = url.split("?", 1)[1].split(";")
    assert "team=1" in params and "team=6" in params
    assert "qualmin1=100" in params and "qualval1=runs" in params


def test_season_is_url_encoded():
    url = build_statsguru_url(minimal_cfg(seasons=["2024/25"]))
    assert "season=2024%2F25" in url


def test_ids_are_included_only_when_set():
    assert "ground=" not in build_statsguru_url(minimal_cfg(ground_id=None))
    assert "ground=10" in build_statsguru_url(minimal_cfg(ground_id="10"))


# --- URL helpers ------------------------------------------------------------
@pytest.mark.parametrize(
    "url, allowed",
    [
        ("https://stats.espncricinfo.com/ci/engine/stats/index.html?class=1", True),
        ("https://stats.cricinfo.com/ci/engine/stats/index.html?class=1", True),
        ("https://example.com/?class=1", False),
        ("file:///etc/passwd", False),
    ],
)
def test_is_allowed_url(url, allowed):
    assert is_allowed_url(url) is allowed


def test_page_url_replaces_existing_page():
    base = "https://stats.espncricinfo.com/ci/engine/stats/index.html?class=1;page=4;type=batting#gp"
    assert page_url(base, 2) == (
        "https://stats.espncricinfo.com/ci/engine/stats/index.html?class=1;type=batting;page=2"
    )


# --- Parsing & cleaning -----------------------------------------------------
def test_extract_picks_results_table():
    table = extract_results_table((FIXTURES / "batting_innings.html").read_text())
    assert "Player" in table.columns and len(table) == 4


def test_no_records_page_is_empty():
    assert extract_results_table((FIXTURES / "no_records.html").read_text()).empty


def test_clean_dataframe():
    raw = parse_saved_pages([(FIXTURES / "batting_innings.html").read_text()])
    df = clean_dataframe(raw)

    assert list(df.columns[:4]) == ["Player", "For", "Runs", "Not Out"]
    assert len(df) == 3, "DNB row should be dropped"
    lara = df[df["Player"] == "BC Lara"].iloc[0]
    assert lara["For"] == "WI" and lara["Runs"] == 400 and bool(lara["Not Out"])
    assert df["Opposition"].tolist() == ["Australia", "England", "England"]
    # Innings without balls-faced data must be kept (pre-1990s Tests).
    assert "DG Bradman" in df["Player"].tolist()
    assert pd.api.types.is_numeric_dtype(df["BF"])
    assert pd.api.types.is_datetime64_any_dtype(df["Start Date"])


# --- Metrics ----------------------------------------------------------------
def test_strike_rate_uses_totals_not_mean_of_rates():
    df = pd.DataFrame({"Runs": [10, 100], "BF": [5, 200]})
    # mean of per-innings SRs would be (200 + 50) / 2 = 125
    assert strike_rate(df) == pytest.approx(110 / 205 * 100, abs=0.01)


def test_batting_average_counts_not_outs():
    df = pd.DataFrame({"Runs": [50, 30, 20], "Not Out": [False, True, False]})
    assert batting_average(df) == 50.0  # 100 runs / 2 dismissals


def test_batting_average_career_view():
    df = pd.DataFrame({"Runs": [1000, 500], "Inns": [20, 15], "NO": [2, 3]})
    assert batting_average(df) == pytest.approx(1500 / 30, abs=0.01)


def test_batting_average_by_group():
    df = pd.DataFrame({
        "Opposition": ["A", "A", "B"], "Runs": [40, 60, 10], "Not Out": [True, False, False],
    })
    out = batting_average_by(df, "Opposition").set_index("Opposition")
    assert out.loc["A", "Average"] == 100.0 and out.loc["B", "Average"] == 10.0


def test_economy_handles_partial_overs():
    df = pd.DataFrame({"Runs": [30], "Overs": [7.3]})  # 45 balls
    assert economy(df) == pytest.approx(30 / 7.5, abs=0.01)
