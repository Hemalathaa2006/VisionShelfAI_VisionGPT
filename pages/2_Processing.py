"""Processing page — runs YOLOv8 detection, ByteTrack tracking, and
writes the annotated output video, with a live progress indicator."""

from pathlib import Path

import streamlit as st

from components.cards import section_title
from components.sidebar import render_sidebar_brand
from components.styling import inject_global_css
from config import ANNOTATED_VIDEO_DIR, APP_NAME, FRAME_SAMPLE_STRIDE
from utils.analytics import compute_customer_analytics
from utils.heatmap import generate_heatmap_image, heatmap_summary_stats
from utils.pipeline import process_video
from utils.shelf import compute_shelf_stats
from utils.state import init_session_state
from utils.zones import compute_zone_stats, generate_zone_map_image
from config import HEATMAP_DIR, BLINDZONE_DIR

st.set_page_config(page_title=f"Processing — {APP_NAME}", page_icon="⚙️", layout="wide")
init_session_state()
inject_global_css()
render_sidebar_brand()

section_title("⚙️", "Video Processing", "Person detection, multi-object tracking, heatmap and blind-zone generation")

if not st.session_state.get("video_path"):
    st.warning("No video uploaded yet.")
    if st.button("⬅️ Go to Upload"):
        st.switch_page("pages/1_Upload_Video.py")
    st.stop()

video_path = st.session_state["video_path"]
video_filename = st.session_state["video_filename"]

if st.session_state.get("processing_result") is not None:
    st.success("This video has already been processed.")
    result = st.session_state["processing_result"]
    st.write(
        f"**{result.total_unique_customers}** unique customers tracked across "
        f"**{result.frames_analyzed}** analyzed frames."
    )
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Re-process this video"):
            st.session_state["processing_result"] = None
            st.rerun()
    with col2:
        if st.button("➡️ Go to Dashboard", type="primary"):
            st.switch_page("pages/3_Dashboard.py")
    st.stop()

st.write(
    "Click **Run Analysis** to detect every person in this clip, track them "
    "frame to frame with ByteTrack, and generate the annotated video, "
    "heatmap and blind-zone map from their real tracked positions."
)

if st.button("▶️ Run Analysis", type="primary"):
    progress_bar = st.progress(0.0, text="Starting analysis...")
    status_box = st.empty()

    def _on_progress(pct: float, message: str):
        progress_bar.progress(pct, text=message)

    safe_stem = Path(video_filename).stem
    output_video_path = str(ANNOTATED_VIDEO_DIR / f"{safe_stem}_annotated.mp4")

    try:
        with st.spinner("Loading YOLOv8 model..."):
            pass  # model loads lazily inside process_video -> CustomerTracker

        result = process_video(
            video_path=video_path,
            output_video_path=output_video_path,
            stride=FRAME_SAMPLE_STRIDE,
            progress_callback=_on_progress,
        )

        progress_bar.progress(0.9, text="Computing traffic zones...")
        zone_stats = compute_zone_stats(result.records, result.process_width, result.process_height)

        progress_bar.progress(0.93, text="Generating heatmap...")
        heatmap_path = str(HEATMAP_DIR / f"{safe_stem}_heatmap.png")
        generate_heatmap_image(result.records, result.reference_frame, heatmap_path)
        heatmap_stats = heatmap_summary_stats(result.records, result.process_width, result.process_height)

        progress_bar.progress(0.96, text="Generating blind-zone map...")
        blindzone_path = str(BLINDZONE_DIR / f"{safe_stem}_blindzones.png")
        generate_zone_map_image(zone_stats, result.reference_frame, blindzone_path)

        progress_bar.progress(0.98, text="Computing customer analytics...")
        customer_analytics = compute_customer_analytics(result.records)

        shelf_stats = compute_shelf_stats(result.records, st.session_state.get("shelves", []))

        st.session_state["processing_result"] = result
        st.session_state["zone_stats"] = zone_stats
        st.session_state["heatmap_path"] = heatmap_path
        st.session_state["heatmap_stats"] = heatmap_stats
        st.session_state["blindzone_path"] = blindzone_path
        st.session_state["customer_analytics"] = customer_analytics
        st.session_state["shelf_stats"] = shelf_stats

        progress_bar.progress(1.0, text="Done!")
        status_box.success(
            f"✅ Analysis complete — {result.total_unique_customers} unique customers tracked "
            f"across {result.frames_analyzed} frames."
        )
        st.balloons()

        if result.total_unique_customers == 0:
            st.warning(
                "No people were detected in this clip. Try a video with clearer "
                "visibility of shoppers, or lower the detection confidence in config.py."
            )

        if st.button("➡️ Go to Dashboard", type="primary"):
            st.switch_page("pages/3_Dashboard.py")

    except ValueError as exc:
        status_box.error(f"⚠️ {exc}")
    except RuntimeError as exc:
        status_box.error(f"⚠️ Model error: {exc}")
    except Exception as exc:  # pragma: no cover - defensive UI guard
        status_box.error(f"⚠️ Processing failed unexpectedly: {exc}")
