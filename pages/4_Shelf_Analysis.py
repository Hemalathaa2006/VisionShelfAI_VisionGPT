"""Shelf Analysis page — lets the user draw shelf polygons on a frame
from the uploaded video, then computes real engagement stats for each."""

import cv2
import numpy as np
import streamlit as st

from components.cards import section_title
from components.sidebar import render_sidebar_brand
from components.styling import inject_global_css
from config import APP_NAME
from utils.shelf import Shelf, compute_shelf_stats, draw_shelves_on_frame, shelf_stats_to_dataframe
from utils.state import init_session_state
from utils.video_utils import frame_generator, read_video_metadata

st.set_page_config(page_title=f"Shelf Analysis — {APP_NAME}", page_icon="🏬", layout="wide")
init_session_state()
inject_global_css()
render_sidebar_brand()

section_title("🏬", "Shelf Configuration", "Define shelf zones on your store floor to measure real engagement — visits, dwell time and returning visitors.")

if not st.session_state.get("video_path"):
    st.warning("Upload a video first so we have a frame to draw shelf zones on.")
    if st.button("⬅️ Go to Upload"):
        st.switch_page("pages/1_Upload_Video.py")
    st.stop()

# --- Reference frame: prefer the processed frame, else grab the first frame --
if st.session_state.get("processing_result"):
    reference_frame = st.session_state["processing_result"].reference_frame
else:
    _, _, reference_frame = next(frame_generator(st.session_state["video_path"], stride=1))

ref_h, ref_w = reference_frame.shape[:2]
rgb_frame = cv2.cvtColor(reference_frame, cv2.COLOR_BGR2RGB)

st.caption(f"Reference frame size: {ref_w} × {ref_h} px — coordinates below are in this frame's pixel space.")

col_canvas, col_form = st.columns([2, 1])

with col_canvas:
    canvas_available = True
    try:
        from streamlit_drawable_canvas import st_canvas
    except ImportError:
        canvas_available = False

    drawn_points = None
    if canvas_available:
        st.markdown("**Draw a shelf polygon** — click to place vertices, double-click to close the shape.")
        canvas_result = st_canvas(
            fill_color="rgba(47, 111, 237, 0.25)",
            stroke_width=2,
            stroke_color="#2F6FED",
            background_image=None,
            update_streamlit=True,
            height=min(ref_h, 520),
            width=min(ref_w, 900),
            drawing_mode="polygon",
            key="shelf_canvas",
            background_color="#00000000",
        )
        st.image(rgb_frame, caption="Reference frame (for coordinate reference)", use_container_width=True)

        if canvas_result.json_data is not None:
            objects = canvas_result.json_data.get("objects", [])
            if objects:
                last = objects[-1]
                pts = last.get("path") or last.get("points")
                if pts:
                    drawn_points = pts
    else:
        st.image(rgb_frame, caption="Reference frame — install `streamlit-drawable-canvas` for interactive drawing.",
                  use_container_width=True)
        st.info(
            "Interactive drawing isn't available in this environment. "
            "Use the manual coordinate form to define shelf polygons instead."
        )

with col_form:
    st.markdown("#### Add a Shelf Zone")
    shelf_name = st.text_input("Shelf name", placeholder="e.g. Shelf A — Snacks")
    st.caption("Enter polygon vertices as `x,y` pairs, one per line (at least 3).")
    default_coords = ""
    coords_text = st.text_area(
        "Polygon vertices",
        value=default_coords,
        placeholder=f"100,150\n300,150\n300,350\n100,350",
        height=140,
    )

    if st.button("➕ Add Shelf", type="primary"):
        points = []
        for line in coords_text.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                x_str, y_str = line.split(",")
                x, y = float(x_str.strip()), float(y_str.strip())
                x = min(max(x, 0), ref_w - 1)
                y = min(max(y, 0), ref_h - 1)
                points.append([x, y])
            except ValueError:
                st.error(f"Could not parse line: '{line}'. Use the format `x,y`.")
                points = []
                break

        if not shelf_name.strip():
            st.error("Please give this shelf a name.")
        elif len(points) < 3:
            st.error("A shelf polygon needs at least 3 vertices.")
        else:
            st.session_state["shelves"].append(Shelf(name=shelf_name.strip(), points=points))
            st.session_state["shelf_stats"] = None  # force recompute
            st.success(f"Added shelf '{shelf_name.strip()}' with {len(points)} vertices.")
            st.rerun()

    st.markdown("---")
    st.markdown("#### Configured Shelves")
    shelves = st.session_state.get("shelves", [])
    if not shelves:
        st.caption("No shelves configured yet.")
    else:
        for i, shelf in enumerate(shelves):
            c1, c2 = st.columns([4, 1])
            c1.write(f"**{shelf.name}** — {len(shelf.points)} points")
            if c2.button("🗑️", key=f"del_{i}"):
                shelves.pop(i)
                st.session_state["shelf_stats"] = None
                st.rerun()

st.markdown("<br>", unsafe_allow_html=True)

if st.session_state.get("shelves"):
    preview = draw_shelves_on_frame(reference_frame, st.session_state["shelves"])
    st.image(cv2.cvtColor(preview, cv2.COLOR_BGR2RGB), caption="Shelf zones overlaid on the reference frame", use_container_width=True)

    if st.session_state.get("processing_result") is not None:
        if st.button("📐 Compute Shelf Engagement", type="primary"):
            with st.spinner("Computing dwell time, visits and engagement scores from tracked positions..."):
                stats = compute_shelf_stats(
                    st.session_state["processing_result"].records,
                    st.session_state["shelves"],
                )
                st.session_state["shelf_stats"] = stats
            st.success("Shelf engagement computed.")

        if st.session_state.get("shelf_stats"):
            df = shelf_stats_to_dataframe(st.session_state["shelf_stats"])
            st.dataframe(df.rename(columns={
                "name": "Shelf", "visitor_count": "Visitors", "avg_dwell_seconds": "Avg Dwell (s)",
                "longest_dwell_seconds": "Longest Dwell (s)", "total_visits": "Total Visits",
                "returning_visitors": "Returning Visitors", "engagement_score": "Engagement Score",
            }), use_container_width=True, hide_index=True)
            if st.button("➡️ View Full Dashboard", type="primary"):
                st.switch_page("pages/3_Dashboard.py")
    else:
        st.info("Process the video on the **Processing** page first, then come back here to compute shelf engagement.")
        if st.button("⚙️ Go to Processing"):
            st.switch_page("pages/2_Processing.py")
else:
    st.info("Add at least one shelf zone above to unlock engagement analysis.")
