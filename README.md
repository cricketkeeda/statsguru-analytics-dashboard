# 🏏 Statsguru Analytics Dashboard

[![CI](https://github.com/cricketkeeda/statsguru-analytics-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/cricketkeeda/statsguru-analytics-dashboard/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT (code only)](https://img.shields.io/badge/license-MIT%20(code%20only)-green)
![Non-commercial](https://img.shields.io/badge/use-non--commercial-orange)

A Streamlit workbench for **developers who love cricket and data**. Build ESPNcricinfo Statsguru queries
visually, turn the results into clean pandas DataFrames, prototype Plotly charts and export CSV/JSON for
your own notebooks, dashboards and models.

> [!IMPORTANT]
> **Unofficial, non-commercial fan project. No permission has been sought or granted.**
>
> - This project is **not affiliated with, endorsed by, or sponsored by** ESPNcricinfo, ESPN, Inc. or
>   The Walt Disney Company.
> - I have **not requested and have not received** permission from ESPNcricinfo (or ESPN / Disney) to
>   access, scrape, store or use Statsguru data.
> - It is built and shared for **personal, educational, non-commercial use only**. Do not use it, or any
>   data you obtain with it, for commercial purposes.
> - All Statsguru data remains the property of its owners. This repository contains **no** ESPNcricinfo
>   data, and you should not republish datasets you export.
>
> Please read [DISCLAIMER.md](DISCLAIMER.md) before using the app.

---

## Why this exists

Statsguru is the deepest public cricket stats engine around, but its query URLs are cryptic
(`class=1;type=batting;view=innings;qualmin1=100;qualval1=runs…`) and its results are HTML tables.
This project is a learning tool that:

1. **Explains Statsguru queries** by letting you build them with a form and see the exact URL.
2. **Parses result tables** into tidy, typed data (not-out flags, team codes, dates, numbers).
3. **Helps you explore and visualise** that data, then hands you reproducible Python code.

## Features

### 🎛️ Visual query builder
- Discipline (batting, bowling, fielding, all-round, team, partnerships, officials), format, view and
  sort. Sort options adapt to the discipline you choose.
- Filters for teams, opposition, host country, continent, home/away, result, margin, tournament,
  series type, toss, day/night, follow-on, innings number, batting hand, bowling style, dismissal,
  captain/keeper, debut/final match, age, batting/bowling position, seasons and date spans.
- Up to four server-side qualification thresholds (`qualval1`–`qualval4`).
- Direct targeting by ground, series, player and partner IDs (validated as numbers).
- Preset example queries, a live URL preview, **Open in Statsguru**, and a working **Reset All Filters**.

### 📥 Two ways to load data
| Mode | How it works | When to use |
|---|---|---|
| **Live fetch** *(default)* | Runs the query you built: a headless browser requests up to 10 pages with a 3-second pause between them, stops at the last page, and backs off on HTTP 403/429. You tick an acknowledgement once per session. | Normal use when running the app locally. |
| **Upload saved HTML** *(fallback)* | Open your query in your own browser, save each results page, upload the files. Parsing is local; the app makes **no** requests to ESPNcricinfo. | Public deployments with live fetch switched off, or if Statsguru refuses requests. |

The live fetcher does **not** disguise itself or try to evade bot detection, only talks to
`stats.espncricinfo.com`, and caches results for six hours so repeated runs don't repeat requests.

### 🧹 Cleaning
- Picks the results table out of the page and ignores "No records" pages.
- Splits `BC Lara (WI)` into `Player` and `For`; strips `v ` from `Opposition`.
- Adds a `Not Out` column from `400*`-style scores, so averages are computed correctly.
- Converts numeric columns (treating `-`, `DNB`, `absent` as missing), parses `Start Date`,
  and splits `Span` into `Span From` / `Span To`.
- Keeps innings with no balls-faced data (common before the 1990s) instead of silently dropping them.

### 📊 Dashboard and chart studio
- KPI cards that use cricket definitions: **batting average = runs ÷ dismissals**,
  **strike rate = total runs ÷ total balls × 100**, bowling average and economy for bowling views.
- Reference charts: top innings, runs vs balls faced, strike-rate distribution, runs by opposition,
  batting average by opposition, scoring timeline and dismissal breakdown.
- **Custom Chart Studio**: bar, scatter, line, pie, histogram, box, violin and treemap charts with
  binning, aggregation, sorting and Top-N, plus **copyable Python code that reproduces the chart**
  from the exported CSV.
- Sidebar filters, an interactive data table and CSV/JSON export.

## How it works

```mermaid
flowchart LR
    A[Query builder<br/>url_builder.py] -->|Statsguru URL| B{Load data}
    B -->|Live fetch, default| D[fetch_pages<br/>scraper.py]
    B -->|Fallback: save page<br/>in browser, upload| C[parse_saved_pages<br/>scraper.py]
    C --> E[clean_dataframe]
    D --> E
    E --> F[KPIs & charts<br/>charts.py + metrics.py]
    E --> G[CSV / JSON export]
```

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/cricketkeeda/statsguru-analytics-dashboard.git
cd statsguru-analytics-dashboard

python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
playwright install chromium        # only needed for the optional live fetch

streamlit run app.py
```

### Fetching data
1. Build a query in the builder (or pick a preset) and check the URL preview.
2. Choose how many pages to fetch (start with 1; each page is 200 rows).
3. Tick the acknowledgement and click **🚀 Fetch Live & Analyse**.

### Using saved pages (fallback)
1. Build a query and click **Open in Statsguru**.
2. In your browser, save the results page (Ctrl/Cmd + S → *Webpage, HTML only*). For more rows, use
   Statsguru's "Next" link and save each page.
3. In the app, choose **Upload saved Statsguru HTML**, select the files and click **Analyse**.

## Configuration

Set these environment variables to change the defaults:

| Variable | Default | Purpose |
|---|---|---|
| `STATSGURU_ALLOW_LIVE_FETCH` | `1` | Set to `0` on any public deployment so the app only parses uploads. |
| `STATSGURU_MAX_PAGES` | `10` | Hard cap on pages per live fetch (200 rows each). |
| `STATSGURU_REQUEST_DELAY` | `3` | Seconds between page requests. Please don't lower it. |
| `STATSGURU_CACHE_TTL` | `21600` | Seconds to cache live results. |

> [!WARNING]
> If you deploy this app publicly (e.g. Streamlit Community Cloud), set `STATSGURU_ALLOW_LIVE_FETCH=0`.
> Otherwise anyone could use your deployment to send automated traffic to ESPNcricinfo.

## Project structure

```
app.py              Streamlit entry point: layout, data loading, sidebar filters, export
url_builder.py      Query-builder UI and build_statsguru_url()
scraper.py          URL helpers, HTML parsing, optional live fetcher, clean_dataframe()
metrics.py          Cricket-correct aggregates (average, strike rate, economy)
charts.py           KPI cards, reference charts, custom chart studio
config.py           Settings, Statsguru parameter code maps, presets, CSS
tests/              Unit tests with small hand-written HTML fixtures (no real Statsguru data)
```

## Known limitations

- **Parameter codes are community-reverse-engineered.** Statsguru has no public API documentation.
  Some codes in `config.py` (for example certain trophy, dismissal, bowling-style and youth/women's
  format codes) have not been verified. If a filter returns unexpected results, compare the generated
  URL with one produced by Statsguru's own advanced-filter form, and please open an issue or PR.
- **The page layout can change at any time**, which may break parsing. Re-save a page and check the
  table headers if parsing fails.
- Grouped views (by year, ground, opposition) work in the table and Chart Studio, but most reference
  charts are designed for innings-level batting data.

## Development

```bash
pip install -r requirements-dev.txt
pytest -q          # tests use local fixtures only and never contact ESPNcricinfo
ruff check .
```

## Roadmap ideas

- Load query from a pasted Statsguru URL back into the builder form.
- Discipline-specific reference charts for bowling, partnerships and team views.
- Saved query library and shareable query links.
- Optional [Cricsheet](https://cricsheet.org/) data source (openly licensed ball-by-ball data;
  check its current licence) for analyses that need data you can redistribute.

## Contributing

Issues and pull requests are welcome, especially verified Statsguru parameter codes, parsing fixes and
new chart ideas. See [CONTRIBUTING.md](CONTRIBUTING.md). Please don't commit any data fetched from
ESPNcricinfo.

## Licence

The **source code** is released under the [MIT License](LICENSE.txt). The licence covers the code in
this repository only. It grants no rights to ESPNcricinfo data, trademarks or content. "ESPNcricinfo"
and "Statsguru" are trademarks of their respective owners and are used here only to describe
compatibility. See [DISCLAIMER.md](DISCLAIMER.md).
