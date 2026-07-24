"""
Central configuration for VisionShelf AI.

All tunable parameters, file paths and secrets live here so the rest of the
codebase never hardcodes a magic number or a credential inline.
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Base paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

ASSETS_DIR = BASE_DIR / "assets"
UPLOAD_DIR = BASE_DIR / "uploaded_videos"
OUTPUT_DIR = BASE_DIR / "output"
HEATMAP_DIR = OUTPUT_DIR / "heatmaps"
BLINDZONE_DIR = OUTPUT_DIR / "blindzones"
ANNOTATED_VIDEO_DIR = OUTPUT_DIR / "annotated_videos"
REPORTS_DIR = OUTPUT_DIR / "reports"
MODELS_DIR = BASE_DIR / "models"

for _dir in (UPLOAD_DIR, HEATMAP_DIR, BLINDZONE_DIR, ANNOTATED_VIDEO_DIR,
             REPORTS_DIR, MODELS_DIR, ASSETS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Detection / tracking model
# ---------------------------------------------------------------------------
# yolov8n.pt is fetched automatically by ultralytics on first use and cached
# under MODELS_DIR. Swap for yolov8s/m for higher accuracy at more compute.
YOLO_MODEL_NAME = os.environ.get("VISIONSHELF_YOLO_MODEL", "yolov8n.pt")
YOLO_MODEL_PATH = str(MODELS_DIR / YOLO_MODEL_NAME)

PERSON_CLASS_ID = 0          # COCO class id for "person"
DETECTION_CONFIDENCE = 0.35  # minimum confidence to accept a detection
IOU_THRESHOLD = 0.5

# ByteTrack configuration (used via ultralytics' built-in tracker)
TRACKER_CONFIG = "bytetrack.yaml"
MAX_TRACK_AGE_FRAMES = 60     # frames a lost track is kept before being dropped

# ---------------------------------------------------------------------------
# Processing performance
# ---------------------------------------------------------------------------
# Analyse every Nth frame to keep processing time reasonable on CPU while
# still producing a smooth, representative trajectory for every customer.
FRAME_SAMPLE_STRIDE = 2
MAX_PROCESS_DIMENSION = 960   # frames are downscaled so the longer side <= this

# ---------------------------------------------------------------------------
# Zone / blind-spot grid
# ---------------------------------------------------------------------------
ZONE_GRID_ROWS = 4
ZONE_GRID_COLS = 4
LOW_TRAFFIC_PERCENTILE = 25   # zones below this percentile of visits = blind spot
HEATMAP_BLUR_KERNEL = (0, 0)  # (0,0) lets OpenCV derive kernel size from sigma
HEATMAP_BLUR_SIGMA = 25
HEATMAP_COLORMAP_NAME = "JET"  # resolved via cv2.COLORMAP_JET in utils.heatmap

# ---------------------------------------------------------------------------
# Shelf engagement
# ---------------------------------------------------------------------------
DWELL_ENTRY_SECONDS = 1.0        # minimum time inside polygon to count as a "visit"
RETURN_VISIT_GAP_SECONDS = 5.0   # gap after which a re-entry counts as a return visit
ENGAGEMENT_WEIGHTS = {
    "avg_dwell": 0.4,
    "total_visits": 0.35,
    "returning_visitors": 0.25,
}

# ---------------------------------------------------------------------------
# Gemini AI recommendation engine
# ---------------------------------------------------------------------------
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("VISIONSHELF_GEMINI_MODEL", "gemini-2.0-flash")
GEMINI_MAX_OUTPUT_TOKENS = 1024
GEMINI_TEMPERATURE = 0.4

# ---------------------------------------------------------------------------
# App metadata
# ---------------------------------------------------------------------------
APP_NAME = "VisionShelf AI"
APP_TAGLINE = "AI-Powered Blind Spot Discovery for Retail Stores"
SUPPORTED_VIDEO_FORMATS = ["mp4", "avi", "mov"]
PRIMARY_COLOR = "#2F6FED"
ACCENT_COLOR = "#12B76A"
WARN_COLOR = "#F04438"
BG_DARK = "#0E1117"
