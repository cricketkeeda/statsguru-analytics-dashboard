import streamlit as st
from config import CUSTOM_CSS
from url_builder import render_query_panel
from scraper import fetch_data, clean_dataframe
from charts import render_kpis, render_charts

st.set_page_config(
    page_title="Statsguru Developer Analytics",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# --- HERO HEADER ---
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-badge">⚡ Developer Cricket Data &amp; Visual Studio</div>
        <h1>🏏 Statsguru Live Analytics</h1>
        <p>
            Build exact ESPNcricinfo Statsguru queries visually, extract structured cricket datasets, 
            prototype custom visualizations in the Chart Studio, or export clean CSVs for your own apps.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="main-footer">
        <strong>⚠️ Non-Affiliation &amp; Legal Disclaimer:</strong> 
        Statsguru Live Analytics is an independent, unofficial open-source developer utility. 
        It is <strong>not</strong> affiliated with, endorsed by, sponsored by, or developed in association 
        with ESPNcricinfo, ESPN Inc., or any official cricket governing body. 
        "ESPNcricinfo" and "Statsguru" are registered trademarks of their respective owners. 
        This tool merely constructs public query URLs and parses publicly accessible web tables 
        for personal, educational, and research purposes. Users are solely responsible for complying 
        with ESPNcricinfo's Terms of Use and applicable data policies.
    </div>
    """,
    unsafe_allow_html=True
)

# --- QUERY PANEL & DATA FETCH ---
url, pages, run = render_query_panel()

if run:
    if ";size=" not in url:
        url += ";size=200"

    loader_placeholder = st.empty()
    loader_placeholder.markdown(
        """
        <div class="cricket-loader-card">
            <div class="pitch-stage">
                <div class="cricket-ball"></div>
                <div class="wickets">
                    <div class="stump"></div>
                    <div class="stump bail-pop"></div>
                    <div class="stump"></div>
                </div>
            </div>
            <div>
                <div class="loader-title">🏏 Bowling a quick spell at Statsguru...</div>
                <div class="loader-sub">Launching off-screen browser &amp; extracting live records. Please wait.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.session_state.df = fetch_data(url, pages)
    loader_placeholder.empty()

if "df" not in st.session_state:
    st.info("👆 Configure your Statsguru filters or use the default URL above, then click **Fetch & Analyze Data**.")
    st.stop()

if st.session_state.df.empty:
    st.error("No data fetched. Please verify your filters/URL and try again.")
    st.stop()

df = clean_dataframe(st.session_state.df)

if df.empty:
    st.warning("No valid records remained after cleaning. Try broadening your query filters.")
    st.stop()

# --- ADAPTIVE SIDEBAR FILTERS ---
with st.sidebar:
    st.markdown("### 🎛️ Post-Fetch Data Filters")
    st.caption(f"Total dataset: **{len(df):,}** records loaded")
    st.divider()

    filtered = df.copy()
    active_filters = []

    if "Player" in df.columns:
        player = st.text_input("🔍 Search Player", placeholder="e.g. Kohli, Bumrah, Root...")
        if player:
            filtered = filtered[filtered["Player"].astype(str).str.contains(player, case=False, na=False)]
            active_filters.append(f"Player: '{player}'")

    if "Runs" in df.columns and df["Runs"].notna().any():
        apply_runs = st.toggle("Filter by Minimum Runs", value=False)
        if apply_runs:
            max_r = max(1, int(df["Runs"].max()))
            min_runs = st.slider("Minimum Runs", 0, max_r, min(50, max_r))
            filtered = filtered[filtered["Runs"] >= min_runs]
            active_filters.append(f"Runs ≥ {min_runs}")

    if "SR" in df.columns and df["SR"].notna().any():
        apply_sr = st.toggle("Filter by Minimum Strike Rate", value=False)
        if apply_sr:
            max_s = max(1, int(df["SR"].max()))
            min_sr = st.slider("Minimum SR", 0, max_s, min(50, max_s))
            filtered = filtered[filtered["SR"] >= min_sr]
            active_filters.append(f"SR ≥ {min_sr}")

    if "Wkts" in df.columns and df["Wkts"].notna().any():
        apply_wkts = st.toggle("Filter by Minimum Wickets", value=False)
        if apply_wkts:
            max_w = max(1, int(df["Wkts"].max()))
            min_wkts = st.slider("Minimum Wickets", 0, max_w, min(3, max_w))
            filtered = filtered[filtered["Wkts"] >= min_wkts]
            active_filters.append(f"Wkts ≥ {min_wkts}")

    if "Opposition" in df.columns:
        opponents = sorted(df["Opposition"].dropna().unique().tolist())
        selected_opponents = st.multiselect("Filter Opposition", opponents, placeholder="All teams")
        if selected_opponents:
            filtered = filtered[filtered["Opposition"].isin(selected_opponents)]
            active_filters.append(f"Vs: {', '.join(selected_opponents)}")

# --- DASHBOARD RENDER ---
render_kpis(filtered, len(df), active_filters)
render_charts(filtered)

# --- DATA EXPLORER ---
st.write("")
head_col1, head_col2, head_col3 = st.columns([3.5, 1.2, 1.2], vertical_alignment="center")

with head_col1:
    st.markdown("### 📋 Developer Data Explorer")
with head_col2:
    csv_data = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Export CSV",
        data=csv_data,
        file_name="statsguru_dataset.csv",
        mime="text/csv",
        width='stretch'
    )
with head_col3:
    json_data = filtered.to_json(orient="records", indent=2).encode("utf-8")
    st.download_button(
        label="⬇️ Export JSON",
        data=json_data,
        file_name="statsguru_dataset.json",
        mime="application/json",
        width='stretch'
    )

display_df = filtered.reset_index(drop=True)
display_df.index += 1
st.dataframe(display_df, width='stretch', height=400)

# --- FOOTER ---
st.markdown(
    """
    <div class="main-footer">
        Statsguru Developer Analytics • Build exact Statsguru queries, prototype charts, and export CSV/JSON datasets.
    </div>
    """,
    unsafe_allow_html=True
)