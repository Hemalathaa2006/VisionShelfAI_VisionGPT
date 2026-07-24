"""Upload page — accepts a CCTV clip, validates it, and shows a preview
with real technical metadata before the user proceeds to processing."""

from pathlib import Path

import streamlit as st

from components.cards import metric_row, section_title
from components.sidebar import render_sidebar_brand
from components.styling import inject_global_css
from config import APP_NAME, SUPPORTED_VIDEO_FORMATS, UPLOAD_DIR
from utils.state import init_session_state, reset_analysis_state
from utils.video_utils import read_video_metadata, validate_video_file

st.set_page_config(page_title=f"Upload — {APP_NAME}", page_icon="📤", layout="wide")
init_session_state()
inject_global_css()
render_sidebar_brand()

section_title("📤", "Upload CCTV Footage", "Supported formats: " + ", ".join(SUPPORTED_VIDEO_FORMATS).upper())

uploaded_file = st.file_uploader(
    "Drag and drop a video file here",
    type=SUPPORTED_VIDEO_FORMATS,
    accept_multiple_files=False,
)

if uploaded_file is not None:
    save_path = UPLOAD_DIR / uploaded_file.name
    try:
        with open(save_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        validate_video_file(str(save_path), SUPPORTED_VIDEO_FORMATS)
        meta = read_video_metadata(str(save_path))

        if st.session_state.get("video_path") != str(save_path):
            reset_analysis_state()

        st.session_state["video_path"] = str(save_path)
        st.session_state["video_filename"] = uploaded_file.name
        st.session_state["video_metadata"] = meta

        st.success("Video uploaded and validated successfully.")

        col_preview, col_meta = st.columns([2, 1])
        with col_preview:
            st.video(str(save_path))
        with col_meta:
            st.markdown("#### Video Details")
            metric_row([
                ("Resolution", f"{meta.width}×{meta.height}"),
                ("Frame Rate", f"{meta.fps:.1f} fps"),
            ])
            metric_row([
                ("Duration", meta.duration_formatted),
                ("Total Frames", f"{meta.frame_count:,}"),
            ])

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("➡️ Continue to Processing", type="primary"):
            st.switch_page("pages/2_Processing.py")

    except (ValueError, FileNotFoundError) as exc:
        st.error(f"⚠️ {exc}")
        if save_path.exists():
            save_path.unlink(missing_ok=True)
    except Exception as exc:  # pragma: no cover - defensive UI guard
        st.error(f"⚠️ An unexpected error occurred while reading this video: {exc}")

elif st.session_state.get("video_path"):
    st.info("A video is already loaded from a previous step.")
    st.video(st.session_state["video_path"])
    meta = st.session_state["video_metadata"]
    if meta:
        metric_row([
            ("Resolution", f"{meta.width}×{meta.height}"),
            ("Duration", meta.duration_formatted),
            ("Frame Rate", f"{meta.fps:.1f} fps"),
        ])
    if st.button("➡️ Continue to Processing", type="primary"):
        st.switch_page("pages/2_Processing.py")
else:
    st.info("Upload a video to see its resolution, frame rate, duration and a live preview here.")
