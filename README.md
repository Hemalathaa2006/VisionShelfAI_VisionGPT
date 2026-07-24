# VisionShelf AI
### AI-Powered Blind Spot Discovery for Retail Stores

VisionShelf AI turns ordinary fixed-camera CCTV footage into a real,
data-driven picture of how customers move through a store. It detects
every shopper with YOLOv8, tracks them frame-to-frame with ByteTrack,
builds a genuine foot-traffic heatmap, flags low-traffic "blind zones,"
scores shelf engagement from real dwell time, and turns the numbers into
concrete layout recommendations with Google Gemini — all packaged in a
downloadable PDF report.

Nothing in the dashboard is simulated. Every metric, chart, heatmap
pixel, and shelf score is computed from the positions YOLOv8 + ByteTrack
actually recorded in your video.

---

## What it does

| Stage | Technology | Output |
|---|---|---|
| Person detection | YOLOv8 (Ultralytics) | Per-frame bounding boxes, person class only |
| Multi-object tracking | ByteTrack | Stable customer IDs across frames |
| Heatmap generation | OpenCV (Gaussian blur, normalize, colormap) | Real foot-traffic density map |
| Blind zone detection | NumPy percentile analysis over a store grid | Red-outlined low-traffic zones |
| Shelf engagement | Polygon containment + dwell-time analysis | Visitor count, dwell time, engagement score, ranking |
| Customer analytics | Pandas | Total customers, stay time, peak traffic, speed, popular routes |
| AI recommendations | Google Gemini API | Actionable layout suggestions grounded in the computed analytics |
| Reporting | ReportLab | Downloadable PDF with charts, images and recommendations |

---

## Project structure

```
VisionShelfAI/
├── app.py                     # Landing page + Streamlit entry point
├── config.py                  # Central configuration (paths, thresholds, API keys)
├── requirements.txt
├── README.md
├── .streamlit/config.toml     # Theme
├── assets/                    # Static assets
├── uploaded_videos/           # User-uploaded CCTV clips
├── models/                    # Cached YOLOv8 weights
├── output/
│   ├── heatmaps/
│   ├── blindzones/
│   ├── annotated_videos/
│   └── reports/
├── utils/
│   ├── video_utils.py         # Video I/O, metadata, frame sampling
│   ├── tracking.py            # YOLOv8 + ByteTrack wrapper
│   ├── pipeline.py            # End-to-end detection/tracking/annotation pass
│   ├── heatmap.py             # Real heatmap generation from tracked points
│   ├── zones.py                # Blind-zone grid analysis
│   ├── shelf.py                # Shelf polygon + engagement analysis
│   ├── analytics.py            # Store-wide customer analytics
│   ├── gemini_client.py        # Gemini API integration
│   ├── pdf_report.py           # ReportLab report builder
│   └── state.py                # Shared Streamlit session-state schema
├── components/
│   ├── styling.py               # Shared CSS
│   ├── cards.py                 # Metric / recommendation / feature cards
│   ├── charts.py                 # Plotly chart factory functions
│   └── sidebar.py                # Sidebar branding
└── pages/
    ├── 1_Upload_Video.py
    ├── 2_Processing.py
    ├── 3_Dashboard.py
    ├── 4_Shelf_Analysis.py
    ├── 5_Recommendations.py
    └── 6_Report.py
```

---

## Installation

**Requirements:** Python 3.10+, pip, and a working internet connection the
first time you run the app (Ultralytics downloads `yolov8n.pt` automatically).

```bash
# 1. Clone / unzip the project, then enter it
cd VisionShelfAI

# 2. Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your Gemini API key (required only for the Recommendations page)
export GEMINI_API_KEY="your-gemini-api-key"     # Windows: set GEMINI_API_KEY=...

# 5. Run the app
streamlit run app.py
```

The app opens at `http://localhost:8501`.

> Get a Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey).
> If you don't set one, every page works except AI Recommendations, which
> will show a clear message asking you to configure a key rather than
> making anything up.

---

## Using the app

1. **Upload** an MP4/AVI/MOV clip on the Upload page — resolution, FPS
   and duration are read directly from the file.
2. **Process** the video — YOLOv8 + ByteTrack run once over the clip,
   producing an annotated MP4 (boxes, IDs, trails, HUD) and a tidy table
   of every tracked position.
3. **Dashboard** — view the heatmap, blind-zone map, traffic charts and
   the annotated video.
4. **Shelf Analysis** — draw shelf polygons on the reference frame (or
   enter vertex coordinates manually) and compute real engagement stats.
5. **Recommendations** — send the computed analytics to Gemini for
   concrete layout suggestions.
6. **Report** — export everything as a single PDF.

---

## Configuration

All tunable parameters live in `config.py`:

- `YOLO_MODEL_NAME`, `DETECTION_CONFIDENCE`, `IOU_THRESHOLD` — detection tuning
- `FRAME_SAMPLE_STRIDE`, `MAX_PROCESS_DIMENSION` — processing performance
- `ZONE_GRID_ROWS` / `ZONE_GRID_COLS`, `LOW_TRAFFIC_PERCENTILE` — blind-zone sensitivity
- `DWELL_ENTRY_SECONDS`, `RETURN_VISIT_GAP_SECONDS`, `ENGAGEMENT_WEIGHTS` — shelf scoring
- `GEMINI_API_KEY`, `GEMINI_MODEL` — AI recommendation engine

Secrets (the Gemini API key) are read from the `GEMINI_API_KEY` environment
variable — never hardcoded.

---

## Notes on accuracy

- Detection is restricted to the COCO "person" class — shopping carts,
  bags, mannequins etc. are ignored.
- Frames are processed at a stride (default: every 2nd frame) and
  downscaled to a max dimension for CPU-friendly performance; both are
  configurable in `config.py`.
- Speed and distance figures are reported in pixels/second, since no
  camera calibration (pixels-to-meters) is assumed. If you have a known
  scale for your camera, you can extend `utils/analytics.py` to convert.
