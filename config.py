import os
from datetime import date

# ---------------------------------------------------------------------------
# Data-source & politeness settings
# ---------------------------------------------------------------------------
# Hosts the app is allowed to fetch from. Anything else is rejected so the app
# can never be used as a generic scraper/proxy for arbitrary sites.
STATSGURU_BASE = "https://stats.espncricinfo.com/ci/engine/stats/index.html"
ALLOWED_HOSTS = {"stats.espncricinfo.com", "stats.cricinfo.com"}

# Rows Statsguru returns per page when size=200 is requested.
ROWS_PER_PAGE = 200

# Hard cap on pages per fetch (200 rows each). Keep this low to avoid placing
# load on a third-party service. Override with STATSGURU_MAX_PAGES if needed.
MAX_PAGES = int(os.getenv("STATSGURU_MAX_PAGES", "10"))

# Seconds to wait between page requests. Do not lower this aggressively.
REQUEST_DELAY_SECONDS = float(os.getenv("STATSGURU_REQUEST_DELAY", "3"))

# Cache fetched results so repeated runs of the same query don't re-request.
CACHE_TTL_SECONDS = int(os.getenv("STATSGURU_CACHE_TTL", str(6 * 60 * 60)))

# Set STATSGURU_ALLOW_LIVE_FETCH=0 when deploying publicly (e.g. Streamlit
# Community Cloud) so the hosted app only parses HTML files users upload.
ALLOW_LIVE_FETCH = os.getenv("STATSGURU_ALLOW_LIVE_FETCH", "1") not in {"0", "false", "False"}

