import html

import pandas as pd
import plotly.express as px
import streamlit as st

from config import PALETTE
from metrics import (
    batting_average,
    batting_average_by,
    bowling_average,
    economy,
    format_score,
    strike_rate,
)


def style_chart(fig, title_text=""):
    fig.update_layout(
        title=dict(text=title_text, font=dict(size=16, color="#0F172A", family="Inter")),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color="#334155"),
        margin=dict(l=20, r=20, t=50, b=20),
        xaxis=dict(showgrid=True, gridcolor="#E2E8F0", title_font=dict(color="#475569", size=13), tickfont=dict(color="#475569")),
        yaxis=dict(showgrid=True, gridcolor="#E2E8F0", title_font=dict(color="#475569", size=13), tickfont=dict(color="#475569")),
        hoverlabel=dict(bgcolor="#0F172A", font_size=13, font_family="Inter", font_color="white")
    )
    return fig


def render_kpis(filtered, total_raw_count, active_filters):
    st.markdown("### 📊 Performance Snapshot")
    if active_filters:
        st.caption("🔎 **Active Filters:** " + "  •  ".join(active_filters))

    total_records = len(filtered)
    cols_set = set(filtered.columns)
    is_bowling = "Wkts" in cols_set
    is_batting = "Runs" in cols_set and not is_bowling and ({"BF", "Inns", "Not Out"} & cols_set)
    records_card = ("", "🏏 Records Analysed", f"{total_records:,}", f"Out of {total_raw_count:,} fetched rows")

    def fmt(value):
        return "N/A" if value is None else f"{value:,}"

    if total_records and is_batting:
        sr = strike_rate(filtered)
        avg = batting_average(filtered)
        top_idx = filtered["Runs"].idxmax()
        entity_col = "Player" if "Player" in cols_set else filtered.columns[0]
        innings_view = "NO" not in cols_set  # career views have a NO (not outs) column
        top_value = format_score(
            filtered.loc[top_idx, "Runs"],
            bool(filtered.loc[top_idx, "Not Out"]) if "Not Out" in cols_set else None,
        )
        cards = [
            records_card,
            ("navy", "📈 Batting Average", fmt(avg),
             f"Total: {int(filtered['Runs'].sum()):,} runs" if avg is not None
             else "Needs not-out data (innings or career view)"),
            ("gold", "⚡ Strike Rate", fmt(sr),
             "Total runs ÷ total balls × 100" if sr is not None else "Balls faced not available"),
            ("purple", "🏆 Highest Score" if innings_view else "🏆 Most Runs (single row)",
             top_value, str(filtered.loc[top_idx, entity_col])),
        ]
    elif total_records and is_bowling:
        cards = [
            records_card,
            ("navy", "🎯 Wickets", f"{int(filtered['Wkts'].sum()):,}", "Total in filtered rows"),
            ("gold", "📉 Bowling Average", fmt(bowling_average(filtered)), "Runs conceded ÷ wickets"),
            ("purple", "💨 Economy", fmt(economy(filtered)), "Runs conceded per over"),
        ]
    else:
        num_cols = [c for c in filtered.select_dtypes(include="number").columns
                    if c not in {"Span From", "Span To"}]
        primary_num = num_cols[0] if num_cols else None
        secondary_num = num_cols[1] if len(num_cols) > 1 else primary_num

        p_mean = round(filtered[primary_num].mean(), 2) if primary_num and total_records > 0 else 0
        p_max = round(filtered[primary_num].max(), 2) if primary_num and total_records > 0 else 0
        s_sum = round(filtered[secondary_num].sum(), 2) if secondary_num and total_records > 0 else 0

        cards = [
            records_card,
            ("navy", f"📈 Mean {primary_num or 'Metric'}", f"{p_mean}", "Dataset average"),
            ("gold", f"🏆 Peak {primary_num or 'Metric'}", f"{p_max}", "Maximum recorded value"),
            ("purple", f"Σ Total {secondary_num or 'Metric'}", f"{s_sum:,}", "Cumulative sum"),
        ]

    cols = st.columns(4)
    for col, (style_cls, label, val, sub) in zip(cols, cards, strict=True):
        with col:
            st.markdown(
                f"""
                <div class="kpi-card {style_cls}">
                    <div class="kpi-label">{html.escape(label)}</div>
                    <div class="kpi-value">{html.escape(val)}</div>
                    <div class="kpi-sub">{html.escape(sub)}</div>
                </div>
                """,
                unsafe_allow_html=True
            )
    st.write("")


