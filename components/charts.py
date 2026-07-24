"""Plotly chart factory functions. Every chart is built directly from a
pandas DataFrame produced by the analytics modules — nothing here
generates or assumes data of its own."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from config import ACCENT_COLOR, PRIMARY_COLOR, WARN_COLOR

_TEMPLATE = "plotly_white"


def shelf_ranking_bar(shelf_df: pd.DataFrame):
    if shelf_df.empty:
        return None
    fig = px.bar(
        shelf_df.sort_values("engagement_score"),
        x="engagement_score", y="name", orientation="h",
        color="engagement_score", color_continuous_scale=[WARN_COLOR, "#F79E1B", ACCENT_COLOR],
        labels={"engagement_score": "Engagement Score", "name": "Shelf"},
        title="Shelf Engagement Ranking",
    )
    fig.update_layout(template=_TEMPLATE, coloraxis_showscale=False, height=380)
    return fig


def zone_traffic_bar(zone_df: pd.DataFrame):
    if zone_df.empty:
        return None
    df = zone_df.copy()
    df["status"] = df["is_blind_zone"].map({True: "Blind Zone", False: "Active Zone"})
    fig = px.bar(
        df.sort_values("unique_visits"),
        x="unique_visits", y="zone_id", orientation="h", color="status",
        color_discrete_map={"Blind Zone": WARN_COLOR, "Active Zone": ACCENT_COLOR},
        labels={"unique_visits": "Unique Visitors", "zone_id": "Zone"},
        title="Zone Traffic Distribution",
    )
    fig.update_layout(template=_TEMPLATE, height=380)
    return fig


def traffic_timeline_line(timeline_df: pd.DataFrame):
    if timeline_df.empty:
        return None
    fig = px.line(
        timeline_df, x="bucket_start", y="unique_customers", markers=True,
        labels={"bucket_start": "Time (s)", "unique_customers": "Active Customers"},
        title="Customer Traffic Timeline",
    )
    fig.update_traces(line_color=PRIMARY_COLOR)
    fig.update_layout(template=_TEMPLATE, height=340)
    return fig


def shelf_visits_pie(shelf_df: pd.DataFrame):
    if shelf_df.empty or shelf_df["total_visits"].sum() == 0:
        return None
    fig = px.pie(
        shelf_df, names="name", values="total_visits", hole=0.45,
        title="Share of Total Shelf Visits",
    )
    fig.update_layout(template=_TEMPLATE, height=360)
    return fig


def dwell_time_bar(shelf_df: pd.DataFrame):
    if shelf_df.empty:
        return None
    fig = px.bar(
        shelf_df.sort_values("avg_dwell_seconds"),
        x="avg_dwell_seconds", y="name", orientation="h",
        labels={"avg_dwell_seconds": "Avg Dwell Time (s)", "name": "Shelf"},
        title="Average Dwell Time by Shelf", color_discrete_sequence=[PRIMARY_COLOR],
    )
    fig.update_layout(template=_TEMPLATE, height=380)
    return fig


def popular_routes_bar(routes_df: pd.DataFrame):
    if routes_df.empty:
        return None
    df = routes_df.copy()
    df["route"] = df["from_zone"] + " → " + df["to_zone"]
    fig = px.bar(
        df.sort_values("count"), x="count", y="route", orientation="h",
        labels={"count": "Transitions", "route": "Route"},
        title="Most Popular Customer Routes", color_discrete_sequence=[ACCENT_COLOR],
    )
    fig.update_layout(template=_TEMPLATE, height=340)
    return fig


def occupancy_gauge(peak_count: int, total_customers: int):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=peak_count,
        number={"suffix": " people"},
        title={"text": "Peak Concurrent Occupancy"},
        gauge={
            "axis": {"range": [0, max(total_customers, peak_count, 1)]},
            "bar": {"color": PRIMARY_COLOR},
        },
    ))
    fig.update_layout(template=_TEMPLATE, height=280)
    return fig
