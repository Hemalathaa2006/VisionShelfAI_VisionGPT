"""
Shelf engagement analysis.

Shelves are user-defined polygons overlaid on the store floor. For each
shelf we determine, frame by frame, which tracked customers are standing
inside the polygon (via cv2.pointPolygonTest) and derive dwell time,
visit counts and a composite engagement score entirely from that.
"""

from dataclasses import dataclass, field
from typing import List

import cv2
import numpy as np
import pandas as pd

from config import DWELL_ENTRY_SECONDS, ENGAGEMENT_WEIGHTS, RETURN_VISIT_GAP_SECONDS


@dataclass
class Shelf:
    name: str
    points: List[List[float]]  # polygon vertices [[x, y], ...] in frame coordinates

    def as_contour(self) -> np.ndarray:
        return np.array(self.points, dtype=np.int32).reshape((-1, 1, 2))

    def contains_point(self, x: float, y: float) -> bool:
        return cv2.pointPolygonTest(self.as_contour(), (float(x), float(y)), False) >= 0


@dataclass
class ShelfStats:
    name: str
    visitor_count: int = 0
    avg_dwell_seconds: float = 0.0
    longest_dwell_seconds: float = 0.0
    total_visits: int = 0
    returning_visitors: int = 0
    engagement_score: float = 0.0


def _mark_points_in_polygon(records: pd.DataFrame, shelf: Shelf) -> pd.Series:
    contour = shelf.as_contour()
    pts = records[["cx", "cy"]].to_numpy()
    inside = np.array([
        cv2.pointPolygonTest(contour, (float(x), float(y)), False) >= 0
        for x, y in pts
    ])
    return pd.Series(inside, index=records.index)


def _visits_for_track(timestamps: np.ndarray, gap_seconds: float, min_dwell: float):
    """Given the sorted timestamps a single customer spent inside a
    shelf's polygon, split them into discrete visit sessions separated by
    gaps > gap_seconds. Returns a list of (start, end) tuples for visits
    that lasted at least min_dwell seconds."""
    if len(timestamps) == 0:
        return []

    sessions = []
    start = timestamps[0]
    prev = timestamps[0]
    for t in timestamps[1:]:
        if t - prev > gap_seconds:
            sessions.append((start, prev))
            start = t
        prev = t
    sessions.append((start, prev))

    return [(s, e) for (s, e) in sessions if (e - s) >= min_dwell]


def compute_shelf_stats(records: pd.DataFrame, shelves: List[Shelf]) -> List[ShelfStats]:
    """Compute real engagement metrics for every configured shelf from
    tracked customer positions — no simulated dwell times."""
    results = []

    if records.empty or not shelves:
        return [ShelfStats(name=s.name) for s in shelves]

    # Pre-compute a raw engagement figure per shelf so scores can be
    # normalized relative to each other at the end.
    raw_scores = {}

    for shelf in shelves:
        inside_mask = _mark_points_in_polygon(records, shelf)
        inside_df = records[inside_mask]

        if inside_df.empty:
            results.append(ShelfStats(name=shelf.name))
            raw_scores[shelf.name] = 0.0
            continue

        dwell_seconds_all = []
        total_visits = 0
        returning = 0

        for track_id, group in inside_df.groupby("track_id"):
            ts = np.sort(group["timestamp"].to_numpy())
            visits = _visits_for_track(ts, RETURN_VISIT_GAP_SECONDS, DWELL_ENTRY_SECONDS)
            if not visits:
                continue
            total_visits += len(visits)
            if len(visits) > 1:
                returning += 1
            dwell_seconds_all.extend([e - s for s, e in visits])

        visitor_count = int(inside_df["track_id"].nunique())
        avg_dwell = float(np.mean(dwell_seconds_all)) if dwell_seconds_all else 0.0
        longest_dwell = float(np.max(dwell_seconds_all)) if dwell_seconds_all else 0.0

        stats = ShelfStats(
            name=shelf.name,
            visitor_count=visitor_count,
            avg_dwell_seconds=round(avg_dwell, 1),
            longest_dwell_seconds=round(longest_dwell, 1),
            total_visits=total_visits,
            returning_visitors=returning,
        )
        results.append(stats)

        raw_scores[shelf.name] = (
            ENGAGEMENT_WEIGHTS["avg_dwell"] * avg_dwell +
            ENGAGEMENT_WEIGHTS["total_visits"] * total_visits +
            ENGAGEMENT_WEIGHTS["returning_visitors"] * returning
        )

    max_raw = max(raw_scores.values()) if raw_scores else 0.0
    for stats in results:
        raw = raw_scores.get(stats.name, 0.0)
        stats.engagement_score = round(100.0 * raw / max_raw, 1) if max_raw > 0 else 0.0

    return sorted(results, key=lambda s: s.engagement_score, reverse=True)


def shelf_stats_to_dataframe(stats: List[ShelfStats]) -> pd.DataFrame:
    return pd.DataFrame([s.__dict__ for s in stats])


def draw_shelves_on_frame(frame: np.ndarray, shelves: List[Shelf]) -> np.ndarray:
    canvas = frame.copy()
    for shelf in shelves:
        contour = shelf.as_contour()
        cv2.polylines(canvas, [contour], isClosed=True, color=(255, 200, 0), thickness=2)
        cx, cy = contour.reshape(-1, 2).mean(axis=0).astype(int)
        cv2.putText(canvas, shelf.name, (cx - 20, cy),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 200, 0), 2, cv2.LINE_AA)
    return canvas