CUSTOM_CSS = """
<style>
    /* Import clean modern font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Hide default Streamlit top header bar & hamburger menu clutter */
    header[data-testid="stHeader"] {
        background: transparent;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Broadcast Hero Header */
    .hero-banner {
        background: linear-gradient(135deg, #09203F 0%, #0F4C75 60%, #008060 100%);
        padding: 28px 32px;
        border-radius: 16px;
        margin-bottom: 24px;
        color: white;
        box-shadow: 0 10px 25px -5px rgba(15, 76, 117, 0.25);
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    .hero-badge {
        display: inline-block;
        background: rgba(255, 255, 255, 0.15);
        backdrop-filter: blur(6px);
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.8px;
        text-transform: uppercase;
        margin-bottom: 10px;
        color: #A7F3D0;
    }
    .hero-banner h1 {
        color: #FFFFFF;
        font-size: 32px;
        font-weight: 800;
        margin: 0 0 8px 0;
    }
    .hero-banner p {
        color: #E2E8F0;
        font-size: 15px;
        margin: 0;
        max-width: 850px;
        line-height: 1.5;
    }

    /* Custom KPI Cards */
    .kpi-card {
        background: #FFFFFF;
        padding: 20px 24px;
        border-radius: 14px;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #008060;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.06);
    }
    .kpi-card.navy { border-top-color: #0F4C75; }
    .kpi-card.gold { border-top-color: #D97706; }
    .kpi-card.purple { border-top-color: #6366F1; }

    .kpi-label {
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        color: #64748B;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 30px;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.1;
    }
    .kpi-sub {
        font-size: 12px;
        color: #94A3B8;
        margin-top: 6px;
    }

    /* Style Tabs to look like modern pill switchers */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #E2E8F0;
        padding: 6px;
        border-radius: 12px;
        flex-wrap: wrap;
    }
    .stTabs [data-baseweb="tab"] {
        height: 38px;
        border-radius: 8px;
        padding: 0 14px;
        font-weight: 600;
        color: #475569;
        background-color: transparent;
        border: none;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #0F4C75 !important;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
    }

    /* Custom Footer */
    .main-footer {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        padding: 16px;
        border-radius: 12px;
        margin-top: 40px;
        text-align: center;
        color: #64748B;
        font-size: 13px;
    }

    /* Cricket Loading Animation */
    .cricket-loader-card {
        background: linear-gradient(135deg, #FFFFFF 0%, #F8FAFC 100%);
        border: 1px solid #E2E8F0;
        border-left: 5px solid #008060;
        border-radius: 14px;
        padding: 24px 28px;
        margin: 16px 0;
        display: flex;
        align-items: center;
        gap: 24px;
        box-shadow: 0 6px 18px rgba(15, 76, 117, 0.06);
    }

    .pitch-stage {
        position: relative;
        width: 72px;
        height: 64px;
        flex-shrink: 0;
        border-bottom: 3px solid #16A34A;
        display: flex;
        align-items: flex-end;
        justify-content: space-between;
        padding: 0 8px;
    }

    /* Cricket Ball */
    .cricket-ball {
        width: 20px;
        height: 20px;
        background: radial-gradient(circle at 30% 30%, #EF4444, #991B1B);
        border-radius: 50%;
        position: relative;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        animation: ballBounce 0.85s infinite cubic-bezier(0.45, 0.05, 0.55, 0.95);
    }
    .cricket-ball::after {
        content: "";
        position: absolute;
        top: 2px;
        left: 8px;
        width: 2px;
        height: 16px;
        border-left: 1.5px dashed #FECACA;
        transform: rotate(15deg);
    }

    /* Wickets / Stumps */
    .wickets {
        display: flex;
        gap: 3px;
        align-items: flex-end;
    }
    .stump {
        width: 3px;
        height: 28px;
        background: #D97706;
        border-radius: 2px 2px 0 0;
    }
    .bail-pop {
        animation: bailFly 0.85s infinite ease-out;
    }

    @keyframes ballBounce {
        0%   { transform: translate(0, -34px) rotate(0deg); }
        45%  { transform: translate(18px, 0px) rotate(180deg); }
        100% { transform: translate(34px, -22px) rotate(360deg); }
    }

    @keyframes bailFly {
        0%, 80% { transform: translateY(0) rotate(0deg); }
        90%     { transform: translateY(-6px) rotate(12deg); }
        100%    { transform: translateY(0) rotate(0deg); }
    }

    .loader-title {
        font-size: 16px;
        font-weight: 700;
        color: #0F172A;
        margin: 0 0 4px 0;
    }
    .loader-sub {
        font-size: 13px;
        color: #64748B;
        margin: 0;
    }
</style>
"""

PALETTE = ["#008060", "#0F4C75", "#D97706", "#6366F1", "#EC4899", "#14B8A6"]

DEFAULT_URL = (
    f"{STATSGURU_BASE}?"
    "class=1;filter=advanced;orderby=balls_faced;size=200;template=results;type=batting;view=innings"
)

# 1. STATSGURU DISCIPLINE & VIEW MAPS
DISCIPLINE_MAP = {
    "Batting": "batting",
    "Bowling": "bowling",
    "Fielding": "fielding",
    "All-Round": "allround",
    "Team": "team",
    "Partnership": "fow",
    "Match Officials": "umpire"
}

VIEW_MAP = {
    "Innings by Innings list": "innings",
    "Overall Summary (Career Totals)": "default",
    "Match Totals": "match",
    "Series Averages": "series",
    "Ground Averages": "ground",
    "By Host Country": "host",
    "By Opposition Team": "opposition",
    "By Calendar Year": "year",
    "By Season": "season",
    "By Decade": "decade",
    "By Batting Position": "batting_position",
    "By Bowling Style": "bowling_style",
    "By Dismissal Type": "dismissal",
    "By Match Innings": "innings_number",
    "Match Results": "results",
    "Cumulative Averages": "cumulative",
    "Reverse Cumulative": "reverse_cumulative"
}

