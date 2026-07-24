"""
Person detection and multi-object tracking.

Wraps Ultralytics YOLOv8 for person detection and its built-in ByteTrack
integration for maintaining stable customer IDs across frames. Only the
"person" class is kept — every other COCO class is discarded at the
source so downstream code never has to filter it out again.
"""

from dataclasses import dataclass
from typing import List, Optional

import numpy as np
from ultralytics import YOLO

from config import (
    DETECTION_CONFIDENCE,
    IOU_THRESHOLD,
    PERSON_CLASS_ID,
    TRACKER_CONFIG,
    YOLO_MODEL_NAME,
)


@dataclass
class Detection:
    """A single tracked person in a single frame."""

    track_id: int
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float

    @property
    def centroid(self):
        return ((self.x1 + self.x2) / 2.0, (self.y1 + self.y2) / 2.0)

    @property
    def foot_point(self):
        """Bottom-center of the bounding box — a better proxy for floor
        position than the box centroid, since customers' heads move less
        predictably than their feet relative to the shelf floor plan."""
        return ((self.x1 + self.x2) / 2.0, self.y2)


class CustomerTracker:
    """Thin, testable wrapper around an Ultralytics YOLO model running in
    tracking mode with ByteTrack as the association algorithm."""

    def __init__(
        self,
        model_name: str = YOLO_MODEL_NAME,
        confidence: float = DETECTION_CONFIDENCE,
        iou: float = IOU_THRESHOLD,
        tracker_config: str = TRACKER_CONFIG,
    ):
        self.confidence = confidence
        self.iou = iou
        self.tracker_config = tracker_config
        try:
            self.model = YOLO(model_name)
        except Exception as exc:  # pragma: no cover - surfaced to the UI
            raise RuntimeError(
                "Could not load the YOLOv8 detection model. Check that "
                "`ultralytics` is installed and that the model weights "
                f"could be downloaded. Original error: {exc}"
            ) from exc

    def track_frame(self, frame: np.ndarray) -> List[Detection]:
        """Run detection + tracking on a single BGR frame and return the
        list of person detections that carry a stable track ID."""
        results = self.model.track(
            frame,
            persist=True,
            classes=[PERSON_CLASS_ID],
            conf=self.confidence,
            iou=self.iou,
            tracker=self.tracker_config,
            verbose=False,
        )

        detections: List[Detection] = []
        if not results:
            return detections

        result = results[0]
        boxes = result.boxes
        if boxes is None or boxes.id is None:
            return detections

        xyxy = boxes.xyxy.cpu().numpy()
        ids = boxes.id.cpu().numpy().astype(int)
        confs = boxes.conf.cpu().numpy()

        for (x1, y1, x2, y2), track_id, conf in zip(xyxy, ids, confs):
            detections.append(
                Detection(
                    track_id=int(track_id),
                    x1=float(x1),
                    y1=float(y1),
                    x2=float(x2),
                    y2=float(y2),
                    confidence=float(conf),
                )
            )
        return detections

    def reset(self):
        """Clear internal tracker state — call before processing a new
        video so IDs don't leak between unrelated clips."""
        if hasattr(self.model, "predictor") and self.model.predictor is not None:
            trackers = getattr(self.model.predictor, "trackers", None)
            if trackers:
                for tracker in trackers:
                    if hasattr(tracker, "reset"):
                        tracker.reset()
