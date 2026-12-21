import time
import pandas as pd
import streamlit as st
from io import StringIO
from playwright.sync_api import sync_playwright

@st.cache_data(show_spinner=False)
def fetch_data(base_url, pages):
    dfs = []
    progress = st.progress(0)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome",
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--window-position=-2400,-2400",
                "--window-size=1280,800"
            ]
        )
        context = browser.new_context()
        page = context.new_page()

        for i in range(1, pages + 1):
            try:
                page_url = f"{base_url};page={i}"
                page.goto(page_url, wait_until="domcontentloaded", timeout=30000)

                page.wait_for_selector("table.engineTable", timeout=20000)
                time.sleep(1.5)

                html = page.content()
                tables = pd.read_html(StringIO(html))

                # Statsguru results tables always contain 'Span' or 'Start Date' or 'Player' or 'Team'
                results_candidates = [
                    t for t in tables
                    if any(col in t.columns for col in [
                        "Player", "Partners", "Official", "Team", "Grouping",
                        "Year", "Season", "Decade", "Ground", "Opposition",
                        "Bowling style", "Dismissal"
                    ])
                    and len(t) > 0
                ]

                if not results_candidates:
                    if i == 1:
                        st.warning("No matching records found on Statsguru for these filters.")
                    break

                stats_table = max(results_candidates, key=len)
                dfs.append(stats_table)

            except Exception as e:
                st.warning(f"Stopped at page {i}: {e}")
                break

            progress.progress(i / pages)
            time.sleep(0.5)

        browser.close()

    if not dfs:
        return pd.DataFrame()

    return pd.concat(dfs, ignore_index=True)

def clean_dataframe(raw_df):
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()
    df.columns = df.columns.astype(str).str.strip()

    # Drop empty Statsguru spacer columns
    unnamed_cols = [c for c in df.columns if c.startswith("Unnamed:")]
    df = df.drop(columns=unnamed_cols, errors="ignore")

    # Extract 'For' team from Player column e.g. 'L Hutton (ENG)' -> 'ENG'
    if "Player" in df.columns:
        extracted_team = df["Player"].astype(str).str.extract(r"\(([^()]+)\)\s*$")[0]
        # Clean player name by removing the trailing '(TEAM)' suffix
        df["Player"] = df["Player"].astype(str).str.replace(r"\s*\([^()]+\)\s*$", "", regex=True).str.strip()

        # Insert 'For' immediately after 'Player'
        player_idx = df.columns.get_loc("Player") + 1
        df.insert(player_idx, "For", extracted_team.fillna("Unknown"))

    if "Opposition" in df.columns:
        df["Opposition"] = df["Opposition"].astype(str).str.replace(r"^v\s+", "", regex=True)

    # Convert common numeric cricket columns if present
    numeric_candidates = [
        "Mat", "Inns", "NO", "Runs", "BF", "SR", "4s", "6s", "Ave", "100", "50", "0",
        "Overs", "Mdns", "Wkts", "Econ", "4", "5", "10", "Ct", "St", "Dis", "Mins"
    ]
    for col in numeric_candidates:
        if col in df.columns:
            cleaned_series = df[col].astype(str).str.replace("*", "", regex=False)
            df[col] = pd.to_numeric(cleaned_series, errors="coerce")

    df = df.dropna(how="all")

    if all(c in df.columns for c in ["Runs", "BF", "SR"]):
        df = df.dropna(subset=["Runs", "BF", "SR"])

    return df