FORMAT_MAP = {
    "Tests": "1",
    "ODIs": "2",
    "T20Is": "3",
    "All Test/ODI/T20I": "11",
    "Twenty20": "6",
    "Women's ODIs": "9",
    "Women's T20Is": "10",
    "Women's Tests": "8",
    "Women's T20": "23",
    "Youth Tests": "20",
    "Youth ODIs": "21",
    "Youth T20Is": "22"
}

TEAM_MAP = {
    "England": "1",
    "Australia": "2",
    "South Africa": "3",
    "West Indies": "4",
    "New Zealand": "5",
    "India": "6",
    "Pakistan": "7",
    "Sri Lanka": "8",
    "Zimbabwe": "9",
    "United States of America": "11",
    "Netherlands": "15",
    "Canada": "17",
    "Hong Kong": "19",
    "Papua New Guinea": "20",
    "Bangladesh": "25",
    "Kenya": "26",
    "United Arab Emirates": "27",
    "Namibia": "28",
    "Ireland": "29",
    "Scotland": "30",
    "Nepal": "33",
    "Oman": "37",
    "Afghanistan": "40",
    "ICC World XI": "140",
    "Asia XI": "106",
    "Africa XI": "4058"
}

HOST_COUNTRY_MAP = {
    "England": "1",
    "Australia": "2",
    "South Africa": "3",
    "West Indies": "4",
    "New Zealand": "5",
    "India": "6",
    "Pakistan": "7",
    "Sri Lanka": "8",
    "Zimbabwe": "9",
    "U.S.A.": "11",
    "Netherlands": "15",
    "Canada": "17",
    "Hong Kong": "19",
    "Bangladesh": "25",
    "Kenya": "26",
    "U.A.E.": "27",
    "Namibia": "28",
    "Ireland": "29",
    "Scotland": "30",
    "Nepal": "33",
    "Oman": "37"
}

VENUE_CATEGORY_MAP = {
    "Home": "1",
    "Away": "2",
    "Neutral": "3"
}

RESULT_CATEGORY_MAP = {
    "Won": "1",
    "Lost": "2",
    "Tied": "3",
    "Drawn": "4",
    "No Result": "5"
}

INNINGS_MAP = {
    "1st Innings": "1",
    "2nd Innings": "2",
    "3rd Innings": "3",
    "4th Innings": "4"
}

TEAM_INNINGS_MAP = {"1st Team Innings": "1", "2nd Team Innings": "2", "3rd Team Innings": "3", "4th Team Innings": "4"}

BATTING_POS_MAP = {
    "Openers (1-2)": (1, 2),
    "Top Order (1-3)": (1, 3),
    "Middle Order (4-7)": (4, 7),
    "Lower Order (8-11)": (8, 11)
}

DISMISSAL_MAP = {
    "Caught": "1",
    "Bowled": "2",
    "LBW": "3",
    "Run Out": "4",
    "Stumped": "5",
    "Hit Wicket": "6",
    "Handled Ball / Obstructing": "7",
    "Retired Hurt / Out": "10",
    "Not Out": "11"
}

BATTING_HAND_MAP = {
    "All Batters": None,
    "Right-Handed Batters": "1",
    "Left-Handed Batters": "2"
}

BOWLING_HAND_MAP = {"All Bowlers": None, "Right-Arm Bowlers": "1", "Left-Arm Bowlers": "2"}
BOWLING_PACE_SPIN_MAP = {"Pace & Spin": None, "Pace Bowlers": "1", "Spin Bowlers": "2"}

BOWLING_STYLE_MAP = {
    "Right-arm fast": "1",
    "Right-arm fast-medium": "2",
    "Right-arm medium-fast": "3",
    "Right-arm medium": "4",
    "Left-arm fast": "5",
    "Left-arm fast-medium": "6",
    "Left-arm medium-fast": "7",
    "Left-arm medium": "8",
    "Right-arm offbreak": "9",
    "Right-arm legbreak": "10",
    "Legbreak googly": "11",
    "Slow left-arm orthodox": "12",
    "Slow left-arm wrist-spin": "13",
    "Right-arm slow": "14",
    "Left-arm slow": "15",
    "Right-arm slow-medium": "16",
    "Left-arm slow-medium": "17"
}


