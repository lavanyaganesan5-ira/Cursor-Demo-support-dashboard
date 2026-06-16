from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from data.mock_data import CATEGORIES, generate_mock_data


st.set_page_config(
    page_title="Cursor Support Metrics Dashboard",
    page_icon=":bar_chart:",
    layout="wide",
)

DARK_TEMPLATE = "plotly_dark"
BACKGROUND = "#0e1117"
CARD_BACKGROUND = "#171b26"
BORDER = "#2a3042"
ACCENT = "#7c5cff"
TEXT_MUTED = "#aab3c5"
COLOR_SEQUENCE = ["#7c5cff", "#25d0ab", "#ffb86b", "#ff6b8a", "#55a7ff"]


def apply_theme() -> None:
    """Apply a focused dark theme on top of Streamlit defaults."""
    st.markdown(
        f"""
        <style>
            .stApp {{
                background:
                    radial-gradient(circle at top left, rgba(124, 92, 255, 0.16), transparent 34rem),
                    linear-gradient(180deg, #101420 0%, {BACKGROUND} 45%);
                color: #f6f8fb;
            }}
            [data-testid="stSidebar"] {{
                background: #0b0f19;
                border-right: 1px solid {BORDER};
            }}
            [data-testid="stMetric"] {{
                background: linear-gradient(145deg, {CARD_BACKGROUND}, #111622);
                border: 1px solid {BORDER};
                border-radius: 18px;
                padding: 18px 20px;
                box-shadow: 0 14px 32px rgba(0, 0, 0, 0.22);
            }}
            [data-testid="stMetricLabel"] p {{
                color: {TEXT_MUTED};
                font-size: 0.92rem;
            }}
            [data-testid="stMetricValue"] {{
                color: #ffffff;
            }}
            .chart-card {{
                background: rgba(23, 27, 38, 0.78);
                border: 1px solid {BORDER};
                border-radius: 20px;
                padding: 18px 18px 8px 18px;
                box-shadow: 0 14px 32px rgba(0, 0, 0, 0.18);
            }}
            .dashboard-subtitle {{
                color: {TEXT_MUTED};
                font-size: 1.05rem;
                margin-top: -0.6rem;
                margin-bottom: 1.4rem;
            }}
            .stPlotlyChart {{
                background: transparent;
            }}
            div[data-baseweb="select"] > div,
            div[data-baseweb="input"] > div {{
                background-color: #111622;
                border-color: {BORDER};
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data
def load_data() -> pd.DataFrame:
    return generate_mock_data()


def weighted_average(values: pd.Series, weights: pd.Series) -> float:
    if weights.sum() == 0:
        return float(values.mean())
    return float(np.average(values, weights=weights))


def aggregate_daily(data: pd.DataFrame) -> pd.DataFrame:
    daily = (
        data.groupby("date", as_index=False)
        .agg(
            tickets=("tickets", "sum"),
            resolved=("resolved", "sum"),
            open_backlog=("open_backlog", "max"),
        )
        .sort_values("date")
    )

    weighted = (
        data.groupby("date")
        .apply(
            lambda group: pd.Series(
                {
                    "first_response_hours": weighted_average(
                        group["first_response_hours"], group["tickets"]
                    ),
                    "csat": weighted_average(group["csat"], group["tickets"]),
                }
            ),
            include_groups=False,
        )
        .reset_index()
    )

    daily = daily.merge(weighted, on="date")
    daily["running_open"] = daily["open_backlog"]
    daily["running_resolved"] = daily["resolved"].cumsum()
    return daily


def style_chart(fig):
    fig.update_layout(
        template=DARK_TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#edf2f7",
        title_font_size=18,
        title_font_color="#ffffff",
        legend_title_text="",
        margin=dict(l=20, r=20, t=58, b=20),
        colorway=COLOR_SEQUENCE,
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="rgba(170, 179, 197, 0.16)", zeroline=False)
    return fig


def render_chart(fig) -> None:
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    st.plotly_chart(style_chart(fig), use_container_width=True, config={"displayModeBar": False})
    st.markdown("</div>", unsafe_allow_html=True)


apply_theme()
data = load_data()

st.title("Cursor Support Metrics Dashboard")
st.markdown(
    '<p class="dashboard-subtitle">Operational view of support demand, customer sentiment, and response health.</p>',
    unsafe_allow_html=True,
)

min_date = data["date"].min().date()
max_date = data["date"].max().date()

with st.sidebar:
    st.header("Filters")
    selected_range = st.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    selected_categories = st.multiselect(
        "Ticket categories",
        options=CATEGORIES,
        default=CATEGORIES,
    )
    st.caption("Mock data covers the latest 30 days and updates relative to the current date.")

if isinstance(selected_range, tuple) and len(selected_range) == 2:
    start_date, end_date = selected_range
else:
    start_date, end_date = min_date, max_date

if not selected_categories:
    st.warning("Select at least one ticket category to display dashboard metrics.")
    st.stop()

filtered = data[
    (data["date"].dt.date >= start_date)
    & (data["date"].dt.date <= end_date)
    & (data["category"].isin(selected_categories))
].copy()

if filtered.empty:
    st.warning("No support tickets match the selected filters.")
    st.stop()

daily = aggregate_daily(filtered)
total_tickets = int(filtered["tickets"].sum())
avg_csat = weighted_average(filtered["csat"], filtered["tickets"])
avg_response = weighted_average(filtered["first_response_hours"], filtered["tickets"])

metric_one, metric_two, metric_three = st.columns(3)
metric_one.metric("Total Tickets", f"{total_tickets:,}")
metric_two.metric("Avg CSAT", f"{avg_csat:.2f} / 5")
metric_three.metric("Avg First Response", f"{avg_response:.1f} hrs")

st.divider()

left, right = st.columns(2)

with left:
    ticket_volume_fig = px.line(
        daily,
        x="date",
        y="tickets",
        markers=True,
        title="Ticket Volume - Daily Tickets",
        labels={"date": "Date", "tickets": "Tickets"},
    )
    ticket_volume_fig.update_traces(line=dict(width=3, color=ACCENT), marker=dict(size=7))
    render_chart(ticket_volume_fig)

with right:
    weekly = filtered.copy()
    weekly["week"] = weekly["date"].dt.to_period("W").apply(lambda period: period.start_time)
    weekly_csat = (
        weekly.groupby("week")
        .apply(
            lambda group: pd.Series(
                {
                    "csat": weighted_average(group["csat"], group["tickets"]),
                    "tickets": group["tickets"].sum(),
                }
            ),
            include_groups=False,
        )
        .reset_index()
    )
    csat_fig = px.bar(
        weekly_csat,
        x="week",
        y="csat",
        text=weekly_csat["csat"].map(lambda value: f"{value:.2f}"),
        title="CSAT Score - Weekly Average",
        labels={"week": "Week", "csat": "CSAT"},
        color_discrete_sequence=["#25d0ab"],
    )
    csat_fig.update_traces(textposition="outside", marker_line_width=0)
    csat_fig.update_yaxes(range=[0, 5])
    render_chart(csat_fig)

left, right = st.columns(2)

with left:
    response_fig = px.line(
        daily,
        x="date",
        y="first_response_hours",
        markers=True,
        title="Time to First Response - Average Hours by Day",
        labels={"date": "Date", "first_response_hours": "Hours"},
    )
    response_fig.update_traces(line=dict(width=3, color="#55a7ff"), marker=dict(size=7))
    render_chart(response_fig)

with right:
    category_breakdown = (
        filtered.groupby("category", as_index=False)["tickets"]
        .sum()
        .sort_values("tickets", ascending=False)
    )
    category_fig = px.pie(
        category_breakdown,
        names="category",
        values="tickets",
        title="Ticket Category Breakdown",
        hole=0.42,
        color="category",
        color_discrete_sequence=COLOR_SEQUENCE,
    )
    category_fig.update_traces(textposition="inside", textinfo="percent+label")
    render_chart(category_fig)

area_data = daily.melt(
    id_vars="date",
    value_vars=["running_open", "running_resolved"],
    var_name="status",
    value_name="tickets",
)
area_data["status"] = area_data["status"].map(
    {
        "running_open": "Open Backlog",
        "running_resolved": "Resolved Tickets",
    }
)
area_fig = px.area(
    area_data,
    x="date",
    y="tickets",
    color="status",
    title="Open vs Resolved Tickets - Running Total",
    labels={"date": "Date", "tickets": "Tickets", "status": "Status"},
    color_discrete_map={"Open Backlog": "#ff6b8a", "Resolved Tickets": "#25d0ab"},
)
area_fig.update_traces(mode="lines", line=dict(width=2))
render_chart(area_fig)
