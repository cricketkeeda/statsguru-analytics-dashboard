import re
from datetime import date
from urllib.parse import quote

import streamlit as st

from config import (
    ALLOW_LIVE_FETCH,
    BALLS_PER_OVER_MAP,
    BAT_FIELD_FIRST_MAP,
    BATTING_HAND_MAP,
    BOWLING_HAND_MAP,
    BOWLING_PACE_SPIN_MAP,
    BOWLING_STYLE_MAP,
    CONTINENT_MAP,
    DEFAULT_URL,
    DISCIPLINE_MAP,
    DISMISSAL_MAP,
    FIELDING_POS_MAP,
    FLOODLIT_MAP,
    FOLLOWON_MAP,
    FORMAT_MAP,
    FOW_WICKET_MAP,
    HOST_COUNTRY_MAP,
    INNINGS_MAP,
    MATCH_DAYS_MAP,
    MATCH_MILESTONE_MAP,
    MAX_PAGES,
    PRESET_QUERIES,
    QUAL_FIELD_MAP,
    RESULT_CATEGORY_MAP,
    RESULT_MARGIN_UNIT_MAP,
    ROLE_MAP,
    SEASON_LIST,
    SERIES_TYPE_MAP,
    SORT_MAP,
    SORT_OPTIONS_BY_DISCIPLINE,
    STATSGURU_BASE,
    TEAM_INNINGS_MAP,
    TEAM_MAP,
    TOSS_MAP,
    TROPHY_MAP,
    UMPIRE_ROLE_MAP,
    VENUE_CATEGORY_MAP,
    VIEW_MAP,
    WRAPPER_TYPE_MAP,
)
from scraper import is_allowed_url

ID_PATTERN = re.compile(r"^\d+$")


def _k(name: str) -> str:
    """Widget key tied to a reset counter so "Reset All Filters" really resets."""
    return f"qb_{st.session_state.get('builder_reset_count', 0)}_{name}"


def _clean_id(raw: str, label: str, errors: list) -> str | None:
    """Return a numeric ID or None; record a message if the input is invalid."""
    value = (raw or "").strip()
    if not value:
        return None
    if not ID_PATTERN.match(value):
        errors.append(f"{label} must be a number (got {value!r}); it was ignored.")
        return None
    return value


