"""
VisionShelf AI — application entry point.

Renders the landing/hero page and wires up the sidebar. Streamlit
automatically discovers everything in `pages/` and builds the multi-page
navigation from it.
"""

import streamlit as st

from components.cards import feature_card
from components.sidebar import render_sidebar_brand
from components.styling import inject_global_css
from config import APP_NAME, APP_TAGLINE
from utils.state import init_session_state

st.set_page_config(
    page_title=f"{APP_NAME} — {APP_TAGLINE}",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
inject_global_css()
render_sidebar_brand()

# ---------------------------------------------------------------------------
# Hero section
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="vs-hero">
        <div class="vs-hero-eyebrow">Computer Vision for Retail</div>
        <div class="vs-hero-title">Find every <span>blind spot</span><br>your store didn't know it had.</div>
        <div class="vs-hero-sub">
            VisionShelf AI turns ordinary CCTV footage into a real customer-traffic
            map — detecting shoppers, tracking their paths, measuring shelf
            engagement, and surfacing AI-written layout recommendations,
            all from the video you already have.
        </div>
        <span class="vs-pill">🎯 YOLOv8 Detection</span>
        <span class="vs-pill">🧭 ByteTrack Tracking</span>
        <span class="vs-pill">🔥 Real Heatmaps</span>
        <span class="vs-pill">🧠 Gemini Recommendations</span>
        <span class="vs-pill">📄 PDF Reports</span>
    </div>
    """,
    unsafe_allow_html=True,
)

col1, col2, col3 = st.columns([1, 1, 1])
with col1:
    if st.button("🚀 Start Analysis", type="primary", use_container_width=True):
        st.switch_page("pages/1_Upload_Video.py")
with col2:
    if st.button("📊 View Dashboard", use_container_width=True):
        st.switch_page("pages/3_Dashboard.py")
with col3:
    if st.button("🏬 Configure Shelves", use_container_width=True):
        st.switch_page("pages/4_Shelf_Analysis.py")

st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Feature grid
# ---------------------------------------------------------------------------
st.markdown('<div class="vs-section-title">How it works</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="vs-section-sub">Five real computer-vision stages, run end to end on your footage.</div>',
    unsafe_allow_html=True,
)

f1, f2, f3, f4, f5 = st.columns(5)
with f1:
    feature_card("📤", "1. Upload Footage", "Drop in an MP4, AVI or MOV clip from any fixed CCTV camera.")
with f2:
    feature_card("🧍", "2. Detect & Track", "YOLOv8 finds every person; ByteTrack keeps a stable ID on them as they move.")
with f3:
    feature_card("🔥", "3. Map Traffic", "A real density heatmap and a blind-zone grid are built from tracked positions.")
with f4:
    feature_card("🏬", "4. Score Shelves", "Draw shelf zones and get dwell time, visits and an engagement ranking.")
with f5:
    feature_card("🧠", "5. Get Recommendations", "Gemini turns the numbers into concrete layout actions, exportable as a PDF.")

st.markdown("<br>", unsafe_allow_html=True)

st.markdown('<div class="vs-section-title">What you get</div>', unsafe_allow_html=True)
g1, g2, g3, g4 = st.columns(4)
with g1:
    feature_card("🎥", "Annotated Video", "Bounding boxes, IDs, trails and a live HUD burned into an exportable MP4.")
with g2:
    feature_card("📈", "Interactive Dashboard", "Plotly-powered metrics, timelines and shelf rankings.")
with g3:
    feature_card("🚨", "Blind Zone Map", "Low-traffic areas outlined in red, ranked by visit percentile.")
with g4:
    feature_card("📄", "PDF Report", "A shareable summary with charts, images and AI recommendations.")

st.markdown("<br><br>", unsafe_allow_html=True)
st.caption("VisionShelf AI analyzes the footage you upload locally — nothing is sent anywhere except the anonymized analytics summary used to generate AI recommendations.")