ROLE_MAP = {
    "Any Role": None,
    "Captain Only": "captain=1",
    "Non-Captain Only": "captain=0",
    "Designated Keeper Only": "keeper=1",
    "Non-Keeper Only": "keeper=0"
}

MATCH_MILESTONE_MAP = {
    "All Matches": None,
    "Player's Debut Match": "debut=1",
    "Player's Final Match": "last_match=1"
}

TOSS_MAP = {
    "All Tosses": None,
    "Won Toss": "1",
    "Lost Toss": "2"
}

FLOODLIT_MAP = {
    "Day & Day/Night": None,
    "Day Match Only": "1",
    "Day/Night (Floodlit) Only": "2"
}

TROPHY_MAP = {
    "All Series / Tournaments": None,
    "ICC Cricket World Cup (ODI)": "12",
    "ICC Men's T20 World Cup": "89",
    "ICC Champions Trophy": "44",
    "ICC World Test Championship": "804",
    "The Ashes": "1",
    "Border-Gavaskar Trophy": "6",
    "Asia Cup (ODI)": "14",
    "Asia Cup (T20I)": "127"
}

SORT_MAP = {
    "Balls Faced": "balls_faced",
    "Most Runs": "runs",
    "Highest Batting Average": "batting_average",
    "Highest Batting Strike Rate": "batting_strike_rate",
    "Most Centuries (100s)": "hundreds",
    "Most Half-Centuries (50s)": "fifties",
    "Most Fours": "fours",
    "Most Sixes": "sixes",
    "Minutes Batted": "minutes",
    "Most Wickets": "wickets",
    "Best Bowling Average": "bowling_average",
    "Best Bowling Economy": "economy_rate",
    "Best Bowling Strike Rate": "bowling_strike_rate",
    "Most Matches": "matches",
    "Match Date": "start",
}

# Sensible sort options (and default first) per discipline. Use the
# "Reverse Sort" toggle for oldest-first / lowest-first.
SORT_OPTIONS_BY_DISCIPLINE = {
    "batting": ["Most Runs", "Balls Faced", "Highest Batting Average", "Highest Batting Strike Rate",
                "Most Centuries (100s)", "Most Half-Centuries (50s)", "Most Fours", "Most Sixes",
                "Minutes Batted", "Most Matches", "Match Date"],
    "bowling": ["Most Wickets", "Best Bowling Average", "Best Bowling Economy", "Best Bowling Strike Rate",
                "Most Runs", "Most Matches", "Match Date"],
    "allround": ["Most Runs", "Most Wickets", "Highest Batting Average", "Best Bowling Average",
                 "Most Matches", "Match Date"],
}

CONTINENT_MAP = {
    "Europe": "1",
    "Asia": "2",
    "Africa": "3",
    "Americas": "4",
    "Oceania": "5"
}

BAT_FIELD_FIRST_MAP = {"Bat or Field First": None, "Batted First": "1", "Fielded First": "2"}

FOLLOWON_MAP = {"All Matches": None, "Enforced Follow-on": "1", "Asked to Follow-on": "2"}

# Qualification metrics (Statsguru qualval1 options)
QUAL_FIELD_MAP = {
    "None": None,
    "Runs Scored": "runs",
    "Balls Faced": "balls_faced",
    "Batting Average": "batting_average",
    "Batting Strike Rate": "batting_strike_rate",
    "Innings Batted": "innings",
    "Centuries (100s)": "hundreds",
    "Half-Centuries (50s)": "fifties",
    "Fours": "fours",
    "Sixes": "sixes",
    "Wickets Taken": "wickets",
    "Bowling Average": "bowling_average",
    "Bowling Economy": "economy_rate",
    "Bowling Strike Rate": "bowling_strike_rate",
    "Overs Bowled": "overs",
    "Catches": "catches",
    "Matches Played": "matches"
}

