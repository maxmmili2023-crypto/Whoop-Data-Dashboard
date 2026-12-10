# WHOOP Health & Performance Dashboard
# Streamlit app with 5 sections: Overview, Historical Trends,
# Custom Chart Builder, Metric Comparison, and Data Explorer.

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from data_loader import build_daily_dataframe

st.set_page_config(page_title="WHOOP Dashboard", layout="wide", page_icon="💪")

# Load and cache the merged daily table + raw tables (CSVs are only re-read
# when the app restarts, so editing the data folder and restarting picks up
# new data as required).
@st.cache_data
def load_data():
    return build_daily_dataframe()

daily, raw = load_data()

# Candidate metrics: (display label, column name). We only keep the ones that
# actually exist in this data, since not every WHOOP export has every metric.
METRIC_CANDIDATES = [
    ("Recovery Score (%)", "Recovery score %"),
    ("Heart Rate Variability (ms)", "Heart rate variability (ms)"),
    ("Resting Heart Rate (bpm)", "Resting heart rate (bpm)"),
    ("Day Strain", "Day Strain"),
    ("Sleep Duration (min)", "Asleep duration (min)"),
    ("Sleep Performance (%)", "Sleep performance %"),
    ("Sleep Efficiency (%)", "Sleep efficiency %"),
    ("Sleep Consistency (%)", "Sleep consistency %"),
    ("Respiratory Rate (rpm)", "Respiratory rate (rpm)"),
    ("Calories Burned (cal)", "Energy burned (cal)"),
    ("Blood Oxygen (%)", "Blood oxygen %"),
    ("Skin Temperature (C)", "Skin temp (celsius)"),
    ("Workout Duration (min)", "Total workout duration (min)"),
    ("Workout Calories (cal)", "Total workout calories (cal)"),
    ("Max Workout Strain", "Max workout strain"),
]
METRICS = {label: col for label, col in METRIC_CANDIDATES if col in daily.columns}
RECOVERY_COL = METRICS.get("Recovery Score (%)")

# WHOOP's own recovery bands: red/yellow/green at the 34% and 67% cutoffs.
RECOVERY_COLORS = {"low": "#E5484D", "medium": "#F5C518", "high": "#00D90B"}


def recovery_band(value):
    if value < 34:
        return "low"
    if value < 67:
        return "medium"
    return "high"


def recovery_bar_colors(values):
    return [RECOVERY_COLORS[recovery_band(v)] for v in values]


EARLIEST_DATE = daily["Cycle start time"].min().normalize()
LATEST_DATE = daily["Cycle start time"].max().normalize()

DATE_PRESETS = ["Last 7 Days", "Last 30 Days", "Last 90 Days", "Last 365 Days", "All Time", "Custom Range"]


def date_range_from_preset(preset, custom_start=None, custom_end=None):
    """Return (start, end) timestamps. Presets are relative to the latest
    observation in the dataset, not today's real-world date."""
    end = LATEST_DATE
    if preset == "Last 7 Days":
        start = end - pd.Timedelta(days=6)
    elif preset == "Last 30 Days":
        start = end - pd.Timedelta(days=29)
    elif preset == "Last 90 Days":
        start = end - pd.Timedelta(days=89)
    elif preset == "Last 365 Days":
        start = end - pd.Timedelta(days=364)
    elif preset == "All Time":
        start = EARLIEST_DATE
    else:  # Custom Range
        start, end = pd.Timestamp(custom_start), pd.Timestamp(custom_end)
    return start, end


def date_range_picker(key_prefix):
    """Shared date-range widget used by Trends and Custom Chart Builder."""
    preset = st.selectbox("Date Range", DATE_PRESETS, index=4, key=f"{key_prefix}_preset")
    if preset == "Custom Range":
        c1, c2 = st.columns(2)
        custom_start = c1.date_input("Start", value=EARLIEST_DATE.date(), key=f"{key_prefix}_start")
        custom_end = c2.date_input("End", value=LATEST_DATE.date(), key=f"{key_prefix}_end")
        return date_range_from_preset(preset, custom_start, custom_end)
    return date_range_from_preset(preset)


def filter_by_date(df, start, end, date_col="Cycle start time"):
    mask = (df[date_col] >= start) & (df[date_col] <= end + pd.Timedelta(days=1))
    return df.loc[mask]