def _render_dev_chart_sandbox(filtered):
    st.markdown("#### 🎨 Developer Custom Visual Builder")
    st.caption(
        "Select any visualization type and bind columns from your queried dataset. "
        "Includes numeric binning (e.g., Players per BF range) and ascending/descending sorting."
    )

    all_cols = filtered.columns.tolist()
    num_cols = filtered.select_dtypes(include="number").columns.tolist()
    cat_cols = [c for c in all_cols if c not in num_cols] or all_cols

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        chart_type = st.selectbox(
            "Chart Type",
            ["Bar Chart", "Scatter Plot", "Line Chart", "Pie / Donut Chart", "Histogram", "Box Plot", "Violin Plot", "Treemap"]
        )
    with c2:
        default_x = cat_cols.index("Opposition") if "Opposition" in cat_cols else (cat_cols.index("Player") if "Player" in cat_cols else 0)
        x_col = st.selectbox("X-Axis / Category / Labels", all_cols, index=default_x)
    with c3:
        default_y = num_cols.index("Runs") if "Runs" in num_cols else 0
        y_options = num_cols if num_cols else all_cols
        y_col = st.selectbox("Y-Axis / Values", y_options, index=default_y)
    with c4:
        agg_func = st.selectbox(
            "Aggregation",
            ["None (Raw Rows)", "Sum", "Mean", "Median", "Count (Rows/Innings)", "Unique Count (Distinct Players)", "Max", "Min"],
            index=1
        )

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        color_options = ["None"] + all_cols
        color_col = st.selectbox("Color / Group By", color_options, index=0)
    with c6:
        sort_order = st.selectbox(
            "Sort Order",
            ["Descending (High → Low)", "Ascending (Low → High)", "Natural / Axis Order"],
            index=0
        )
    with c7:
        bin_size = st.number_input(
            "Numeric Bin Size (e.g., 50 for BF sets; 0 = Off)",
            min_value=0,
            max_value=500,
            value=0,
            step=10,
            help="Groups numeric X-axis values like BF into fixed intervals (e.g., 200-249, 250-299)."
        )
    with c8:
        top_n = st.number_input("Top N Rows / Groups (0 = All)", min_value=0, max_value=500, value=20, step=5)

    custom_title = st.text_input("Chart Title", value=f"{y_col} by {x_col}")

    plot_df = filtered.copy()
    pipeline = []  # pandas steps mirrored into the exported code
    color_arg = None if color_col == "None" else color_col
    x_plot_col = x_col
    y_plot_col = y_col

    # Optional numeric binning (e.g., BF ranges: 200-249, 250-299)
    if bin_size > 0 and pd.api.types.is_numeric_dtype(plot_df[x_col]):
        max_val = int(plot_df[x_col].max()) + bin_size
        bins = list(range(0, max_val + bin_size, bin_size))
        labels = [f"{b}-{b + bin_size - 1}" for b in bins[:-1]]
        x_plot_col = f"{x_col}_Range"
        plot_df[x_plot_col] = pd.cut(plot_df[x_col], bins=bins, labels=labels, right=False).astype(str)
        pipeline += [
            f"bins = list(range(0, int(df[{x_col!r}].max()) + {2 * bin_size}, {bin_size}))",
            f"labels = [f'{{b}}-{{b + {bin_size - 1}}}' for b in bins[:-1]]",
            f"df[{x_plot_col!r}] = pd.cut(df[{x_col!r}], bins=bins, labels=labels, right=False).astype(str)",
        ]

    # Apply aggregation
    if agg_func != "None (Raw Rows)" and chart_type in ["Bar Chart", "Line Chart", "Pie / Donut Chart", "Treemap"]:
        group_cols = [x_plot_col] + ([color_arg] if color_arg and color_arg != x_plot_col else [])
        if agg_func == "Unique Count (Distinct Players)":
            target_col = "Player" if "Player" in plot_df.columns else y_col
            y_plot_col = f"Unique_{target_col}s"
            plot_df = plot_df.groupby(group_cols, as_index=False)[target_col].nunique().rename(columns={target_col: y_plot_col})
            pipeline.append(f"df = df.groupby({group_cols!r}, as_index=False)[{target_col!r}].nunique()"
                            f".rename(columns={{{target_col!r}: {y_plot_col!r}}})")
        elif agg_func == "Count (Rows/Innings)":
            y_plot_col = "Innings_Count"
            plot_df = plot_df.groupby(group_cols, as_index=False).size().rename(columns={"size": y_plot_col})
            pipeline.append(f"df = df.groupby({group_cols!r}, as_index=False).size()"
                            f".rename(columns={{'size': {y_plot_col!r}}})")
        else:
            agg_map = {"Sum": "sum", "Mean": "mean", "Median": "median", "Max": "max", "Min": "min"}
            plot_df = plot_df.groupby(group_cols, as_index=False)[y_col].agg(agg_map[agg_func])
            pipeline.append(f"df = df.groupby({group_cols!r}, as_index=False)[{y_col!r}].agg({agg_map[agg_func]!r})")

    # Apply sorting
    if sort_order != "Natural / Axis Order" and y_plot_col in plot_df.columns:
        ascending = sort_order.startswith("Ascending")
        plot_df = plot_df.sort_values(y_plot_col, ascending=ascending)
        pipeline.append(f"df = df.sort_values({y_plot_col!r}, ascending={ascending})")

    if top_n > 0:
        plot_df = plot_df.head(top_n)
        pipeline.append(f"df = df.head({int(top_n)})")

    try:
        if chart_type == "Bar Chart":
            fig = px.bar(plot_df, x=x_plot_col, y=y_plot_col, color=color_arg, color_discrete_sequence=PALETTE)
            if sort_order != "Natural / Axis Order":
                fig.update_xaxes(categoryorder="total descending" if "Descending" in sort_order else "total ascending")
            code_snippet = f"fig = px.bar(df, x={x_plot_col!r}, y={y_plot_col!r}, color={repr(color_arg)})"
        elif chart_type == "Scatter Plot":
            fig = px.scatter(plot_df, x=x_plot_col, y=y_plot_col, color=color_arg, opacity=0.8, color_discrete_sequence=PALETTE)
            code_snippet = f"fig = px.scatter(df, x={x_plot_col!r}, y={y_plot_col!r}, color={repr(color_arg)})"
        elif chart_type == "Line Chart":
            fig = px.line(plot_df, x=x_plot_col, y=y_plot_col, color=color_arg, markers=True, color_discrete_sequence=PALETTE)
            code_snippet = f"fig = px.line(df, x={x_plot_col!r}, y={y_plot_col!r}, color={repr(color_arg)}, markers=True)"
        elif chart_type == "Pie / Donut Chart":
            fig = px.pie(plot_df, names=x_plot_col, values=y_plot_col, hole=0.4, color_discrete_sequence=PALETTE)
            code_snippet = f"fig = px.pie(df, names={x_plot_col!r}, values={y_plot_col!r}, hole=0.4)"
        elif chart_type == "Histogram":
            fig = px.histogram(plot_df, x=x_plot_col, color=color_arg, nbins=30, color_discrete_sequence=PALETTE)
            code_snippet = f"fig = px.histogram(df, x={x_plot_col!r}, color={repr(color_arg)}, nbins=30)"
        elif chart_type == "Box Plot":
            fig = px.box(plot_df, x=x_plot_col, y=y_plot_col, color=color_arg, color_discrete_sequence=PALETTE)
            code_snippet = f"fig = px.box(df, x={x_plot_col!r}, y={y_plot_col!r}, color={repr(color_arg)})"
        elif chart_type == "Violin Plot":
            fig = px.violin(plot_df, x=x_plot_col, y=y_plot_col, color=color_arg, box=True, color_discrete_sequence=PALETTE)
            code_snippet = f"fig = px.violin(df, x={x_plot_col!r}, y={y_plot_col!r}, color={repr(color_arg)}, box=True)"
        elif chart_type == "Treemap":
            path_cols = [x_plot_col] + ([color_arg] if color_arg and color_arg != x_plot_col else [])
            fig = px.treemap(plot_df, path=path_cols, values=y_plot_col, color_discrete_sequence=PALETTE)
            code_snippet = f"fig = px.treemap(df, path={path_cols!r}, values={y_plot_col!r})"

        st.plotly_chart(style_chart(fig, custom_title), width="stretch")

        with st.expander("🧑‍💻 Copy Python Code for This Chart", expanded=False):
            st.caption("Runs as-is against the CSV exported from the Data Explorer below.")
            full_code = "\n".join(
                [
                    "import pandas as pd",
                    "import plotly.express as px",
                    "",
                    "df = pd.read_csv('statsguru_dataset.csv')",
                    *pipeline,
                    "",
                    code_snippet,
                    f"fig.update_layout(title={custom_title!r})",
                    "fig.show()",
                ]
            )
            st.code(full_code, language="python")

    except Exception as e:
        st.warning(f"Could not render chart with selected column combination: {e}")


