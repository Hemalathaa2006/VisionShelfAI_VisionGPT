"""
End-to-end video processing pipeline.

Runs person detection + ByteTrack tracking once over the uploaded clip,
records every customer's position on every sampled frame, and — in the
same pass — writes an annotated MP4 with bounding boxes, IDs, movement
trails, a live frame counter and timestamp. Doing detection and video
export in a single pass avoids running YOLO twice over the same clip.
"""

from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

import cv2
import numpy as np
import pandas as pd

from config import FRAME_SAMPLE_STRIDE, MAX_PROCESS_DIMENSION
from utils.tracking import CustomerTracker
from utils.video_utils import (
    VideoMetadata,
    compute_processing_scale,
    frame_generator,
    read_video_metadata,
)

# Distinct BGR colors cycled per track ID so trails stay visually separable.
_PALETTE = [
    (66, 133, 244), (219, 68, 55), (244, 180, 0), (15, 157, 88),
    (171, 71, 188), (0, 172, 193), (255, 112, 67), (57, 73, 171),
    (124, 179, 66), (216, 27, 96),
]


def _color_for_id(track_id: int):
    return _PALETTE[track_id % len(_PALETTE)]


@dataclass
class ProcessingResult:
    """Everything downstream analytics modules need, produced by a single
    pass over the source video."""

    video_meta: VideoMetadata
    process_width: int
    process_height: int
    scale: float
    stride: int
    records: pd.DataFrame           # one row per (track_id, sampled frame)
    annotated_video_path: str
    reference_frame: np.ndarray     # first processed frame, used as a canvas
    total_unique_customers: int
    frames_analyzed: int


def process_video(
    video_path: str,
    output_video_path: str,
    stride: int = FRAME_SAMPLE_STRIDE,
    progress_callback: Optional[Callable[[float, str], None]] = None,
) -> ProcessingResult:
    """
    Process a CCTV clip end-to-end:
      1. Detect + track people frame by frame (YOLOv8 + ByteTrack)
      2. Draw bounding boxes, IDs, trails, frame counter and timestamp
      3. Write the annotated clip to `output_video_path`
      4. Return every recorded position as a tidy DataFrame for the
         heatmap, blind-zone and shelf-analysis modules to consume.
    """
    meta = read_video_metadata(video_path)
    scale = compute_processing_scale(meta.width, meta.height)
    process_w, process_h = int(meta.width * scale), int(meta.height * scale)

    tracker = CustomerTracker()
    tracker.reset()

    writer = cv2.VideoWriter(
        output_video_path,
        cv2.VideoWriter_fourcc(*"mp4v"),
        max(meta.fps / stride, 1.0),
        (process_w, process_h),
    )

    trails: Dict[int, deque] = defaultdict(lambda: deque(maxlen=40))
    records: List[dict] = []
    reference_frame = None
    frames_analyzed = 0
    total_sampled_frames = max(meta.frame_count // stride, 1)

    for frame_idx, timestamp, frame in frame_generator(video_path, stride=stride):
        if scale != 1.0:
            frame = cv2.resize(frame, (process_w, process_h), interpolation=cv2.INTER_AREA)

        detections = tracker.track_frame(frame)
        frames_analyzed += 1

        for det in detections:
            cx, cy = det.foot_point
            trails[det.track_id].append((cx, cy))
            records.append({
                "frame_idx": frame_idx,
                "timestamp": timestamp,
                "track_id": det.track_id,
                "x1": det.x1, "y1": det.y1, "x2": det.x2, "y2": det.y2,
                "cx": cx, "cy": cy,
                "confidence": det.confidence,
            })

        annotated = _draw_annotations(
            frame.copy(), detections, trails, frame_idx, timestamp,
            len(trails),
        )
        writer.write(annotated)

        if reference_frame is None:
            reference_frame = frame.copy()

        if progress_callback is not None:
            pct = min(frames_analyzed / total_sampled_frames, 1.0)
            progress_callback(pct, f"Analyzing frame {frame_idx} / {meta.frame_count}")

    writer.release()

    if reference_frame is None:
        # Video had zero readable frames — fall back to a blank canvas so
        # downstream image generation doesn't crash.
        reference_frame = np.zeros((process_h, process_w, 3), dtype=np.uint8)

    df = pd.DataFrame.from_records(records)
    unique_customers = int(df["track_id"].nunique()) if not df.empty else 0

    return ProcessingResult(
        video_meta=meta,
        process_width=process_w,
        process_height=process_h,
        scale=scale,
        stride=stride,
        records=df,
        annotated_video_path=output_video_path,
        reference_frame=reference_frame,
        total_unique_customers=unique_customers,
        frames_analyzed=frames_analyzed,
    )


def _draw_annotations(frame, detections, trails, frame_idx, timestamp, active_count):
    """Draw bounding boxes, IDs, trails, frame counter and timestamp onto
    a single frame. Returns the annotated frame (BGR, uint8)."""
    h, w = frame.shape[:2]

    for det in detections:
        color = _color_for_id(det.track_id)
        p1, p2 = (int(det.x1), int(det.y1)), (int(det.x2), int(det.y2))
        cv2.rectangle(frame, p1, p2, color, 2)

        label = f"ID {det.track_id}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(frame, (p1[0], p1[1] - th - 8), (p1[0] + tw + 6, p1[1]), color, -1)
        cv2.putText(frame, label, (p1[0] + 3, p1[1] - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)

        path = list(trails[det.track_id])
        for i in range(1, len(path)):
            pt1 = (int(path[i - 1][0]), int(path[i - 1][1]))
            pt2 = (int(path[i][0]), int(path[i][1]))
            cv2.line(frame, pt1, pt2, color, 2, cv2.LINE_AA)

    # --- HUD: frame counter, timestamp, live customer count -------------
    hud_text = f"Frame {frame_idx}  |  t={timestamp:6.2f}s  |  Active: {active_count}"
    (tw, th), _ = cv2.getTextSize(hud_text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
    cv2.rectangle(frame, (8, 8), (18 + tw, 18 + th + 10), (20, 20, 20), -1)
    cv2.putText(frame, hud_text, (14, 18 + th - 2),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)

    cv2.putText(frame, "VisionShelf AI", (w - 190, h - 14),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1, cv2.LINE_AA)

    return frame
