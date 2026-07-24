"""Report page — assembles every generated artifact (summary, heatmap,
blind zones, shelf ranking, recommendations) into a downloadable PDF."""

from datetime import datetime
from pathlib import Path

import streamlit as st

from components.cards import section_title
from components.sidebar import render_sidebar_brand
from components.styling import inject_global_css
from config import APP_NAME, REPORTS_DIR
from utils.pdf_report import generate_pdf_report
from utils.state import init_session_state

st.set_page_config(page_title=f"Report — {APP_NAME}", page_icon="📄", layout="wide")
init_session_state()
inject_global_css()
render_sidebar_brand()

section_title("📄", "Export PDF Report", "A shareable summary of everything VisionShelf AI found in this footage.")

if not st.session_state.get("processing_result"):
    st.warning("No analysis available yet. Upload and process a video first.")
    if st.button("⬅️ Go to Upload"):
        st.switch_page("pages/1_Upload_Video.py")
    st.stop()

analytics = st.session_state["customer_analytics"]
shelf_stats = st.session_state.get("shelf_stats") or []
zone_stats = st.session_state["zone_stats"]
recommendations = st.session_state.get("recommendations")

st.markdown("#### Report will include:")
c1, c2, c3, c4 = st.columns(4)
c1.markdown(f"✅ Store summary\n\n✅ {analytics.total_customers} customers analyzed")
c2.markdown(f"{'✅' if st.session_state.get('heatmap_path') else '⬜'} Heatmap image\n\n"
            f"{'✅' if st.session_state.get('blindzone_path') else '⬜'} Blind zone map")
c3.markdown(f"{'✅' if shelf_stats else '⬜'} Shelf ranking ({len(shelf_stats)} shelves)")
c4.markdown(f"{'✅' if recommendations else '⬜'} AI recommendations ({len(recommendations) if recommendations else 0})")

if not recommendations:
    st.info("Tip: generate AI recommendations first so the report includes them.")

if st.button("📄 Generate PDF Report", type="primary"):
    with st.spinner("Assembling report..."):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_stem = Path(st.session_state["video_filename"]).stem
        output_path = str(REPORTS_DIR / f"{safe_stem}_report_{timestamp}.pdf")

        generate_pdf_report(
            output_path=output_path,
            video_filename=st.session_state["video_filename"],
            customer_analytics=analytics,
            shelf_stats=shelf_stats,
            zone_stats=zone_stats,
            recommendations=recommendations,
            heatmap_image_path=st.session_state.get("heatmap_path"),
            blindzone_image_path=st.session_state.get("blindzone_path"),
        )
        st.session_state["pdf_report_path"] = output_path

    st.success("Report generated successfully.")

if st.session_state.get("pdf_report_path") and Path(st.session_state["pdf_report_path"]).exists():
    with open(st.session_state["pdf_report_path"], "rb") as f:
        st.download_button(
            "⬇️ Download PDF Report",
            f,
            file_name=Path(st.session_state["pdf_report_path"]).name,
            mime="application/pdf",
            type="primary",
        )
