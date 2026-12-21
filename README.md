🏏 Statsguru Live Analytics & Developer Studio

An independent, interactive Streamlit web application and developer workbench for building exact ESPNcricinfo Statsguru queries, extracting clean cricket datasets, prototyping visualizations, and exporting CSV/JSON data for downstream analytics.
⚠️ Non-Affiliation Notice: This project is an independent, unofficial open-source developer utility. It is not affiliated with, endorsed by, sponsored by, or developed in association with ESPNcricinfo, ESPN Enterprises, Inc., or any official cricket governing body. See the Legal Disclaimer & Licensing section below before use.

✨ Key Features


1. 🎛️ Full-Parity Visual Statsguru Query Builder

Construct complex Statsguru URLs visually without manually memorizing query parameters—or paste any existing Statsguru URL directly:
• Core Query Structure: Configure Discipline (batting, bowling, fielding, allround, team, fow, umpire), Match Format (Tests, ODIs, T20Is, Women's, Youth, Twenty20), View Grouping (innings, default career, match, series, ground, host, opposition, year, season, decade, batting_position, bowling_style, dismissal, results), and Sort Order (with reverse toggle).
• Full Filter Matrix:
	• Teams & Venues: Multi-select primary teams, oppositions, host countries, continents, Home/Away/Neutral venues, and AND/OR wrapper logic (wrappertype).
	• Match & Series Context: Filter by match result, result margin (runs/wickets), tournament/trophy (World Cups, Ashes, BGT, WTC), series type (bilateral vs. tournaments), toss outcome, bat/field first, day/floodlit, follow-on status, scheduled match days, and historical balls-per-over rules.
	• Player & Role Attributes: Filter by batting hand, granular bowling styles (17 pace/spin variations), dismissal modes, captain/keeper roles, career milestones (debut/last match), player age ranges, and batting/bowling position intervals.
	• Server-Side Qualification Thresholds: Pre-filter results on Statsguru using up to 4 simultaneous qualification metrics (qualval1–qualval4), calendar date spans, or cricket seasons (2024/25, etc.).
	• Direct ID Targeting: Query specific Ground IDs (ground=), Series IDs (series=), Player IDs (player_involve=), or Partnership wickets/partners (fow_wicket=, partner=).
• One-Click Presets & Quick-Start Guide: Includes built-in preset query templates (e.g., Test Double Centuries, Explosive T20I Knocks, Away Test 5-Wicket Hauls), a live URL preview box, a beginner's guide, and a Reset All Filters button.

2. ⚡ Automated Off-Screen Data Extraction & Cleaning

• Playwright Scraper (scraper.py): Uses off-screen Chromium automation with custom cricket-themed loading animations and progress tracking to extract paginated Statsguru tables cleanly.
• Adaptive Data Sanitization: Automatically detects table schemas across batting, bowling, fielding, partnership, and summary views; strips spacer columns; parses not-out scores (183* → 183); extracts the player's team code from parentheses into a dedicated For column right after Player; and cleans opposition names.

3. 🎨 Developer Custom Chart Studio + 7 Reference Visuals

• Custom Chart Studio (Dev Sandbox): Choose from Bar, Scatter, Line, Pie/Donut, Histogram, Box, Violin, or Treemap charts; map any columns from your fetched dataset; apply numeric binning (e.g., grouping BF into intervals of 50) and aggregations (Sum, Mean, Median, Count, Unique Count, Max, Min); sort ascending/descending; and copy auto-generated Plotly Python code for your own apps.
• 7 Built-In Reference Analytics:
	1. Top Innings: Horizontal bar chart of the top 20 highest individual scores.
	2. Runs vs. BF: Multi-dimensional scatter plot comparing scoring volume against balls faced (colored by strike rate).
	3. SR Distribution: Histogram showing strike rate frequency across innings.
	4. Runs by Opponent: Total runs accumulated against each team.
	5. Average Runs by Opponent: Mean runs per innings against each opponent.
	6. Runs Over Time: Timeline scatter plot of scoring output by match date.
	7. Dismissal Analysis: Donut chart breaking down dismissal modes.

4. 🎛️ Live Sidebar Filters & CSV/JSON Export

• Real-Time Client-Side Slicing: Filter loaded datasets dynamically by Player Name, Minimum Runs, Minimum Strike Rate, Minimum Wickets, and Opposition.
• Developer Data Explorer: Inspect cleaned records in an interactive table and export filtered datasets as CSV or JSON in one click.

📁 Project Architecture

Show Code
Download diagram SVG

🛠️ Setup & Installation


1. Create and Activate a Virtual Environment (Recommended)

Windows (PowerShell):
powershell
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:
bash
```
python3 -m venv .venv
source .venv/bin/activate
```

2. Install Dependencies & Playwright Browser

Install the required Python packages and ensure Chromium is installed for Playwright:
bash
```
pip install -r requirements.txt
playwright install chromium
```

3. Run the Application Locally

Start the Streamlit server:
bash
```
streamlit run app.py
```

⚖️ License & Legal Disclaimer


Software License (MIT)

This repository's source code is licensed under the MIT License. You are free to use, modify, and distribute the application code in accordance with the terms of the LICENSE file in this repository.
Note on Data vs. Code: The MIT License applies strictly to the Python source code in this repository and does not grant any rights, ownership, or license over third-party statistical data retrieved while using the software.

Non-Affiliation & Trademark Disclaimer

• Independent Project: Statsguru Live Analytics is an independent, community-developed open-source tool created strictly for educational, research, and personal data-visualization purposes. It is not affiliated with, authorized, maintained, endorsed, or sponsored by ESPNcricinfo, ESPN Enterprises, Inc., The Walt Disney Company, or any official cricket board or governing body.
• Trademarks: "ESPNcricinfo" and "Statsguru" are registered trademarks of their respective owners. Any mention of these names in the codebase, UI, or documentation is strictly for nominative identification purposes to indicate URL query compatibility.
• User Responsibility & Terms of Use: This tool does not host, cache centrally, or redistribute proprietary databases. It acts solely as a client-side URL builder and local browser parser executed on the end user's machine. Users are solely responsible for ensuring that their request rates, scraping behavior, and downstream usage of exported data comply with ESPNcricinfo's Terms of Use, robots.txt guidelines, and applicable local laws.
• No Warranty: This software is provided "AS IS", without warranty of any kind, express or implied. The author(s) assume no liability for any misuse, IP rate-limiting, service disruption, or legal claims arising from the use of this software.