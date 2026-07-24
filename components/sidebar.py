"""Sidebar branding shown consistently across every page."""

import streamlit as st

from config import APP_NAME, APP_TAGLINE


def render_sidebar_brand():
    with st.sidebar:
        st.markdown(
            f"""
            <div style="padding: 0.4rem 0 1rem 0;">
                <div style="font-size:1.35rem; font-weight:800;">🛍️ {APP_NAME}</div>
                <div style="font-size:0.78rem; opacity:0.6;">{APP_TAGLINE}</div>
            </div>
            <hr style="margin: 0.2rem 0 1rem 0; opacity:0.15;">
            """,
            unsafe_allow_html=True,
        )

        state = st.session_state
        if state.get("processing_result") is not None:
            st.success("✅ Video analyzed", icon="✅")
            st.caption(f"📹 {state.get('video_filename', 'video')}")
            st.caption(f"👥 {state['processing_result'].total_unique_customers} customers tracked")
        else:
            st.info("Upload a video to begin", icon="📤")

        st.markdown("<div style='margin-top:1.2rem; opacity:0.5; font-size:0.75rem;'>"
                     "Built for retail teams who want to see what the "
                     "cameras already know.</div>", unsafe_allow_html=True)