def render_charts(filtered):
    st.markdown("### 📈 Interactive Visual Analytics & Dev Chart Studio")

    tabs = st.tabs([
        "🎨 Custom Chart Studio",
        "🏆 Top Innings",
        "🎯 Runs vs BF",
        "⚡ SR Distribution",
        "🌍 Runs by Opponent",
        "📊 Average by Opponent",
        "📅 Runs Over Time",
        "🧤 Dismissals"
    ])

    # TAB 0: NEW DEVELOPER SANDBOX
    with tabs[0]:
        with st.container(border=True):
            _render_dev_chart_sandbox(filtered)

    # TAB 1-7: ALL ORIGINAL REFERENCE VISUALS PRESERVED
    with tabs[1]:
        with st.container(border=True):
            if all(c in filtered.columns for c in ["Runs", "Player"]):
                top_df = filtered.sort_values("Runs", ascending=False).head(20)
                hover_cols = [c for c in ["Not Out", "BF", "SR", "Opposition", "Start Date"] if c in filtered.columns]
                fig = px.bar(
                    top_df, x="Runs", y="Player", orientation="h", color="Runs",
                    color_continuous_scale=["#0F4C75", "#008060"], hover_data=hover_cols
                )
                fig.update_layout(yaxis=dict(autorange="reversed"), coloraxis_showscale=False)
                st.plotly_chart(style_chart(fig, "Top 20 Highest Individual Scores"), width="stretch")
                st.caption("Reference Visual: Horizontal ranked bar chart for top individual scores.")
            else:
                st.info("Reference chart requires 'Player' and 'Runs' columns (available in Batting views).")

    with tabs[2]:
        with st.container(border=True):
            if all(c in filtered.columns for c in ["BF", "Runs"]):
                color_c = "SR" if "SR" in filtered.columns else None
                hover_cols = [c for c in ["Player", "Opposition"] if c in filtered.columns]
                fig = px.scatter(
                    filtered, x="BF", y="Runs", color=color_c, color_continuous_scale="Viridis",
                    opacity=0.75, hover_data=hover_cols
                )
                st.plotly_chart(style_chart(fig, "Scoring Volume vs. Balls Faced (Colored by Strike Rate)"), width="stretch")
                st.caption("Reference Visual: Multi-dimensional scatter plot comparing volume vs. pace.")
            else:
                st.info("Reference chart requires 'Runs' and 'BF' columns.")

    with tabs[3]:
        with st.container(border=True):
            if "SR" in filtered.columns:
                fig = px.histogram(filtered, x="SR", nbins=45, color_discrete_sequence=["#0F4C75"])
                fig.update_traces(marker_line_color="white", marker_line_width=1)
                st.plotly_chart(style_chart(fig, "Strike Rate Frequency Distribution"), width="stretch")
                st.caption("Reference Visual: Distribution histogram of scoring tempo.")
            else:
                st.info("Reference chart requires 'SR' column.")

    with tabs[4]:
        with st.container(border=True):
            if all(c in filtered.columns for c in ["Opposition", "Runs"]):
                opp_sum = filtered.groupby("Opposition", as_index=False)["Runs"].sum().sort_values("Runs", ascending=False)
                fig = px.bar(opp_sum, x="Opposition", y="Runs", color="Runs", color_continuous_scale=["#0F4C75", "#008060"])
                fig.update_layout(coloraxis_showscale=False)
                st.plotly_chart(style_chart(fig, "Total Runs Accumulated by Opposition"), width="stretch")
                st.caption("Reference Visual: Grouped sum aggregation by categorical dimension.")
            else:
                st.info("Reference chart requires 'Opposition' and 'Runs' columns.")

    with tabs[5]:
        with st.container(border=True):
            if all(c in filtered.columns for c in ["Opposition", "Runs", "Not Out"]):
                opp_avg = batting_average_by(filtered, "Opposition").sort_values("Average", ascending=False)
                fig = px.bar(opp_avg, x="Opposition", y="Average", color="Average",
                             hover_data=["Runs", "Innings", "NotOuts"],
                             color_continuous_scale=["#D97706", "#008060"])
                fig.update_layout(coloraxis_showscale=False)
                st.plotly_chart(style_chart(fig, "Batting Average by Opposition (Runs ÷ Dismissals)"), width="stretch")
                st.caption("Uses the cricket definition of average: not-out innings count towards runs but not dismissals.")
            elif all(c in filtered.columns for c in ["Opposition", "Runs"]):
                opp_avg = filtered.groupby("Opposition", as_index=False)["Runs"].mean().sort_values("Runs", ascending=False)
                fig = px.bar(opp_avg, x="Opposition", y="Runs", color="Runs", color_continuous_scale=["#D97706", "#008060"])
                fig.update_layout(coloraxis_showscale=False)
                st.plotly_chart(style_chart(fig, "Mean Runs per Row by Opposition"), width="stretch")
                st.caption("Not-out data unavailable in this view, so this is a plain mean, not a batting average.")
            else:
                st.info("Reference chart requires 'Opposition' and 'Runs' columns.")

    with tabs[6]:
        with st.container(border=True):
            if all(c in filtered.columns for c in ["Start Date", "Runs"]):
                temp = filtered.copy()
                temp["Start Date"] = pd.to_datetime(temp["Start Date"], errors="coerce", format="mixed")
                hover_cols = [c for c in ["Player", "Opposition"] if c in filtered.columns]
                fig = px.scatter(
                    temp.sort_values("Start Date"), x="Start Date", y="Runs", color="Runs",
                    color_continuous_scale=["#0F4C75", "#008060"], hover_data=hover_cols
                )
                fig.update_layout(coloraxis_showscale=False)
                st.plotly_chart(style_chart(fig, "Scoring Output Timeline"), width="stretch")
                st.caption("Reference Visual: Time-series scatter plot across match dates.")
            else:
                st.info("Timeline chart unavailable: 'Start Date' and 'Runs' columns required.")

    with tabs[7]:
        with st.container(border=True):
            if "Dismissal" in filtered.columns:
                dismissals = filtered["Dismissal"].value_counts().reset_index()
                dismissals.columns = ["Dismissal", "Count"]
                fig = px.pie(dismissals, names="Dismissal", values="Count", hole=0.45, color_discrete_sequence=PALETTE)
                st.plotly_chart(style_chart(fig, "Dismissal Mode Breakdown"), width="stretch")
                st.caption("Reference Visual: Donut chart showing categorical share breakdown.")
            else:
                st.info("Dismissal chart unavailable: 'Dismissal' column not found in this Statsguru view.")
