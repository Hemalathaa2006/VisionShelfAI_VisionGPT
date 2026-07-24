"""
Store-wide customer analytics.

Every figure here is derived directly from the tracking DataFrame
produced by utils.pipeline.process_video — total customers, stay times,
peak traffic, movement speed and route popularity are all computed, not
assumed or randomized.
"""

from dataclasses import dataclass
from typing import List

import numpy as np
import pandas as pd

from config import ZONE_GRID_COLS, ZONE_GRID_ROWS


@dataclass
class CustomerAnalytics:
    total_customers: int
    avg_stay_seconds: float
    median_stay_seconds: float
    peak_traffic_count: int
    peak_traffic_timestamp: float
    avg_speed_px_per_sec: float
    total_frames_analyzed: int
    visit_frequency: float  # avg number of distinct zones visited per customer


def compute_customer_analytics(records: pd.DataFrame) -> CustomerAnalytics:
    if records.empty:
        return CustomerAnalytics(0, 0.0, 0.0, 0, 0.0, 0.0, 0, 0.0)

    per_track = records.groupby("track_id")["timestamp"]
    stay_times = (per_track.max() - per_track.min())

    # peak concurrent traffic: for each observed frame, how many unique
    # customers were present
    per_frame_counts = records.groupby("frame_idx")["track_id"].nunique()
    peak_count = int(per_frame_counts.max()) if not per_frame_counts.empty else 0
    peak_frame_idx = int(per_frame_counts.idxmax()) if not per_frame_counts.empty else 0
    peak_timestamp = float(
        records.loc[records["frame_idx"] == peak_frame_idx, "timestamp"].iloc[0]
    ) if not per_frame_counts.empty else 0.0

    speeds = _average_speeds(records)

    zones_visited = _zones_visited_per_track(records)

    return CustomerAnalytics(
        total_customers=int(records["track_id"].nunique()),
        avg_stay_seconds=round(float(stay_times.mean()), 1),
        median_stay_seconds=round(float(stay_times.median()), 1),
        peak_traffic_count=peak_count,
        peak_traffic_timestamp=round(peak_timestamp, 1),
        avg_speed_px_per_sec=round(float(np.mean(speeds)) if speeds else 0.0, 1),
        total_frames_analyzed=int(records["frame_idx"].nunique()),
        visit_frequency=round(float(np.mean(zones_visited)) if zones_visited else 0.0, 1),
    )


def _average_speeds(records: pd.DataFrame) -> List[float]:
    """Compute each customer's average movement speed in pixels/second
    using consecutive tracked position deltas."""
    speeds = []
    for track_id, group in records.groupby("track_id"):
        g = group.sort_values("frame_idx")
        if len(g) < 2:
            continue
        dx = np.diff(g["cx"].to_numpy())
        dy = np.diff(g["cy"].to_numpy())
        dt = np.diff(g["timestamp"].to_numpy())
        dt[dt == 0] = np.nan
        dist = np.sqrt(dx ** 2 + dy ** 2)
        with np.errstate(invalid="ignore"):
            inst_speed = dist / dt
        valid = inst_speed[~np.isnan(inst_speed)]
        if len(valid):
            speeds.append(float(np.mean(valid)))
    return speeds


def _zones_visited_per_track(records: pd.DataFrame, rows=ZONE_GRID_ROWS, cols=ZONE_GRID_COLS) -> List[int]:
    """How many distinct grid zones each customer passed through — a
    simple, real proxy for 'visit frequency' / route breadth."""
    if records.empty:
        return []
    width = records["cx"].max() + 1
    height = records["cy"].max() + 1
    if width <= 0 or height <= 0:
        return []

    df = records.copy()
    df["zone_col"] = np.clip((df["cx"] / width * cols).astype(int), 0, cols - 1)
    df["zone_row"] = np.clip((df["cy"] / height * rows).astype(int), 0, rows - 1)
    df["zone_id"] = df["zone_row"].astype(str) + "_" + df["zone_col"].astype(str)

    counts = df.groupby("track_id")["zone_id"].nunique()
    return counts.tolist()


def compute_traffic_timeline(records: pd.DataFrame, bucket_seconds: float = 5.0) -> pd.DataFrame:
    """Bucket the timeline into fixed-width intervals and count unique
    customers active in each — feeds the dashboard's timeline chart."""
    if records.empty:
        return pd.DataFrame(columns=["bucket_start", "unique_customers"])

    df = records.copy()
    df["bucket"] = (df["timestamp"] // bucket_seconds) * bucket_seconds
    grouped = df.groupby("bucket")["track_id"].nunique().reset_index()
    grouped.columns = ["bucket_start", "unique_customers"]
    return grouped


def compute_popular_routes(records: pd.DataFrame, rows=ZONE_GRID_ROWS, cols=ZONE_GRID_COLS, top_n=5) -> pd.DataFrame:
    """Derive the most common zone-to-zone transitions customers made,
    as a real proxy for 'popular routes' through the store."""
    if records.empty:
        return pd.DataFrame(columns=["from_zone", "to_zone", "count"])

    width = records["cx"].max() + 1
    height = records["cy"].max() + 1
    df = records.copy()
    df["zone_col"] = np.clip((df["cx"] / width * cols).astype(int), 0, cols - 1)
    df["zone_row"] = np.clip((df["cy"] / height * rows).astype(int), 0, rows - 1)
    df["zone_id"] = "Z" + df["zone_row"].astype(str) + df["zone_col"].astype(str)

    transitions = {}
    for track_id, group in df.sort_values("frame_idx").groupby("track_id"):
        zones = group["zone_id"].tolist()
        # collapse consecutive duplicates so we only capture actual moves
        collapsed = [z for i, z in enumerate(zones) if i == 0 or z != zones[i - 1]]
        for a, b in zip(collapsed, collapsed[1:]):
            transitions[(a, b)] = transitions.get((a, b), 0) + 1

    if not transitions:
        return pd.DataFrame(columns=["from_zone", "to_zone", "count"])

    rows_out = [{"from_zone": a, "to_zone": b, "count": c} for (a, b), c in transitions.items()]
    out = pd.DataFrame(rows_out).sort_values("count", ascending=False).head(top_n)
    return out.reset_index(drop=True)
