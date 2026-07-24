"""
Professional PDF report generation using ReportLab.

Pulls together the store summary, heatmap image, blind-zone map, shelf
ranking table, key charts and AI recommendations produced earlier in the
pipeline into a single downloadable report.
"""

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config import ACCENT_COLOR, APP_NAME, APP_TAGLINE, PRIMARY_COLOR


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="VSTitle", fontSize=24, leading=28, textColor=colors.HexColor(PRIMARY_COLOR),
        spaceAfter=6, fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="VSSubtitle", fontSize=12, textColor=colors.HexColor("#555555"), spaceAfter=16,
    ))
    styles.add(ParagraphStyle(
        name="VSHeading", fontSize=15, textColor=colors.HexColor(PRIMARY_COLOR),
        spaceBefore=18, spaceAfter=8, fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="VSBody", fontSize=10.5, leading=15,
    ))
    return styles


def generate_pdf_report(
    output_path: str,
    video_filename: str,
    customer_analytics,
    shelf_stats,
    zone_stats,
    recommendations: Optional[List],
    heatmap_image_path: Optional[str],
    blindzone_image_path: Optional[str],
) -> str:
    styles = _styles()
    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        topMargin=2 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
    )
    story = []

    # --- Cover / summary --------------------------------------------------
    story.append(Paragraph(APP_NAME, styles["VSTitle"]))
    story.append(Paragraph(APP_TAGLINE, styles["VSSubtitle"]))
    generated_at = datetime.now().strftime("%B %d, %Y at %H:%M")
    story.append(Paragraph(
        f"<b>Source video:</b> {video_filename}<br/><b>Report generated:</b> {generated_at}",
        styles["VSBody"],
    ))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Store Summary", styles["VSHeading"]))
    summary_rows = [
        ["Total Customers", str(customer_analytics.total_customers)],
        ["Average Stay Time", f"{customer_analytics.avg_stay_seconds:.1f} s"],
        ["Median Stay Time", f"{customer_analytics.median_stay_seconds:.1f} s"],
        ["Peak Concurrent Traffic", str(customer_analytics.peak_traffic_count)],
        ["Average Movement Speed", f"{customer_analytics.avg_speed_px_per_sec:.1f} px/s"],
        ["Avg. Zones Visited / Customer", f"{customer_analytics.visit_frequency:.1f}"],
        ["Frames Analyzed", str(customer_analytics.total_frames_analyzed)],
    ]
    story.append(_styled_table(["Metric", "Value"], summary_rows))
    story.append(Spacer(1, 10))

    # --- Heatmap ------------------------------------------------------------
    if heatmap_image_path and Path(heatmap_image_path).exists():
        story.append(Paragraph("Foot Traffic Heatmap", styles["VSHeading"]))
        story.append(Image(heatmap_image_path, width=16 * cm, height=9 * cm, kind="proportional"))
        story.append(Spacer(1, 10))

    # --- Blind zones --------------------------------------------------------
    if blindzone_image_path and Path(blindzone_image_path).exists():
        story.append(Paragraph("Blind Zone Map", styles["VSHeading"]))
        story.append(Image(blindzone_image_path, width=16 * cm, height=9 * cm, kind="proportional"))
        story.append(Spacer(1, 6))

    blind_zones = [z for z in zone_stats if z.is_blind_zone]
    if blind_zones:
        story.append(Paragraph(
            f"{len(blind_zones)} low-traffic zone(s) detected: " +
            ", ".join(z.zone_id for z in blind_zones), styles["VSBody"],
        ))
    story.append(PageBreak())

    # --- Shelf ranking --------------------------------------------------------
    story.append(Paragraph("Shelf Engagement Ranking", styles["VSHeading"]))
    if shelf_stats:
        rows = [
            [s.name, str(s.visitor_count), f"{s.avg_dwell_seconds:.1f}s",
             f"{s.longest_dwell_seconds:.1f}s", str(s.total_visits),
             str(s.returning_visitors), f"{s.engagement_score:.1f}"]
            for s in shelf_stats
        ]
        header = ["Shelf", "Visitors", "Avg Dwell", "Longest Dwell", "Visits", "Returning", "Engagement"]
        story.append(_styled_table(header, rows))
    else:
        story.append(Paragraph("No shelves were configured for this analysis.", styles["VSBody"]))
    story.append(Spacer(1, 12))

    # --- Recommendations --------------------------------------------------------
    story.append(Paragraph("AI Recommendations", styles["VSHeading"]))
    if recommendations:
        for i, rec in enumerate(recommendations, start=1):
            story.append(Paragraph(
                f"<b>{i}. {rec.title}</b> &nbsp;"
                f"<font color='{ACCENT_COLOR}'>[{rec.priority} priority]</font><br/>{rec.detail}",
                styles["VSBody"],
            ))
            story.append(Spacer(1, 6))
    else:
        story.append(Paragraph(
            "AI recommendations were not available for this report.", styles["VSBody"],
        ))

    doc.build(story)
    return output_path


def _styled_table(header: List[str], rows: List[list]) -> Table:
    data = [header] + rows
    table = Table(data, hAlign="LEFT", repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PRIMARY_COLOR)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6FB")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return table
