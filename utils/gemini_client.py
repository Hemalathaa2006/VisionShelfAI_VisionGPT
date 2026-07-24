"""
AI recommendation engine, powered by the Google Gemini API.

Feeds Gemini a compact, factual summary of the real analytics computed
for this specific video (shelf stats, blind zones, traffic, dwell time,
customer analytics) and asks it to produce concrete, actionable retail
layout recommendations. If the API key is missing or the call fails, we
surface a clear, honest error to the UI rather than fabricating advice.
"""

import json
import re
from dataclasses import dataclass
from typing import List, Optional

import requests

from config import (
    GEMINI_API_KEY,
    GEMINI_MAX_OUTPUT_TOKENS,
    GEMINI_MODEL,
    GEMINI_TEMPERATURE,
)

_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent?key={key}"
)


@dataclass
class Recommendation:
    title: str
    detail: str
    priority: str  # "High" | "Medium" | "Low"


class GeminiUnavailableError(RuntimeError):
    """Raised when the Gemini API cannot be reached or is not configured."""


def _build_prompt(context: dict) -> str:
    return f"""
You are a retail store layout consultant analyzing real CCTV foot-traffic
data collected by a computer vision system. Base every recommendation
strictly on the data below — do not invent numbers.

STORE ANALYTICS SUMMARY (JSON):
{json.dumps(context, indent=2)}

Write 5 to 7 concrete, actionable recommendations for improving store
layout, shelf placement, and customer navigation, prioritizing the
biggest opportunities first (e.g. blind zones with zero traffic,
low-engagement shelves, congestion points).

Respond ONLY with a JSON array, no markdown fences, no commentary, in
exactly this schema:
[
  {{"title": "short action title", "detail": "1-2 sentence justification referencing the data", "priority": "High|Medium|Low"}}
]
""".strip()


def _extract_json_array(text: str):
    text = text.strip()
    text = re.sub(r"^```(json)?|```$", "", text, flags=re.MULTILINE).strip()
    match = re.search(r"\[.*\]", text, flags=re.DOTALL)
    if not match:
        raise ValueError("Gemini response did not contain a JSON array.")
    return json.loads(match.group(0))


def generate_recommendations(context: dict, api_key: Optional[str] = None) -> List[Recommendation]:
    """Call Gemini with a factual analytics summary and parse the
    resulting recommendations. Raises GeminiUnavailableError on any
    failure so the UI can show a clear, honest message."""
    key = api_key or GEMINI_API_KEY
    if not key:
        raise GeminiUnavailableError(
            "No Gemini API key configured. Set the GEMINI_API_KEY "
            "environment variable to enable AI recommendations."
        )

    url = _ENDPOINT.format(model=GEMINI_MODEL, key=key)
    payload = {
        "contents": [{"parts": [{"text": _build_prompt(context)}]}],
        "generationConfig": {
            "temperature": GEMINI_TEMPERATURE,
            "maxOutputTokens": GEMINI_MAX_OUTPUT_TOKENS,
        },
    }

    try:
        response = requests.post(url, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError("Gemini returned no candidates.")
        text = candidates[0]["content"]["parts"][0]["text"]
        raw_items = _extract_json_array(text)
    except requests.exceptions.RequestException as exc:
        raise GeminiUnavailableError(f"Could not reach the Gemini API: {exc}") from exc
    except (KeyError, IndexError, ValueError, json.JSONDecodeError) as exc:
        raise GeminiUnavailableError(f"Could not parse the Gemini response: {exc}") from exc

    recommendations = []
    for item in raw_items:
        recommendations.append(Recommendation(
            title=str(item.get("title", "")).strip(),
            detail=str(item.get("detail", "")).strip(),
            priority=str(item.get("priority", "Medium")).strip().title() or "Medium",
        ))
    return recommendations


def build_analytics_context(
    customer_analytics,
    shelf_stats,
    zone_stats,
    heatmap_stats,
) -> dict:
    """Assemble the compact JSON-serializable context sent to Gemini,
    entirely from already-computed real analytics objects."""
    return {
        "total_customers": customer_analytics.total_customers,
        "avg_stay_seconds": customer_analytics.avg_stay_seconds,
        "peak_traffic_count": customer_analytics.peak_traffic_count,
        "avg_speed_px_per_sec": customer_analytics.avg_speed_px_per_sec,
        "visit_frequency": customer_analytics.visit_frequency,
        "shelves": [
            {
                "name": s.name,
                "visitor_count": s.visitor_count,
                "avg_dwell_seconds": s.avg_dwell_seconds,
                "total_visits": s.total_visits,
                "returning_visitors": s.returning_visitors,
                "engagement_score": s.engagement_score,
            }
            for s in shelf_stats
        ],
        "blind_zones": [
            {"zone_id": z.zone_id, "unique_visits": z.unique_visits}
            for z in zone_stats if z.is_blind_zone
        ],
        "busiest_zones": sorted(
            [{"zone_id": z.zone_id, "unique_visits": z.unique_visits} for z in zone_stats],
            key=lambda d: d["unique_visits"], reverse=True,
        )[:3],
        "heatmap_coverage_pct": heatmap_stats.get("coverage_pct", 0.0),
    }