# Generate cricket seasons (e.g., '2025/26', '2025', '2024/25', ...)
SEASON_LIST = []
for yr in range(date.today().year, 1876, -1):
    SEASON_LIST.append(f"{yr}/{str(yr + 1)[-2:]}")
    SEASON_LIST.append(str(yr))

SERIES_TYPE_MAP = {
    "All Series Types": None,
    "Bilateral Series (2 Teams)": "2",
    "Triangular / Quadrangular (3-4 Teams)": "3",
    "Tournament (5+ Teams)": "4"
}

RESULT_MARGIN_UNIT_MAP = {
    "None": None,
    "Runs": "runs",
    "Wickets": "wickets"
}

WRAPPER_TYPE_MAP = {
    "OR (Match Any Selected)": "or",
    "AND (Match All Selected)": "and"
}

FOW_WICKET_MAP = {
    "1st Wicket": "1",
    "2nd Wicket": "2",
    "3rd Wicket": "3",
    "4th Wicket": "4",
    "5th Wicket": "5",
    "6th Wicket": "6",
    "7th Wicket": "7",
    "8th Wicket": "8",
    "9th Wicket": "9",
    "10th Wicket": "10"
}

FIELDING_POS_MAP = {
    "All Fielding": None,
    "Non-Wicketkeeper Fielder": "1",
    "Designated Wicketkeeper": "2"
}

UMPIRE_ROLE_MAP = {
    "All Official Roles": None,
    "On-Field Umpire": "1",
    "TV / Third Umpire": "2",
    "Match Referee": "3"
}

MATCH_DAYS_MAP = {
    "3 Days": "3",
    "4 Days": "4",
    "5 Days": "5",
    "6+ / Timeless": "6"
}

BALLS_PER_OVER_MAP = {
    "4 Balls / Over": "4",
    "5 Balls / Over": "5",
    "6 Balls / Over": "6",
    "8 Balls / Over": "8"
}

PRESET_QUERIES = {
    "Custom (Use Visual Builder / Default URL)": None,
    "🏏 Test Double Centuries (200+ Runs, Sorted by Highest Score)": (
        f"{STATSGURU_BASE}?"
        "class=1;filter=advanced;orderby=runs;qualmin1=200;qualval1=runs;size=200;template=results;type=batting;view=innings"
    ),
    "⚡ Explosive T20I Knocks (50+ Runs at 200+ Strike Rate)": (
        f"{STATSGURU_BASE}?"
        "class=3;filter=advanced;orderby=batting_strike_rate;qualmin1=50;qualval1=runs;qualmin2=200;qualval2=batting_strike_rate;size=200;template=results;type=batting;view=innings"
    ),
    "🎯 Away Test 5-Wicket Hauls (Bowling Innings)": (
        f"{STATSGURU_BASE}?"
        "class=1;filter=advanced;home_or_away=2;orderby=wickets;qualmin1=5;qualval1=wickets;size=200;template=results;type=bowling;view=innings"
    ),
    "🏆 ICC ODI World Cup Career Batting Leaders (Min 10 Inns)": (
        f"{STATSGURU_BASE}?"
        "class=2;filter=advanced;orderby=runs;qualmin1=10;qualval1=innings;size=200;template=results;trophy=12;type=batting;view=default"
    ),
    "🤝 Highest Test Opening Partnerships (1st Wicket Stands)": (
        f"{STATSGURU_BASE}?"
        "class=1;filter=advanced;fow_wicket=1;orderby=fow_runs;size=200;template=results;type=fow;view=innings"
    ),
    "📅 Test Batting Output by Decade (Historical Trend View)": (
        f"{STATSGURU_BASE}?"
        "class=1;filter=advanced;orderby=decade;size=200;template=results;type=batting;view=decade"
    )
}