# ---------------------------------------------------------------- Section 1
def section_overview():
    st.header("Overview")
    st.caption("Summary statistics for the metrics available in your WHOOP export.")

    def trend_chart(label, col_name, df):
        series = df[["Cycle start time", col_name]].dropna().sort_values("Cycle start time")
        fig = go.Figure()
        if col_name == RECOVERY_COL:
            # Shaded red/yellow/green bands instead of colored bars, which turned into
            # a muddy block once many days were squeezed into the chart width.
            fig.add_hrect(y0=0, y1=34, fillcolor=RECOVERY_COLORS["low"], opacity=0.15, line_width=0)
            fig.add_hrect(y0=34, y1=67, fillcolor=RECOVERY_COLORS["medium"], opacity=0.15, line_width=0)
            fig.add_hrect(y0=67, y1=100, fillcolor=RECOVERY_COLORS["high"], opacity=0.15, line_width=0)
            fig.add_trace(go.Scatter(x=series["Cycle start time"], y=series[col_name], mode="lines+markers",
                                      line=dict(color="#CCCCCC", width=1),
                                      marker=dict(color=recovery_bar_colors(series[col_name]), size=5)))
        else:
            fig.add_trace(go.Scatter(x=series["Cycle start time"], y=series[col_name], mode="lines+markers"))
        fig.update_layout(title=label, template="plotly_dark", height=250,
                           margin=dict(l=10, r=10, t=40, b=10), showlegend=False)
        return fig

    c1, c2 = st.columns(2)
    start_date = c1.date_input("Start date", value=EARLIEST_DATE.date(),
                                min_value=EARLIEST_DATE.date(), max_value=LATEST_DATE.date())
    end_date = c2.date_input("End date", value=LATEST_DATE.date(),
                              min_value=EARLIEST_DATE.date(), max_value=LATEST_DATE.date())
    if start_date > end_date:
        st.error("Start date must be before end date.")
        return

    start, end = pd.Timestamp(start_date), pd.Timestamp(end_date)
    period = filter_by_date(daily, start, end)
    if period.empty:
        st.warning("No data in this date range.")
        return

    # Preceding period of the same length, for the "change" comparison.
    period_days = (end - start).days + 1
    prev_end = start - pd.Timedelta(days=1)
    prev_start = prev_end - pd.Timedelta(days=period_days - 1)
    prev_period = filter_by_date(daily, prev_start, prev_end)

    cols = st.columns(3)
    for i, (label, col_name) in enumerate(METRICS.items()):
        series = period[col_name].dropna()
        if series.empty:
            continue
        avg = series.mean()
        ordered = period.sort_values("Cycle start time")[col_name].dropna()
        latest_val = ordered.iloc[-1] if not ordered.empty else None

        delta = None
        if not prev_period.empty:
            prev_avg = prev_period[col_name].dropna().mean()
            if pd.notna(prev_avg):
                delta = avg - prev_avg

        with cols[i % 3]:
            st.metric(
                label=label,
                value=f"{avg:.1f}",
                delta=f"{delta:+.1f} vs prior period" if delta is not None else None,
            )
            latest_text = f"{latest_val:.1f}" if latest_val is not None else "N/A"
            dot = ""
            if col_name == RECOVERY_COL and latest_val is not None:
                dot = {"low": " 🔴", "medium": " 🟡", "high": " 🟢"}[recovery_band(latest_val)]
            st.caption(f"Latest: {latest_text}{dot}  |  Min: {series.min():.1f}  |  Max: {series.max():.1f}")

    st.subheader("Trends for the Selected Period")
    highlight_metrics = [m for m in ["Recovery Score (%)", "Day Strain", "Sleep Performance (%)"]
                          if m in METRICS]
    for label in highlight_metrics:
        st.plotly_chart(trend_chart(label, METRICS[label], period), use_container_width=True)


