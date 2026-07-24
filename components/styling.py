"""Shared visual styling injected into every page."""

import streamlit as st

from config import ACCENT_COLOR, PRIMARY_COLOR, WARN_COLOR


def inject_global_css():
    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

            html, body, [class*="css"] {{
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            }}

            .block-container {{
                padding-top: 2rem;
                padding-bottom: 3rem;
                max-width: 1200px;
            }}

            /* --- Metric cards -------------------------------------------------- */
            div[data-testid="stMetric"] {{
                background: var(--background-color, rgba(127,127,127,0.06));
                border: 1px solid rgba(127,127,127,0.18);
                border-radius: 14px;
                padding: 1rem 1.2rem 0.8rem 1.2rem;
                box-shadow: 0 1px 2px rgba(0,0,0,0.04);
            }}
            div[data-testid="stMetricLabel"] {{
                font-weight: 600;
                opacity: 0.75;
            }}

            /* --- Section headers ------------------------------------------------ */
            .vs-section-title {{
                font-size: 1.35rem;
                font-weight: 700;
                margin: 1.6rem 0 0.6rem 0;
                display: flex;
                align-items: center;
                gap: 0.5rem;
            }}
            .vs-section-sub {{
                opacity: 0.65;
                font-size: 0.92rem;
                margin-bottom: 1rem;
            }}

            /* --- Recommendation / feature cards ---------------------------------- */
            .vs-card {{
                border: 1px solid rgba(127,127,127,0.18);
                border-radius: 14px;
                padding: 1.1rem 1.3rem;
                margin-bottom: 0.9rem;
                background: rgba(127,127,127,0.04);
                transition: transform 0.15s ease, box-shadow 0.15s ease;
            }}
            .vs-card:hover {{
                transform: translateY(-2px);
                box-shadow: 0 6px 18px rgba(0,0,0,0.08);
            }}
            .vs-card-title {{
                font-weight: 700;
                font-size: 1.02rem;
                margin-bottom: 0.3rem;
            }}
            .vs-badge {{
                display: inline-block;
                font-size: 0.72rem;
                font-weight: 700;
                padding: 0.15rem 0.55rem;
                border-radius: 999px;
                margin-left: 0.4rem;
                vertical-align: middle;
            }}
            .vs-badge-high {{ background: {WARN_COLOR}22; color: {WARN_COLOR}; }}
            .vs-badge-medium {{ background: #F79E1B22; color: #B97300; }}
            .vs-badge-low {{ background: {ACCENT_COLOR}22; color: {ACCENT_COLOR}; }}

            /* --- Hero (landing page) --------------------------------------------- */
            .vs-hero {{
                padding: 3.2rem 2.2rem;
                border-radius: 22px;
                background: linear-gradient(135deg, {PRIMARY_COLOR}18 0%, {ACCENT_COLOR}12 100%);
                border: 1px solid rgba(127,127,127,0.15);
                margin-bottom: 2rem;
            }}
            .vs-hero-eyebrow {{
                text-transform: uppercase;
                letter-spacing: 0.12em;
                font-weight: 700;
                font-size: 0.78rem;
                color: {PRIMARY_COLOR};
                margin-bottom: 0.6rem;
            }}
            .vs-hero-title {{
                font-size: 2.6rem;
                font-weight: 800;
                line-height: 1.15;
                margin-bottom: 0.8rem;
            }}
            .vs-hero-title span {{ color: {PRIMARY_COLOR}; }}
            .vs-hero-sub {{
                font-size: 1.08rem;
                opacity: 0.75;
                max-width: 640px;
                margin-bottom: 1.6rem;
            }}

            .vs-feature-card {{
                border: 1px solid rgba(127,127,127,0.18);
                border-radius: 16px;
                padding: 1.4rem 1.3rem;
                height: 100%;
                background: rgba(127,127,127,0.03);
                transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
            }}
            .vs-feature-card:hover {{
                transform: translateY(-4px);
                border-color: {PRIMARY_COLOR}66;
                box-shadow: 0 10px 24px rgba(0,0,0,0.10);
            }}
            .vs-feature-icon {{ font-size: 1.6rem; margin-bottom: 0.5rem; }}
            .vs-feature-title {{ font-weight: 700; margin-bottom: 0.3rem; }}
            .vs-feature-desc {{ font-size: 0.88rem; opacity: 0.7; line-height: 1.45; }}

            .vs-pill {{
                display: inline-block;
                font-size: 0.75rem;
                font-weight: 600;
                padding: 0.25rem 0.7rem;
                border-radius: 999px;
                background: {PRIMARY_COLOR}18;
                color: {PRIMARY_COLOR};
                margin: 0.15rem 0.25rem 0.15rem 0;
            }}

            footer {{visibility: hidden;}}
        </style>
        """,
        unsafe_allow_html=True,
    )