def build_statsguru_url(cfg: dict) -> str:
    base = STATSGURU_BASE
    params = [
        f"class={cfg['format_code']}",
        "filter=advanced",
        f"orderby={cfg['sort_code']}",
        "size=200",
        "template=results",
        f"type={cfg['discipline_code']}",
        f"view={cfg['view_code']}",
    ]

    if cfg.get("reverse_sort"):
        params.append("orderbyad=reverse")
    if cfg.get("wrapper_type"):
        params.append(f"wrappertype={cfg['wrapper_type']}")

    # Result Margin Filter (e.g., won/lost by X runs or wickets)
    margin_unit = cfg.get("margin_unit")
    if margin_unit and (cfg.get("margin_min") is not None or cfg.get("margin_max") is not None):
        if cfg.get("margin_min") is not None:
            params.append(f"result_marginmin1={cfg['margin_min']}")
        if cfg.get("margin_max") is not None:
            params.append(f"result_marginmax1={cfg['margin_max']}")
        params.append(f"result_marginval1={margin_unit}")

    # Multi-select list filters
    for code in cfg["team_codes"]:
        params.append(f"team={code}")
    for code in cfg["opp_codes"]:
        params.append(f"opposition={code}")
    for code in cfg["host_codes"]:
        params.append(f"host={code}")
    for code in cfg["continent_codes"]:
        params.append(f"continent={code}")
    for code in cfg["venue_codes"]:
        params.append(f"home_or_away={code}")
    for code in cfg["result_codes"]:
        params.append(f"result={code}")
    for code in cfg["innings_codes"]:
        params.append(f"innings_number={code}")
    for code in cfg["team_innings_codes"]:
        params.append(f"team_innings={code}")
    for code in cfg["dismissal_codes"]:
        params.append(f"dismissal={code}")
    for code in cfg["bowling_style_codes"]:
        params.append(f"bowling_style={code}")

    # Partnership Wicket, Partner ID, Fielding Role, & Match Official Role
    for w_code in cfg.get("fow_wickets", []):
        params.append(f"fow_wicket={w_code}")
    if cfg.get("partner_id"):
        params.append(f"partner={cfg['partner_id']}")
    if cfg.get("fielding_pos"):
        params.append(f"fielding_position={cfg['fielding_pos']}")
    if cfg.get("umpire_role"):
        params.append(f"umpire_role={cfg['umpire_role']}")


    # Direct IDs (Ground, Series, Player)
    if cfg.get("ground_id"):
        params.append(f"ground={cfg['ground_id']}")
    if cfg.get("series_id"):
        params.append(f"series={cfg['series_id']}")
    if cfg.get("player_involve_id"):
        params.append(f"player_involve={cfg['player_involve_id']}")

    # Player & Match Attributes
    if cfg["bat_hand"]:
        params.append(f"batting_hand={cfg['bat_hand']}")
    if cfg["bowl_hand"]:
        params.append(f"bowling_hand={cfg['bowl_hand']}")
    if cfg["bowl_type"]:
        params.append(f"bowling_pacespin={cfg['bowl_type']}")
    if cfg["role_param"]:
        params.append(cfg["role_param"])
    if cfg["milestone_param"]:
        params.append(cfg["milestone_param"])
    if cfg["toss_code"]:
        params.append(f"toss={cfg['toss_code']}")
    if cfg["bat_field_code"]:
        params.append(f"bat_field={cfg['bat_field_code']}")
    if cfg["floodlit_code"]:
        params.append(f"floodlit={cfg['floodlit_code']}")
    if cfg["followon_code"]:
        params.append(f"followon={cfg['followon_code']}")
    if cfg["trophy_code"]:
        params.append(f"trophy={cfg['trophy_code']}")
    if cfg.get("series_type_code"):
        params.append(f"series_type={cfg['series_type_code']}")

    # Tier 4: Historical Match Days & Balls Per Over
    for md_code in cfg.get("match_days", []):
        params.append(f"match_days={md_code}")
    for bpo_code in cfg.get("balls_per_over", []):
        params.append(f"balls_per_over={bpo_code}")


    # Player Age at Match (agemin1 / agemax1 / ageval1=age)
    if cfg.get("age_min") is not None or cfg.get("age_max") is not None:
        if cfg.get("age_min") is not None:
            params.append(f"agemin1={cfg['age_min']}")
        if cfg.get("age_max") is not None:
            params.append(f"agemax1={cfg['age_max']}")
        params.append("ageval1=age")

    # Batting Position Range
    if cfg["bat_pos_min"] > 0 or cfg["bat_pos_max"] > 0:
        if cfg["bat_pos_min"] > 0:
            params.append(f"batting_positionmin1={cfg['bat_pos_min']}")
        if cfg["bat_pos_max"] > 0:
            params.append(f"batting_positionmax1={cfg['bat_pos_max']}")
        params.append("batting_positionval1=batting_position")

    # Bowling Position Range
    if cfg["bowl_pos_min"] > 0 or cfg["bowl_pos_max"] > 0:
        if cfg["bowl_pos_min"] > 0:
            params.append(f"bowling_positionmin1={cfg['bowl_pos_min']}")
        if cfg["bowl_pos_max"] > 0:
            params.append(f"bowling_positionmax1={cfg['bowl_pos_max']}")
        params.append("bowling_positionval1=bowling_position")

    # Qualification Metric 1 (Server-Side Stat Threshold)
    if cfg["qual1_field"] and (
        cfg["qual1_min"] is not None or cfg["qual1_max"] is not None
    ):
        if cfg["qual1_min"] is not None:
            params.append(f"qualmin1={cfg['qual1_min']}")
        if cfg["qual1_max"] is not None:
            params.append(f"qualmax1={cfg['qual1_max']}")
        params.append(f"qualval1={cfg['qual1_field']}")

    # Qualification Metric 2 (Server-Side Stat Threshold)
    if cfg["qual2_field"] and (
        cfg["qual2_min"] is not None or cfg["qual2_max"] is not None
    ):
        if cfg["qual2_min"] is not None:
            params.append(f"qualmin2={cfg['qual2_min']}")
        if cfg["qual2_max"] is not None:
            params.append(f"qualmax2={cfg['qual2_max']}")
        params.append(f"qualval2={cfg['qual2_field']}")

    # Qualification Metric 3 & 4 (Server-Side Stat Thresholds)
    for idx in (3, 4):
        q_field = cfg.get(f"qual{idx}_field")
        q_min = cfg.get(f"qual{idx}_min")
        q_max = cfg.get(f"qual{idx}_max")
        if q_field and (q_min is not None or q_max is not None):
            if q_min is not None:
                params.append(f"qualmin{idx}={q_min}")
            if q_max is not None:
                params.append(f"qualmax{idx}={q_max}")
            params.append(f"qualval{idx}={q_field}")

    # Season Filter (e.g., season=2023/24)
    for s in cfg.get("seasons", []):
        params.append(f"season={quote(s, safe='')}")

    # Date Span / Season
    if cfg["start_dt"]:
        params.append(f"spanmin1={cfg['start_dt'].strftime('%d+%b+%Y')}")
        params.append("spanval1=span")
    if cfg["end_dt"]:
        params.append(f"spanmax1={cfg['end_dt'].strftime('%d+%b+%Y')}")
        if "spanval1=span" not in params:
            params.append("spanval1=span")

    return f"{base}?{';'.join(params)}"


