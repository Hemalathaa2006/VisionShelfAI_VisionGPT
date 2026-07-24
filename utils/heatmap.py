"""
Foot-traffic heatmap generation.

Builds a density heatmap strictly from recorded (cx, cy) customer
positions produced by the tracking pipeline — no synthetic or randomly
generated points are ever used. The density surface is accumulated,
Gaussian-blurred, normalized and mapped through a color map, then
alpha-blended over a reference frame from the source video.
"""

import cv2
import numpy as np
import pandas as pd

from config import HEATMAP_BLUR_SIGMA, HEATMAP_COLORMAP_NAME

_COLORMAPS = {
    "JET": cv2.COLORMAP_JET,
    "TURBO": cv2.COLORMAP_TURBO,
    "INFERNO": cv2.COLORMAP_INFERNO,
}


def build_density_map(records: pd.DataFrame, width: int, height: int) -> np.ndarray:
    """Accumulate a 2D histogram of customer foot positions into a float
    density map of shape (height, width)."""
    density = np.zeros((height, width), dtype=np.float32)
    if records.empty:
        return density

    xs = records["cx"].to_numpy()
    ys = records["cy"].to_numpy()
    xs = np.clip(xs, 0, width - 1).astype(int)
    ys = np.clip(ys, 0, height - 1).astype(int)

    # np.add.at correctly accumulates repeated (x, y) hits instead of
    # overwriting them, giving a true visit-density surface.
    np.add.at(density, (ys, xs), 1.0)
    return density


def generate_heatmap_image(
    records: pd.DataFrame,
    reference_frame: np.ndarray,
    output_path: str,
    colormap_name: str = HEATMAP_COLORMAP_NAME,
    blur_sigma: float = HEATMAP_BLUR_SIGMA,
    overlay_alpha: float = 0.55,
) -> str:
    """
    Build a heatmap image from real tracked positions and save it,
    blended over the reference frame so viewers can see it in store
    context. Returns the saved file path.
    """
    height, width = reference_frame.shape[:2]
    density = build_density_map(records, width, height)

    # Gaussian blur smooths discrete point hits into a continuous surface.
    blurred = cv2.GaussianBlur(density, (0, 0), sigmaX=blur_sigma, sigmaY=blur_sigma)

    max_val = blurred.max()
    if max_val > 0:
        normalized = (blurred / max_val * 255.0).astype(np.uint8)
    else:
        normalized = blurred.astype(np.uint8)

    colormap = _COLORMAPS.get(colormap_name, cv2.COLORMAP_JET)
    colored = cv2.applyColorMap(normalized, colormap)

    # Mask out near-zero density so untouched areas show the raw store
    # image instead of a solid color wash.
    mask = (normalized > 8).astype(np.float32)[..., None]
    blended = reference_frame.astype(np.float32) * (1 - mask * overlay_alpha) + \
        colored.astype(np.float32) * (mask * overlay_alpha)
    blended = np.clip(blended, 0, 255).astype(np.uint8)

    cv2.imwrite(output_path, blended)
    return output_path


def heatmap_summary_stats(records: pd.DataFrame, width: int, height: int) -> dict:
    """Return simple, real, data-derived stats describing traffic
    concentration — used on the dashboard next to the heatmap image."""
    density = build_density_map(records, width, height)
    if density.sum() == 0:
        return {"hotspot_x": None, "hotspot_y": None, "coverage_pct": 0.0}

    blurred = cv2.GaussianBlur(density, (0, 0), sigmaX=HEATMAP_BLUR_SIGMA, sigmaY=HEATMAP_BLUR_SIGMA)
    y, x = np.unravel_index(np.argmax(blurred), blurred.shape)
    covered_cells = np.count_nonzero(blurred > (blurred.max() * 0.05))
    coverage_pct = 100.0 * covered_cells / blurred.size

    return {
        "hotspot_x": int(x),
        "hotspot_y": int(y),
        "coverage_pct": round(float(coverage_pct), 1),
    }
