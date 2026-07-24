"""Main dashboard — metrics, heatmap, blind zones, shelf ranking and
traffic charts, all rendered from the session's real analysis results."""

import streamlit as st

from components.cards import metric_row, section_title
from components.charts import (
    dwell_time_bar,
    occupancy_gauge,
    popular_routes_bar,
    shelf_ranking_bar,
    shelf_visits_pie,
    traffic_timeline_line,
    zone_traffic_bar,
)
from components.sidebar import render_sidebar_brand
from components.styling import inject_global_css
from config import APP_NAME
from utils.analytics import compute_popular_routes, compute_traffic_timeline
from utils.shelf import shelf_stats_to_dataframe
from utils.state import init_session_state
from utils.zones import zone_stats_to_dataframe

st.set_page_config(page_title=f"Dashboard — {APP_NAME}", page_icon="📊", layout="wide")
init_session_state()
inject_global_css()
render_sidebar_brand()

section_title("📊", "Analytics Dashboard", "Every number below comes directly from this video's tracked customer data.")

if not st.session_state.get("processing_result"):
    st.warning("No analysis available yet. Upload and process a video first.")
    if st.button("⬅️ Go to Upload"):
        st.switch_page("pages/1_Upload_Video.py")
    st.stop()

result = st.session_state["processing_result"]
analytics = st.session_state["customer_analytics"]
zone_stats = st.session_state["zone_stats"]
shelf_stats = st.session_state.get("shelf_stats") or []
heatmap_stats = st.session_state.get("heatmap_stats") or {}

# --- Top-level metrics -------------------------------------------------------
metric_row([
    ("Total Customers", analytics.total_customers),
    ("Avg Stay Time", f"{analytics.avg_stay_seconds:.1f}s"),
    ("Peak Traffic", f"{analytics.peak_traffic_count} people"),
    ("Avg Speed", f"{analytics.avg_speed_px_per_sec:.1f} px/s"),
])
metric_row([
    ("Frames Analyzed", f"{analytics.total_frames_analyzed:,}"),
    ("Avg Zones Visited", f"{analytics.visit_frequency:.1f}"),
    ("Heatmap Coverage", f"{heatmap_stats.get('coverage_pct', 0):.1f}%"),
    ("Blind Zones Found", sum(1 for z in zone_stats if z.is_blind_zone)),
])

st.markdown("<br>", unsafe_allow_html=True)

# --- Heatmap + blind zone maps ------------------------------------------------
tab_heat, tab_blind, tab_video = st.tabs(["🔥 Foot Traffic Heatmap", "🚨 Blind Zone Map", "🎥 Annotated Video"])

with tab_heat:
    if st.session_state.get("heatmap_path"):
        st.image(st.session_state["heatmap_path"], use_container_width=True,
                  caption="Density built from real tracked foot positions (Gaussian-blurred, JET colormap).")
    else:
        st.info("Heatmap not yet generated.")

with tab_blind:
    if st.session_state.get("blindzone_path"):
        st.image(st.session_state["blindzone_path"], use_container_width=True,
                  caption="Red outlines mark zones at or below the low-traffic percentile threshold.")
        blind = [z for z in zone_stats if z.is_blind_zone]
        if blind:
            st.warning(
                "Low-traffic zones detected: " + ", ".join(f"**{z.zone_id}** ({z.unique_visits} visits)" for z in blind)
            )
    else:
        st.info("Blind zone map not yet generated.")

with tab_video:
    if result.annotated_video_path:
        st.video(result.annotated_video_path)
        with open(result.annotated_video_path, "rb") as f:
            st.download_button("⬇️ Download Annotated Video", f, file_name="visionshelf_annotated.mp4",
                                mime="video/mp4")

st.markdown("<br>", unsafe_allow_html=True)

# --- Charts row 1: zone traffic + occupancy gauge -----------------------------
col1, col2 = st.columns([2, 1])
with col1:
    zone_df = zone_stats_to_dataframe(zone_stats)
    fig = zone_traffic_bar(zone_df)
    if fig:
        st.plotly_chart(fig, use_container_width=True)
with col2:
    fig = occupancy_gauge(analytics.peak_traffic_count, analytics.total_customers)
    st.plotly_chart(fig, use_container_width=True)

# --- Charts row 2: timeline -----------------------------------------------------
timeline_df = compute_traffic_timeline(result.records)
fig = traffic_timeline_line(timeline_df)
if fig:
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Not enough tracked data to build a traffic timeline yet.")

# --- Shelf analytics (if configured) --------------------------------------------
section_title("🏬", "Shelf Engagement", "Configure shelf polygons on the Shelf Analysis page to populate this section.")

if shelf_stats:
    shelf_df = shelf_stats_to_dataframe(shelf_stats)
    col1, col2 = st.columns(2)
    with col1:
        fig = shelf_ranking_bar(shelf_df)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = dwell_time_bar(shelf_df)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        fig = shelf_visits_pie(shelf_df)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No shelf visits recorded yet.")
    with col4:
        routes_df = compute_popular_routes(result.records)
        fig = popular_routes_bar(routes_df)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Not enough movement data to derive popular routes.")

    with st.expander("📋 Full Shelf Ranking Table"):
        st.dataframe(shelf_df.rename(columns={
            "name": "Shelf", "visitor_count": "Visitors", "avg_dwell_seconds": "Avg Dwell (s)",
            "longest_dwell_seconds": "Longest Dwell (s)", "total_visits": "Total Visits",
            "returning_visitors": "Returning Visitors", "engagement_score": "Engagement Score",
        }), use_container_width=True, hide_index=True)
else:
    st.info("No shelves configured yet — head to **Shelf Analysis** to draw shelf zones and unlock this section.")
    if st.button("🏬 Configure Shelves"):
        st.switch_page("pages/4_Shelf_Analysis.py")

st.markdown("<br>", unsafe_allow_html=True)
col_a, col_b = st.columns(2)
with col_a:
    if st.button("🧠 Generate AI Recommendations", type="primary", use_container_width=True):
        st.switch_page("pages/5_Recommendations.py")
with col_b:
    if st.button("📄 Export PDF Report", use_container_width=True):
        st.switch_page("pages/6_Report.py")
