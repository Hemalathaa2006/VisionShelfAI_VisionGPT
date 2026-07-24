"""Reusable Streamlit UI components: metric rows, recommendation cards,
section headers and feature cards for the landing page."""

import streamlit as st


def section_title(icon: str, title: str, subtitle: str = ""):
    st.markdown(f'<div class="vs-section-title">{icon} {title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="vs-section-sub">{subtitle}</div>', unsafe_allow_html=True)


def metric_row(metrics: list):
    """metrics: list of (label, value, delta_or_None) tuples."""
    cols = st.columns(len(metrics))
    for col, item in zip(cols, metrics):
        label, value = item[0], item[1]
        delta = item[2] if len(item) > 2 else None
        with col:
            st.metric(label, value, delta=delta)


def recommendation_card(title: str, detail: str, priority: str, index: int):
    badge_class = {
        "High": "vs-badge-high", "Medium": "vs-badge-medium", "Low": "vs-badge-low",
    }.get(priority, "vs-badge-medium")

    st.markdown(
        f"""
        <div class="vs-card">
            <div class="vs-card-title">{index}. {title}
                <span class="vs-badge {badge_class}">{priority} priority</span>
            </div>
            <div>{detail}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def feature_card(icon: str, title: str, desc: str):
    st.markdown(
        f"""
        <div class="vs-feature-card">
            <div class="vs-feature-icon">{icon}</div>
            <div class="vs-feature-title">{title}</div>
            <div class="vs-feature-desc">{desc}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
