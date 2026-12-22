import streamlit as st

from charts import render_charts, render_kpis
from config import ALLOW_LIVE_FETCH, CACHE_TTL_SECONDS, CUSTOM_CSS
from scraper import StatsguruFetchError, clean_dataframe, fetch_pages, parse_saved_pages
from url_builder import render_query_panel

@st.cache_data(show_spinner=False, ttl=CACHE_TTL_SECONDS, max_entries=20)
def cached_fetch(url: str, pages: int):
    """Cache results so re-running the same query doesn't hit Statsguru again."""
    return fetch_pages(url, pages)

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

st.warning(
    "**Unofficial, non-commercial project.** Not affiliated with or endorsed by ESPNcricinfo, ESPN or Disney. "
    "No permission has been requested from or granted by ESPNcricinfo to access or use its data. "
    "Statsguru data remains the property of its owners; use it for personal, non-commercial purposes only. "
    "See DISCLAIMER.md in the repository.",
    icon="⚠️",
)

# --- QUERY PANEL & DATA FETCH ---
url, pages, run = render_query_panel()

with st.container(border=True):
    st.markdown("#### 📥 Load Data")
    # Live fetch is the default. Uploading saved pages is the fallback for
    # deployments with STATSGURU_ALLOW_LIVE_FETCH=0, or when Statsguru refuses requests.
    source_options = []
    if ALLOW_LIVE_FETCH:
        source_options.append("🌐 Fetch live from Statsguru")
    source_options.append("📄 Upload saved Statsguru HTML")
    source = st.radio("Data source", source_options, horizontal=True, label_visibility="collapsed")

    if source.startswith("🌐"):
        st.caption("Click **🚀 Fetch Live & Analyse** above to run the query you built.")
        acknowledged = st.checkbox(
            "I understand ESPNcricinfo's terms restrict automated access, that this project has no permission "
            "from ESPNcricinfo, and that I am responsible for my own use. I'll keep requests small and infrequent.",
            key="ack_live_fetch",
        )
        if run and not acknowledged:
            st.error("Please tick the acknowledgement above before fetching live data.")
            run = False
    else:
        st.caption(
            "Open your query with **Open in Statsguru**, then save each results page from your browser "
            "(Ctrl/Cmd + S → *Webpage, HTML only*) and upload the files here. Parsing happens locally; "
            "the app makes no requests to ESPNcricinfo."
        )
        uploads = st.file_uploader("Saved Statsguru pages", type=["html", "htm"], accept_multiple_files=True)
        if uploads and st.button("📊 Analyse Uploaded Pages", type="primary"):
            st.session_state.df = parse_saved_pages(f.getvalue().decode("utf-8", errors="replace") for f in uploads)
            st.session_state.fetch_messages = []
        run = False

if run:
    if ";size=" not in url and "&size=" not in url:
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
                <div class="loader-title">🏏 Bowling a gentle spell at Statsguru...</div>
                <div class="loader-sub">Fetching pages with a polite pause between requests. Please wait.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    try:
        data, messages = cached_fetch(url, int(pages))
        st.session_state.df = data
        st.session_state.fetch_messages = messages
    except StatsguruFetchError as exc:
        st.session_state.pop("df", None)
        st.error(str(exc))
    finally:
        loader_placeholder.empty()

for msg in st.session_state.get("fetch_messages", []):
    st.warning(msg)

if "df" not in st.session_state:
    st.info("👆 Build a query above, tick the acknowledgement and click **🚀 Fetch Live & Analyse**.")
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
        width="stretch"
    )
with head_col3:
    json_data = filtered.to_json(orient="records", indent=2, date_format="iso").encode("utf-8")
    st.download_button(
        label="⬇️ Export JSON",
        data=json_data,
        file_name="statsguru_dataset.json",
        mime="application/json",
        width="stretch"
    )

display_df = filtered.reset_index(drop=True)
display_df.index += 1
st.dataframe(display_df, width="stretch", height=400)

# --- FOOTER ---
st.markdown(
    """
    <div class="main-footer">
        Statsguru Developer Analytics • Unofficial, non-commercial fan project • Not affiliated with ESPNcricinfo •
        Exports are for personal analysis only; please don't republish scraped datasets.
    </div>
    """,
    unsafe_allow_html=True
)