# ---------------------------------------------------------------- Section 2
def section_trends():
    st.header("Historical Trends")

    label = st.selectbox("Metric", list(METRICS.keys()))
    col_name = METRICS[label]

    view = st.selectbox("View", ["Daily", "Weekly Average", "Monthly Average",
                                  "7-Day Moving Average", "30-Day Moving Average"])
    show_avg_line = st.checkbox("Show historical average reference line")
    show_trendline = st.checkbox("Show trend line")
    start, end = date_range_picker("trends")

    plot_df = filter_by_date(daily, start, end)[["Cycle start time", col_name]].dropna()
    plot_df = plot_df.sort_values("Cycle start time")
    if plot_df.empty:
        st.warning("No data in this range.")
        return

    if view == "Daily":
        x, y = plot_df["Cycle start time"], plot_df[col_name]
    elif view == "Weekly Average":
        resampled = plot_df.set_index("Cycle start time")[col_name].resample("W").mean().dropna()
        x, y = resampled.index, resampled.values
    elif view == "Monthly Average":
        resampled = plot_df.set_index("Cycle start time")[col_name].resample("ME").mean().dropna()
        x, y = resampled.index, resampled.values
    elif view == "7-Day Moving Average":
        x = plot_df["Cycle start time"]
        y = plot_df[col_name].rolling(7, min_periods=1).mean()
    else:  # 30-Day Moving Average
        x = plot_df["Cycle start time"]
        y = plot_df[col_name].rolling(30, min_periods=1).mean()

    fig = go.Figure()
    if col_name == RECOVERY_COL:
        # Recovery gets WHOOP's own red/yellow/green bands instead of a plain line.
        fig.add_trace(go.Bar(x=x, y=y, marker_color=recovery_bar_colors(y), name=label))
    else:
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name=label))
    if show_trendline:
        # Linear fit via numpy (no statsmodels dependency needed).
        x_numeric = pd.to_datetime(pd.Series(x)).map(pd.Timestamp.toordinal)
        coeffs = np.polyfit(x_numeric, y, 1)
        trend_y = np.polyval(coeffs, x_numeric)
        fig.add_trace(go.Scatter(x=x, y=trend_y, mode="lines", name="Trend",
                                  line=dict(color="white", dash="dot")))
    if show_avg_line:
        historical_avg = daily[col_name].mean()
        fig.add_hline(y=historical_avg, line_dash="dash", line_color="orange",
                      annotation_text=f"All-time average: {historical_avg:.1f}")
    fig.update_layout(title=f"{label} Over Time", xaxis_title="Date", yaxis_title=label,
                       template="plotly_dark", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------- Section 3
def section_custom_chart():
    st.header("Custom Chart Builder")

    selected_labels = st.multiselect("Metrics", list(METRICS.keys()), default=[list(METRICS.keys())[0]])
    chart_type = st.selectbox("Chart Type", ["Line", "Bar", "Scatter", "Histogram", "Box Plot"])
    start, end = date_range_picker("custom")
    freq = st.selectbox("Frequency", ["Daily", "Weekly", "Monthly"])
    show_ma = st.checkbox("Overlay 7-day moving average (single-metric Line charts only)")

    if not selected_labels:
        st.info("Pick at least one metric.")
        return

    cols_needed = [METRICS[l] for l in selected_labels]
    plot_df = filter_by_date(daily, start, end)[["Cycle start time"] + cols_needed]
    plot_df = plot_df.dropna(how="all", subset=cols_needed).sort_values("Cycle start time")
    if plot_df.empty:
        st.warning("No data in this range.")
        return

    freq_code = {"Daily": None, "Weekly": "W", "Monthly": "ME"}[freq]
    if freq_code:
        plot_df = (plot_df.set_index("Cycle start time")[cols_needed]
                   .resample(freq_code).mean().dropna(how="all").reset_index())

    if chart_type == "Scatter":
        if len(selected_labels) != 2:
            st.warning("Scatter plot needs exactly 2 metrics.")
            return
        x_col, y_col = cols_needed
        fig = px.scatter(plot_df, x=x_col, y=y_col, template="plotly_dark",
                          title=f"{selected_labels[0]} vs {selected_labels[1]}")
        fig.update_layout(xaxis_title=selected_labels[0], yaxis_title=selected_labels[1])

    elif chart_type in ("Histogram", "Box Plot"):
        if len(selected_labels) != 1:
            st.warning(f"{chart_type} shows one metric at a time — using the first one selected.")
        col = cols_needed[0]
        if chart_type == "Histogram":
            fig = px.histogram(plot_df, x=col, template="plotly_dark",
                                title=f"Distribution of {selected_labels[0]}")
        else:
            fig = px.box(plot_df, y=col, template="plotly_dark", title=f"{selected_labels[0]} Box Plot")

    else:  # Line or Bar
        plot_fn = px.line if chart_type == "Line" else px.bar
        if len(selected_labels) == 1:
            col = cols_needed[0]
            fig = plot_fn(plot_df, x="Cycle start time", y=col, template="plotly_dark",
                           title=f"{selected_labels[0]} Over Time")
            fig.update_layout(xaxis_title="Date", yaxis_title=selected_labels[0])
            if show_ma and chart_type == "Line":
                ma = plot_df[col].rolling(7, min_periods=1).mean()
                fig.add_trace(go.Scatter(x=plot_df["Cycle start time"], y=ma,
                                          name="7-day avg", line=dict(dash="dash")))
        elif len(selected_labels) == 2:
            # Different units -> dual y-axis instead of squashing one series flat.
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            trace_fn = go.Scatter if chart_type == "Line" else go.Bar
            fig.add_trace(trace_fn(x=plot_df["Cycle start time"], y=plot_df[cols_needed[0]],
                                    name=selected_labels[0]), secondary_y=False)
            fig.add_trace(trace_fn(x=plot_df["Cycle start time"], y=plot_df[cols_needed[1]],
                                    name=selected_labels[1]), secondary_y=True)
            fig.update_yaxes(title_text=selected_labels[0], secondary_y=False)
            fig.update_yaxes(title_text=selected_labels[1], secondary_y=True)
            fig.update_layout(title=f"{selected_labels[0]} vs {selected_labels[1]}",
                               xaxis_title="Date", template="plotly_dark")
        else:
            # 3+ metrics on mixed units -> standardize to z-scores on one axis.
            fig = go.Figure()
            for lbl, col in zip(selected_labels, cols_needed):
                z = (plot_df[col] - plot_df[col].mean()) / plot_df[col].std()
                mode = "lines" if chart_type == "Line" else "markers"
                fig.add_trace(go.Scatter(x=plot_df["Cycle start time"], y=z, name=lbl, mode=mode))
            fig.update_layout(title="Standardized Comparison (z-score)", xaxis_title="Date",
                               yaxis_title="Standardized value", template="plotly_dark")

    st.plotly_chart(fig, use_container_width=True)
    html_bytes = fig.to_html(full_html=True).encode("utf-8")
    st.download_button("Export chart as HTML", data=html_bytes, file_name="chart.html", mime="text/html")


# ---------------------------------------------------------------- Section 4
def section_comparison():
    st.header("Metric Comparison & Correlation")

    labels = list(METRICS.keys())
    c1, c2 = st.columns(2)
    x_label = c1.selectbox("Metric X", labels, index=0)
    y_label = c2.selectbox("Metric Y", labels, index=min(1, len(labels) - 1))
    shift_next_day = st.checkbox(
        "Compare Metric Y from the following day (e.g. today's strain vs tomorrow's recovery)")

    x_col, y_col = METRICS[x_label], METRICS[y_label]
    ordered = daily[["Cycle start time", x_col, y_col]].sort_values("Cycle start time").copy()

    if shift_next_day:
        # WHOOP cycles run roughly 19-25 hours, not a clean 24, so "next day"
        # means the next cycle in sequence rather than exactly +24 hours.
        ordered["y_value"] = ordered[y_col].shift(-1)
        y_title = f"{y_label} (next day)"
    else:
        ordered["y_value"] = ordered[y_col]
        y_title = y_label

    pair_df = ordered.dropna(subset=[x_col, "y_value"])
    n = len(pair_df)
    if n < 2:
        st.warning("Not enough paired observations to compare these metrics.")
        return

    corr = pair_df[x_col].corr(pair_df["y_value"])

    fig = px.scatter(pair_df, x=x_col, y="y_value", template="plotly_dark",
                      labels={x_col: x_label, "y_value": y_title},
                      title=f"{x_label} vs {y_title}")
    # Linear trendline via numpy, so we don't need the statsmodels dependency.
    coeffs = np.polyfit(pair_df[x_col], pair_df["y_value"], 1)
    trend_x = np.linspace(pair_df[x_col].min(), pair_df[x_col].max(), 50)
    trend_y = np.polyval(coeffs, trend_x)
    fig.add_trace(go.Scatter(x=trend_x, y=trend_y, mode="lines", name="Trend",
                              line=dict(color="orange", dash="dash")))
    st.plotly_chart(fig, use_container_width=True)

    m1, m2 = st.columns(2)
    m1.metric("Pearson correlation (r)", f"{corr:.2f}")
    m2.metric("Paired observations", n)

    st.caption(
        "Correlation (r) ranges from -1 to 1. Values near 0 mean little relationship; "
        "values near +1 or -1 mean a strong relationship. **Correlation does not imply "
        "causation** — a strong r here only shows the two metrics move together, not "
        "that one causes the other."
    )

    st.subheader("Correlation Heatmap")
    heatmap_labels = st.multiselect("Metrics to include", labels, default=labels[: min(6, len(labels))])
    if len(heatmap_labels) >= 2:
        heatmap_cols = [METRICS[l] for l in heatmap_labels]
        corr_matrix = daily[heatmap_cols].corr()
        corr_matrix.index = heatmap_labels
        corr_matrix.columns = heatmap_labels
        fig2 = px.imshow(corr_matrix, text_auto=".2f", color_continuous_scale="RdBu_r",
                          zmin=-1, zmax=1, template="plotly_dark", title="Correlation Heatmap")
        st.plotly_chart(fig2, use_container_width=True)


# ---------------------------------------------------------------- Section 5
def section_explorer():
    st.header("Data Explorer")

    table_map = {
        "Daily Summary (merged)": daily,
        "Physiological Cycles": raw["physiological_cycles"],
        "Sleeps": raw["sleeps"],
        "Workouts": raw["workouts"],
        "Journal Entries": raw["journal_entries"],
    }
    table_name = st.selectbox("Dataset", list(table_map.keys()))
    df = table_map[table_name]
    date_col = "Cycle start time"

    c1, c2 = st.columns(2)
    start_date = c1.date_input("Start date", value=df[date_col].min().date(), key="explorer_start")
    end_date = c2.date_input("End date", value=df[date_col].max().date(), key="explorer_end")
    filtered = filter_by_date(df, pd.Timestamp(start_date), pd.Timestamp(end_date), date_col)

    columns = st.multiselect("Columns to show", list(filtered.columns), default=list(filtered.columns))
    display_df = filtered[columns] if columns else filtered

    st.dataframe(display_df, use_container_width=True)
    st.caption(f"{len(display_df)} rows")

    st.subheader("Descriptive Statistics")
    st.dataframe(display_df.describe(), use_container_width=True)

    st.subheader("Missing Observations")
    missing = display_df.isnull().sum()
    missing = missing[missing > 0]
    if missing.empty:
        st.success("No missing values in the selected columns/range.")
    else:
        st.dataframe(missing.rename("Missing count"), use_container_width=True)

    csv_bytes = display_df.to_csv(index=False).encode("utf-8")
    st.download_button("Export filtered data as CSV", data=csv_bytes,
                        file_name=f"{table_name.lower().replace(' ', '_').replace('(', '').replace(')', '')}.csv",
                        mime="text/csv")


# ---------------------------------------------------------------- Navigation
# Simple generic pulse-icon logo (not WHOOP's actual trademarked logo).
st.sidebar.markdown(
    """
    <div style="display:flex; align-items:center; gap:10px; margin-bottom:8px;">
        <svg width="36" height="36" viewBox="0 0 40 40">
            <circle cx="20" cy="20" r="18" fill="none" stroke="#00F19F" stroke-width="3"/>
            <polyline points="8,20 14,20 17,10 22,30 25,20 32,20" fill="none"
                      stroke="#00F19F" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        <span style="font-size:1.4rem; font-weight:700;">WHOOP Dashboard</span>
    </div>
    """,
    unsafe_allow_html=True,
)
page = st.sidebar.radio("Navigate", ["Overview", "Historical Trends", "Custom Chart Builder",
                                      "Metric Comparison", "Data Explorer"])
st.sidebar.caption(f"Data: {EARLIEST_DATE.date()} to {LATEST_DATE.date()}")

PAGES = {
    "Overview": section_overview,
    "Historical Trends": section_trends,
    "Custom Chart Builder": section_custom_chart,
    "Metric Comparison": section_comparison,
    "Data Explorer": section_explorer,
}
st.title("WHOOP Dashboard")
PAGES[page]()