def _parse_num(val):
    val = val.strip()
    if not val:
        return None
    try:
        return float(val) if "." in val else int(val)
    except ValueError:
        return None


def render_query_panel():
    if "builder_reset_count" not in st.session_state:
        st.session_state.builder_reset_count = 0

    with st.container(border=True):
        st.markdown("#### 🔗 Statsguru Data Source & Query Builder")

        # --- NEWBIE & DEVELOPER QUICK-START GUIDE ---
        with st.expander("📘 Newbie & Developer Quick-Start Guide (How Statsguru Queries Work)", expanded=False):
            g1, g2, g3 = st.columns(3)
            with g1:
                st.markdown(
                    """
                    **1️⃣ Pick Your Query Mode**
                    * **⚡ One-Click Preset:** Great for beginners—select a ready-made template below to see how Statsguru URLs are structured.
                    * **🎛️ Visual Builder:** Choose a **Discipline** (`batting`, `bowling`, `fow`) + **Format** (`Tests`, `ODIs`, `T20Is`) + **View** (`innings` vs `default` career summary).
                    * **🔗 Direct URL:** Paste any URL copied straight from ESPNcricinfo Statsguru.
                    """
                )
            with g2:
                st.markdown(
                    """
                    **2️⃣ Filter Server-Side vs. Sidebar**
                    * **Server-Side (`qualval1`–`4`):** Filters data *before* scraping (e.g., `Runs >= 100`). Faster and fetches deeper history!
                    * **Pages to Fetch:** Each page grabs up to **200 rows**. Start with `1–2` pages while testing, then increase for full datasets.
                    * **Sidebar Filters:** Instant client-side slicing *after* data loads.
                    """
                )
            with g3:
                st.markdown(
                    """
                    **3️⃣ Prototype & Export for Apps**
                    * **🎨 Custom Chart Studio:** Test Bar, Scatter, Line, Pie, Box, or Treemap charts on your fetched table and copy the **Plotly Python code**.
                    * **⬇️ CSV / JSON Export:** Download the cleaned dataset (including the extracted `For` team column) for your own dashboards or ML models.
                    """
                )

        # --- ONE-CLICK PRESET DROPDOWN ---
        selected_preset = st.selectbox(
            "⚡ Quick-Start Preset Queries (Optional)",
            list(PRESET_QUERIES.keys()),
            index=0,
            help="Choose a pre-built query template to test instantly, or leave on 'Custom' to use the Visual Builder / Direct URL.", key=_k("quick_start_preset_queries_optional")
        )

        query_mode = st.radio(
            "Query Input Mode",
            ["🎛️ Visual Statsguru Builder", "🔗 Direct / Default URL"],
            horizontal=True,
            label_visibility="collapsed", key=_k("query_input_mode")
        )

        if query_mode == "🎛️ Visual Statsguru Builder":
            # --- ROW 1: STATSGURU PRIMARY STRUCTURE (TYPE, CLASS, VIEW, SORT) ---
            r1_c1, r1_c2, r1_c3, r1_c4, r1_c5 = st.columns(
                [1.1, 1.2, 1.5, 1.3, 0.9], vertical_alignment="bottom"
            )
            with r1_c1:
                sel_discipline = st.selectbox(
                    "1. Discipline (type)", list(DISCIPLINE_MAP.keys()), index=0, key=_k("1_discipline_type")
                )
            with r1_c2:
                sel_format = st.selectbox(
                    "2. Format (class)", list(FORMAT_MAP.keys()), index=0, key=_k("2_format_class")
                )
            with r1_c3:
                sel_view = st.selectbox(
                    "3. View Format (view)", list(VIEW_MAP.keys()), index=0, key=_k("3_view_format_view")
                )
            with r1_c4:
                sort_options = SORT_OPTIONS_BY_DISCIPLINE.get(
                    DISCIPLINE_MAP[sel_discipline], list(SORT_MAP.keys())
                )
                sel_sort = st.selectbox(
                    "4. Order By (orderby)", sort_options, index=0,
                    key=_k(f"sort_{DISCIPLINE_MAP[sel_discipline]}"),
                )
            with r1_c5:
                rev_sort = st.toggle(
                    "Reverse Sort", value=False, help="Appends orderbyad=reverse", key=_k("reverse_sort")
                )

            # --- ROW 2: TEAMS, HOST, VENUE, OUTCOME ---
            r2_c1, r2_c2, r2_c3, r2_c4, r2_c5 = st.columns([1.2, 1.2, 1.1, 1.1, 1.1])
            with r2_c1:
                sel_teams = st.multiselect(
                    "Primary Team(s)", list(TEAM_MAP.keys()), placeholder="All Teams", key=_k("primary_team_s")
                )
            with r2_c2:
                sel_opps = st.multiselect(
                    "Opposition Team(s)", list(TEAM_MAP.keys()), placeholder="All Teams", key=_k("opposition_team_s")
                )
            with r2_c3:
                sel_hosts = st.multiselect(
                    "Host Country",
                    list(HOST_COUNTRY_MAP.keys()),
                    placeholder="Any Host", key=_k("host_country")
                )
            with r2_c4:
                sel_venues = st.multiselect(
                    "Home / Away / Neutral",
                    list(VENUE_CATEGORY_MAP.keys()),
                    placeholder="All Venues", key=_k("home_away_neutral")
                )
            with r2_c5:
                sel_wrapper = st.selectbox("Multi-Filter Logic", list(WRAPPER_TYPE_MAP.keys()), index=0, help="Statsguru wrappertype=or vs and", key=_k("multi_filter_logic"))

            # --- EXPANDER: ALL ADVANCED STATSGURU SECTIONS ---
            with st.expander(
                "⚙️ Full Statsguru Filter Matrix (Match Context, Player Attributes, Qualification Thresholds & IDs)",
                expanded=False,
            ):
                tab_match, tab_player, tab_qual, tab_ids, tab_spec = st.tabs(
                    [
                        "🏟️ Match & Series Context",
                        "🏏 Batting / Bowling / Role",
                        "🔢 Stat Qualifications & Dates",
                        "🆔 Ground / Series / Player IDs",
                        "🤝 Partnerships, Fielding & Officials"
                    ]
                )

                with tab_match:
                    m1, m2, m3, m4 = st.columns(4)
                    with m1:
                        sel_results = st.multiselect(
                            "Match Result",
                            list(RESULT_CATEGORY_MAP.keys()),
                            placeholder="All Results", key=_k("match_result")
                        )
                        sel_trophy = st.selectbox(
                            "Tournament / Trophy", list(TROPHY_MAP.keys()), index=0, key=_k("tournament_trophy")
                        )
                        sel_series_type = st.selectbox("Series Format", list(SERIES_TYPE_MAP.keys()), index=0, key=_k("series_format"))
                    with m2:
                        sel_innings = st.multiselect(
                            "Player Innings #",
                            list(INNINGS_MAP.keys()),
                            placeholder="All Innings", key=_k("player_innings")
                        )
                        sel_team_inn = st.multiselect(
                            "Team Innings #",
                            list(TEAM_INNINGS_MAP.keys()),
                            placeholder="All Team Innings", key=_k("team_innings")
                        )
                    with m3:
                        sel_toss = st.selectbox(
                            "Toss Outcome", list(TOSS_MAP.keys()), index=0, key=_k("toss_outcome")
                        )
                        sel_bat_field = st.selectbox(
                            "Bat / Field First",
                            list(BAT_FIELD_FIRST_MAP.keys()),
                            index=0, key=_k("bat_field_first")
                        )
                    with m4:
                        sel_floodlit = st.selectbox(
                            "Day / Floodlit", list(FLOODLIT_MAP.keys()), index=0, key=_k("day_floodlit")
                        )
                        sel_followon = st.selectbox(
                            "Follow-On Status", list(FOLLOWON_MAP.keys()), index=0, key=_k("follow_on_status")
                        )

                    rm_c1, rm_c2, rm_c3, rm_c4, rm_c5 = st.columns([1.3, 0.9, 0.9, 1.3, 1.3])
                    with rm_c1:
                        sel_margin_unit = st.selectbox("Result Margin Type", list(RESULT_MARGIN_UNIT_MAP.keys()), index=0, key=_k("result_margin_type"))
                    with rm_c2:
                        margin_min = st.number_input("Min Margin", min_value=0, max_value=1000, value=0, disabled=(sel_margin_unit == "None"), key=_k("min_margin"))
                    with rm_c3:
                        margin_max = st.number_input("Max Margin", min_value=0, max_value=1000, value=0, disabled=(sel_margin_unit == "None"), key=_k("max_margin"))
                    with rm_c4:
                        sel_match_days = st.multiselect("Scheduled Match Days", list(MATCH_DAYS_MAP.keys()), placeholder="Any Duration", key=_k("scheduled_match_days"))
                    with rm_c5:
                        sel_balls_per_over = st.multiselect("Balls Per Over", list(BALLS_PER_OVER_MAP.keys()), placeholder="All Over Formats", key=_k("balls_per_over"))

                with tab_player:
                    p1, p2, p3, p4 = st.columns(4)
                    with p1:
                        sel_bat_hand = st.selectbox(
                            "Batting Hand", list(BATTING_HAND_MAP.keys()), index=0, key=_k("batting_hand")
                        )
                        sel_dismissals = st.multiselect(
                            "Dismissal Type",
                            list(DISMISSAL_MAP.keys()),
                            placeholder="All Dismissals", key=_k("dismissal_type")
                        )
                    with p2:
                        sel_bowl_hand = st.selectbox(
                            "Bowling Arm", list(BOWLING_HAND_MAP.keys()), index=0, key=_k("bowling_arm")
                        )
                        sel_bowl_type = st.selectbox(
                            "Pace / Spin", list(BOWLING_PACE_SPIN_MAP.keys()), index=0, key=_k("pace_spin")
                        )
                        sel_bowl_styles = st.multiselect(
                            "Specific Bowling Style(s)",
                            list(BOWLING_STYLE_MAP.keys()),
                            placeholder="All Bowling Styles", key=_k("specific_bowling_style_s")
                        )
                    with p3:
                        sel_role = st.selectbox(
                            "Captain / Keeper Role", list(ROLE_MAP.keys()), index=0, key=_k("captain_keeper_role")
                        )
                        sel_milestone = st.selectbox(
                            "Career Milestone",
                            list(MATCH_MILESTONE_MAP.keys()),
                            index=0, key=_k("career_milestone")
                        )
                        age_c1, age_c2 = st.columns(2)
                        with age_c1:
                            age_min = st.number_input("Min Age", min_value=0, max_value=60, value=0, help="0 = No minimum", key=_k("min_age"))
                        with age_c2:
                            age_max = st.number_input("Max Age", min_value=0, max_value=60, value=0, help="0 = No maximum", key=_k("max_age"))
                    with p4:
                        bpos_c1, bpos_c2 = st.columns(2)
                        with bpos_c1:
                            bat_pos_min = st.number_input("Bat Pos Min", 0, 11, 0, key=_k("bat_pos_min"))
                        with bpos_c2:
                            bat_pos_max = st.number_input("Bat Pos Max", 0, 11, 0, key=_k("bat_pos_max"))

                        wpos_c1, wpos_c2 = st.columns(2)
                        with wpos_c1:
                            bowl_pos_min = st.number_input("Bowl Pos Min", 0, 11, 0, key=_k("bowl_pos_min"))
                        with wpos_c2:
                            bowl_pos_max = st.number_input("Bowl Pos Max", 0, 11, 0, key=_k("bowl_pos_max"))

                with tab_qual:
                    st.caption(
                        "Configure Statsguru server-side qualification filters (qualval1 / qualval2) and date spans."
                    )
                    q1_c1, q1_c2, q1_c3, q2_c1, q2_c2, q2_c3 = st.columns(
                        [1.6, 1, 1, 1.6, 1, 1]
                    )
                    with q1_c1:
                        q1_field = st.selectbox(
                            "Qualification Filter 1",
                            list(QUAL_FIELD_MAP.keys()),
                            index=0, key=_k("qualification_filter_1")
                        )
                    with q1_c2:
                        q1_min_str = st.text_input("Min 1", placeholder="e.g. 50", key=_k("min_1"))
                    with q1_c3:
                        q1_max_str = st.text_input("Max 1", placeholder="e.g. 200", key=_k("max_1"))
                    with q2_c1:
                        q2_field = st.selectbox(
                            "Qualification Filter 2",
                            list(QUAL_FIELD_MAP.keys()),
                            index=0, key=_k("qualification_filter_2")
                        )
                    with q2_c2:
                        q2_min_str = st.text_input("Min 2", placeholder="e.g. 100", key=_k("min_2"))
                    with q2_c3:
                        q2_max_str = st.text_input("Max 2", placeholder="Optional", key=_k("max_2"))

                    q3_c1, q3_c2, q3_c3, q4_c1, q4_c2, q4_c3 = st.columns([1.6, 1, 1, 1.6, 1, 1])
                    with q3_c1:
                        q3_field = st.selectbox("Qualification Filter 3", list(QUAL_FIELD_MAP.keys()), index=0, key=_k("qualification_filter_3"))
                    with q3_c2:
                        q3_min_str = st.text_input("Min 3", placeholder="Optional", key=_k("min_3"))
                    with q3_c3:
                        q3_max_str = st.text_input("Max 3", placeholder="Optional", key=_k("max_3"))
                    with q4_c1:
                        q4_field = st.selectbox("Qualification Filter 4", list(QUAL_FIELD_MAP.keys()), index=0, key=_k("qualification_filter_4"))
                    with q4_c2:
                        q4_min_str = st.text_input("Min 4", placeholder="Optional", key=_k("min_4"))
                    with q4_c3:
                        q4_max_str = st.text_input("Max 4", placeholder="Optional", key=_k("max_4"))

                    d_col1, d_col2, d_col3, d_col4, d_col5 = st.columns([1.1, 1.2, 1.2, 1.4, 1.3], vertical_alignment="bottom")
                    with d_col1:
                        use_dates = st.toggle("Filter Date Span", value=False, key=_k("filter_date_span"))
                    with d_col2:
                        start_date = st.date_input("Span From", value=date(2015, 1, 1), disabled=not use_dates, key=_k("span_from"))
                    with d_col3:
                        end_date = st.date_input("Span To", value=date.today(), disabled=not use_dates, key=_k("span_to"))
                    with d_col4:
                        sel_seasons = st.multiselect("Season(s)", SEASON_LIST, placeholder="e.g. 2024/25, 2025", key=_k("season_s"))
                    with d_col5:
                        sel_continents = st.multiselect("Continent", list(CONTINENT_MAP.keys()), placeholder="All Continents", key=_k("continent"))

                with tab_ids:
                    st.caption(
                        "Target exact ESPNcricinfo numeric IDs from Statsguru URLs."
                    )
                    id1, id2, id3 = st.columns(3)
                    with id1:
                        ground_id = st.text_input(
                            "Ground ID (ground=)", placeholder="e.g. 10 for Lord's", key=_k("ground_id_ground")
                        )
                    with id2:
                        series_id = st.text_input(
                            "Series ID (series=)", placeholder="e.g. 15101", key=_k("series_id_series")
                        )
                    with id3:
                        player_involve_id = st.text_input(
                            "Player Involved ID (player_involve=)",
                            placeholder="e.g. 253802 for Kohli", key=_k("player_involved_id_player_involve")
                        )

                with tab_spec:
                    st.caption("Discipline-specific filters for Partnership (`type=fow`), Fielding (`type=fielding`), and Match Officials (`type=umpire`) queries.")
                    s1, s2, s3, s4 = st.columns(4)
                    with s1:
                        sel_fow_wickets = st.multiselect(
                            "Partnership Wicket(s)",
                            list(FOW_WICKET_MAP.keys()),
                            placeholder="All Wickets", key=_k("partnership_wicket_s")
                        )
                    with s2:
                        partner_id = st.text_input(
                            "Batting Partner ID (partner=)",
                            placeholder="e.g. 253802", key=_k("batting_partner_id_partner")
                        )
                    with s3:
                        sel_fielding_pos = st.selectbox(
                            "Fielding Position",
                            list(FIELDING_POS_MAP.keys()),
                            index=0, key=_k("fielding_position")
                        )
                    with s4:
                        sel_umpire_role = st.selectbox(
                            "Match Official Role",
                            list(UMPIRE_ROLE_MAP.keys()),
                            index=0, key=_k("match_official_role")
                        )

            id_errors: list = []
            query_cfg = {
                "discipline_code": DISCIPLINE_MAP[sel_discipline],
                "format_code": FORMAT_MAP[sel_format],
                "view_code": VIEW_MAP[sel_view],
                "sort_code": SORT_MAP[sel_sort],
                "reverse_sort": rev_sort,
                "team_codes": [TEAM_MAP[t] for t in sel_teams],
                "opp_codes": [TEAM_MAP[o] for o in sel_opps],
                "host_codes": [HOST_COUNTRY_MAP[h] for h in sel_hosts],
                "continent_codes": [CONTINENT_MAP[c] for c in sel_continents],
                "venue_codes": [VENUE_CATEGORY_MAP[v] for v in sel_venues],
                "result_codes": [RESULT_CATEGORY_MAP[r] for r in sel_results],
                "innings_codes": [INNINGS_MAP[i] for i in sel_innings],
                "team_innings_codes": [TEAM_INNINGS_MAP[ti] for ti in sel_team_inn],
                "dismissal_codes": [DISMISSAL_MAP[d] for d in sel_dismissals],
                "bat_hand": BATTING_HAND_MAP[sel_bat_hand],
                "bowl_hand": BOWLING_HAND_MAP[sel_bowl_hand],
                "bowl_type": BOWLING_PACE_SPIN_MAP[sel_bowl_type],
                "bowling_style_codes": [BOWLING_STYLE_MAP[bs] for bs in sel_bowl_styles],
                "role_param": ROLE_MAP[sel_role],
                "milestone_param": MATCH_MILESTONE_MAP[sel_milestone],
                "toss_code": TOSS_MAP[sel_toss],
                "bat_field_code": BAT_FIELD_FIRST_MAP[sel_bat_field],
                "floodlit_code": FLOODLIT_MAP[sel_floodlit],
                "followon_code": FOLLOWON_MAP[sel_followon],
                "trophy_code": TROPHY_MAP[sel_trophy],
                "series_type_code": SERIES_TYPE_MAP[sel_series_type],
                "age_min": age_min if age_min > 0 else None,
                "age_max": age_max if age_max > 0 else None,
                "bat_pos_min": bat_pos_min,
                "bat_pos_max": bat_pos_max,
                "bowl_pos_min": bowl_pos_min,
                "bowl_pos_max": bowl_pos_max,
                "qual1_field": QUAL_FIELD_MAP[q1_field],
                "qual1_min": _parse_num(q1_min_str),
                "qual1_max": _parse_num(q1_max_str),
                "qual2_field": QUAL_FIELD_MAP[q2_field],
                "qual2_min": _parse_num(q2_min_str),
                "qual2_max": _parse_num(q2_max_str),
                "start_dt": start_date if use_dates else None,
                "end_dt": end_date if use_dates else None,
                "ground_id": _clean_id(ground_id, "Ground ID", id_errors),
                "series_id": _clean_id(series_id, "Series ID", id_errors),
                "player_involve_id": _clean_id(player_involve_id, "Player ID", id_errors),
                "qual3_field": QUAL_FIELD_MAP[q3_field],
                "qual3_min": _parse_num(q3_min_str),
                "qual3_max": _parse_num(q3_max_str),
                "qual4_field": QUAL_FIELD_MAP[q4_field],
                "qual4_min": _parse_num(q4_min_str),
                "qual4_max": _parse_num(q4_max_str),
                "seasons": sel_seasons,
                "wrapper_type": WRAPPER_TYPE_MAP[sel_wrapper],
                "margin_unit": RESULT_MARGIN_UNIT_MAP[sel_margin_unit],
                "margin_min": margin_min if (sel_margin_unit != "None" and margin_min > 0) else None,
                "margin_max": margin_max if (sel_margin_unit != "None" and margin_max > 0) else None,
                "fow_wickets": [FOW_WICKET_MAP[w] for w in sel_fow_wickets],
                "partner_id": _clean_id(partner_id, "Partner ID", id_errors),
                "fielding_pos": FIELDING_POS_MAP[sel_fielding_pos],
                "umpire_role": UMPIRE_ROLE_MAP[sel_umpire_role],
                "match_days": [MATCH_DAYS_MAP[md] for md in sel_match_days],
                "balls_per_over": [BALLS_PER_OVER_MAP[bpo] for bpo in sel_balls_per_over],
            }

            url = build_statsguru_url(query_cfg)
            for msg in id_errors:
                st.warning(msg)
            with st.expander(
                "🔍 Generated Statsguru URL (Developer Preview & Copy)", expanded=True
            ):
                st.code(url, language="text")

        else:
            url = st.text_input(
                "Cricinfo Statsguru Query URL",
                DEFAULT_URL,
                help="Paste any Statsguru results URL (stats.espncricinfo.com).", key=_k("cricinfo_statsguru_query_url")
            ).strip()
            if url and not is_allowed_url(url):
                st.error("That doesn't look like a Statsguru URL (stats.espncricinfo.com). It won't be fetched.")

    if PRESET_QUERIES[selected_preset] is not None:
        url = PRESET_QUERIES[selected_preset]
        st.info(f"⚡ **Preset Active:** `{selected_preset}` — Switch preset back to *Custom* above to edit filters manually.")
        with st.expander("🔍 Active Preset URL", expanded=False):
            st.code(url, language="text")

    act_col1, act_col2, act_col3, act_col4 = st.columns([1.8, 1.4, 1.4, 3.4], vertical_alignment="bottom")
    with act_col1:
        pages = st.number_input(
            f"Pages to Fetch (200 rows/page, max {MAX_PAGES})",
            min_value=1, max_value=MAX_PAGES, value=1, step=1,
            disabled=not ALLOW_LIVE_FETCH,
            help="Start with 1 page. Use server-side filters to narrow results rather than fetching many pages.", key=_k("number_input")
        )
    with act_col2:
        st.link_button("🌐 Open in Statsguru", url if is_allowed_url(url) else STATSGURU_BASE, width="stretch",
                       help="Open this exact query in your own browser.")
    with act_col3:
        if st.button("🔄 Reset All Filters", width="stretch", help="Clear all builder filters and return to defaults"):
            # Bumping the counter gives every builder widget a fresh key, so all
            # inputs return to their defaults. Fetched data is kept.
            st.session_state.builder_reset_count = st.session_state.get("builder_reset_count", 0) + 1
            st.rerun()
    with act_col4:
        run = st.button("🚀 Fetch Live & Analyse", type="primary", disabled=not ALLOW_LIVE_FETCH,
                        help=None if ALLOW_LIVE_FETCH else "Live fetching is disabled on this deployment. Upload saved HTML instead.")

    return url, pages, run
