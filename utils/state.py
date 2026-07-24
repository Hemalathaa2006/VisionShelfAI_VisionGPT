"""
Central session-state schema.

Streamlit re-runs the whole script on every interaction, so anything
that must survive between pages (the uploaded video path, processing
results, shelf configuration, generated recommendations...) is kept in
`st.session_state` with a single source of truth defined here.
"""

import streamlit as st

_DEFAULTS = {
    "video_path": None,
    "video_filename": None,
    "video_metadata": None,
    "processing_result": None,      # utils.pipeline.ProcessingResult
    "shelves": [],                  # list[utils.shelf.Shelf]
    "shelf_stats": None,            # list[utils.shelf.ShelfStats]
    "zone_stats": None,             # list[utils.zones.ZoneStats]
    "customer_analytics": None,     # utils.analytics.CustomerAnalytics
    "heatmap_path": None,
    "heatmap_stats": None,
    "blindzone_path": None,
    "recommendations": None,        # list[utils.gemini_client.Recommendation]
    "recommendations_error": None,
    "pdf_report_path": None,
}


def init_session_state():
    for key, default in _DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default


def reset_analysis_state():
    """Clear everything downstream of a fresh upload, keeping the video
    itself in place."""
    for key in ("processing_result", "shelf_stats", "zone_stats",
                "customer_analytics", "heatmap_path", "heatmap_stats",
                "blindzone_path", "recommendations", "recommendations_error",
                "pdf_report_path"):
        st.session_state[key] = _DEFAULTS[key]


def has_processed_video() -> bool:
    return st.session_state.get("processing_result") is not None
