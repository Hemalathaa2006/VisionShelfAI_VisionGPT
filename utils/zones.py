"""
Blind-zone detection.

Divides the store floor (frame) into a regular grid and computes, per
cell, only from real tracked data:
  - unique visits (distinct customer IDs seen in the cell)
  - traffic density (total detection samples in the cell)
  - average concurrent occupancy

Cells whose visit count falls at or below the configured low-traffic
percentile are flagged as blind zones and highlighted with a red outline
on the generated zone map image.
"""

from dataclasses import dataclass
from typing import List

import cv2
import numpy as np
import pandas as pd

from config import LOW_TRAFFIC_PERCENTILE, ZONE_GRID_COLS, ZONE_GRID_ROWS


@dataclass
class ZoneStats:
    zone_id: str
    row: int
    col: int
    x1: int
    y1: int
    x2: int
    y2: int
    unique_visits: int
    traffic_density: int
    avg_occupancy: float
    is_blind_zone: bool


def _zone_bounds(width: int, height: int, rows: int, cols: int):
    cell_w = width / cols
    cell_h = height / rows
    bounds = []
    for r in range(rows):
        for c in range(cols):
            x1, y1 = int(c * cell_w), int(r * cell_h)
            x2, y2 = int((c + 1) * cell_w), int((r + 1) * cell_h)
            bounds.append((r, c, x1, y1, x2, y2))
    return bounds


def compute_zone_stats(
    records: pd.DataFrame,
    width: int,
    height: int,
    rows: int = ZONE_GRID_ROWS,
    cols: int = ZONE_GRID_COLS,
    low_traffic_percentile: float = LOW_TRAFFIC_PERCENTILE,
) -> List[ZoneStats]:
    """Compute per-grid-cell traffic statistics purely from tracked
    (cx, cy, track_id, frame_idx) records."""
    bounds = _zone_bounds(width, height, rows, cols)

    if records.empty:
        return [
            ZoneStats(f"Z{r}{c}", r, c, x1, y1, x2, y2, 0, 0, 0.0, True)
            for (r, c, x1, y1, x2, y2) in bounds
        ]

    frames_total = records["frame_idx"].nunique() or 1

    stats = []
    visit_counts = []
    for (r, c, x1, y1, x2, y2) in bounds:
        in_zone = records[
            (records["cx"] >= x1) & (records["cx"] < x2) &
            (records["cy"] >= y1) & (records["cy"] < y2)
        ]
        unique_visits = int(in_zone["track_id"].nunique())
        traffic_density = int(len(in_zone))
        # average concurrent occupancy = mean number of distinct people
        # present in this cell across the frames it was observed
        occupancy_per_frame = in_zone.groupby("frame_idx")["track_id"].nunique()
        avg_occupancy = float(occupancy_per_frame.mean()) if not occupancy_per_frame.empty else 0.0

        visit_counts.append(unique_visits)
        stats.append(ZoneStats(
            zone_id=f"Z{r}{c}", row=r, col=c, x1=x1, y1=y1, x2=x2, y2=y2,
            unique_visits=unique_visits, traffic_density=traffic_density,
            avg_occupancy=round(avg_occupancy, 2), is_blind_zone=False,
        ))

    threshold = float(np.percentile(visit_counts, low_traffic_percentile)) if visit_counts else 0
    for s in stats:
        s.is_blind_zone = s.unique_visits <= threshold

    return stats


def generate_zone_map_image(
    zone_stats: List[ZoneStats],
    reference_frame: np.ndarray,
    output_path: str,
) -> str:
    """Draw the zone grid over the reference frame, outlining blind zones
    in red and normal zones in a subtle green, with visit counts labeled."""
    canvas = reference_frame.copy()
    overlay = canvas.copy()

    max_visits = max((s.unique_visits for s in zone_stats), default=1) or 1

    for s in zone_stats:
        # subtle fill proportional to traffic so relative density reads
        # at a glance even before the red outline draws the eye
        intensity = s.unique_visits / max_visits
        fill_color = (0, int(60 + 120 * intensity), 0) if not s.is_blind_zone else (0, 0, 0)
        cv2.rectangle(overlay, (s.x1, s.y1), (s.x2, s.y2), fill_color, -1)

    canvas = cv2.addWeighted(overlay, 0.25, canvas, 0.75, 0)

    for s in zone_stats:
        color = (0, 0, 255) if s.is_blind_zone else (0, 200, 0)
        thickness = 3 if s.is_blind_zone else 1
        cv2.rectangle(canvas, (s.x1, s.y1), (s.x2, s.y2), color, thickness)
        label = f"{s.zone_id}: {s.unique_visits}"
        cv2.putText(canvas, label, (s.x1 + 6, s.y1 + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        if s.is_blind_zone:
            cv2.putText(canvas, "BLIND ZONE", (s.x1 + 6, s.y2 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1, cv2.LINE_AA)

    cv2.imwrite(output_path, canvas)
    return output_path


def zone_stats_to_dataframe(zone_stats: List[ZoneStats]) -> pd.DataFrame:
    return pd.DataFrame([s.__dict__ for s in zone_stats])
