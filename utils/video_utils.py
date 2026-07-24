"""
Low level video I/O helpers: metadata extraction, frame readers and a
resize helper used to keep processing time bounded on CPU-only machines.
"""

from dataclasses import dataclass
from pathlib import Path

import cv2

from config import MAX_PROCESS_DIMENSION


@dataclass
class VideoMetadata:
    """Structured metadata describing an uploaded CCTV clip."""

    path: str
    width: int
    height: int
    fps: float
    frame_count: int
    duration_seconds: float

    @property
    def duration_formatted(self) -> str:
        minutes, seconds = divmod(int(self.duration_seconds), 60)
        return f"{minutes:02d}:{seconds:02d}"


def read_video_metadata(video_path: str) -> VideoMetadata:
    """Open a video file and extract its core technical metadata."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_path}")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = frame_count / fps if fps > 0 else 0.0
    cap.release()

    if width == 0 or height == 0:
        raise ValueError(
            f"Video file appears to be corrupted or unreadable: {video_path}"
        )

    return VideoMetadata(
        path=video_path,
        width=width,
        height=height,
        fps=fps,
        frame_count=frame_count,
        duration_seconds=duration,
    )


def compute_processing_scale(width: int, height: int) -> float:
    """Return a downscale factor so the longer edge <= MAX_PROCESS_DIMENSION."""
    longer_edge = max(width, height)
    if longer_edge <= MAX_PROCESS_DIMENSION:
        return 1.0
    return MAX_PROCESS_DIMENSION / float(longer_edge)


def resize_frame(frame, scale: float):
    """Resize a frame by a scale factor (no-op if scale == 1.0)."""
    if scale == 1.0:
        return frame
    h, w = frame.shape[:2]
    return cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)


def frame_generator(video_path: str, stride: int = 1):
    """
    Yield (frame_index, timestamp_seconds, frame) tuples from a video file,
    sampling every `stride` frames. Releases the capture on exhaustion.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    index = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if index % stride == 0:
                timestamp = index / fps
                yield index, timestamp, frame
            index += 1
    finally:
        cap.release()


def validate_video_file(uploaded_file_path: str, allowed_extensions) -> None:
    """Raise a descriptive error if the uploaded file is not usable."""
    path = Path(uploaded_file_path)
    if not path.exists():
        raise FileNotFoundError("Uploaded video could not be found on disk.")

    ext = path.suffix.lower().lstrip(".")
    if ext not in allowed_extensions:
        raise ValueError(
            f"Unsupported video format '.{ext}'. "
            f"Supported formats: {', '.join(allowed_extensions)}"
        )

    # A cheap open/close check catches corrupted files early.
    cap = cv2.VideoCapture(str(path))
    ok = cap.isOpened()
    cap.release()
    if not ok:
        raise ValueError("This video file appears to be corrupted and cannot be opened.")
