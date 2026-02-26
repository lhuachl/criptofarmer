from __future__ import annotations

from datetime import datetime
from typing import Any


def _to_float(value: Any) -> float:
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).replace("%", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


class FeatureBuilder:
    def build(self, event: dict[str, Any], llm_analysis: dict[str, Any], market: dict[str, Any]) -> dict[str, float]:
        now = datetime.utcnow()

        actual = _to_float(event.get("actual"))
        forecast = _to_float(event.get("forecast"))
        previous = _to_float(event.get("previous"))

        surprise = actual - forecast
        momentum = _to_float(market.get("momentum_1m", 0.0))
        volume_spike = _to_float(market.get("volume_spike", 0.0))
        volatility_hint = _to_float(llm_analysis.get("volatility_hint", 0.5))

        direction_hint = llm_analysis.get("direction_hint", "NEUTRAL")
        direction_map = {"BEARISH": -1.0, "NEUTRAL": 0.0, "BULLISH": 1.0}

        return {
            "hour_utc": float(now.hour),
            "surprise": surprise,
            "delta_prev": actual - previous,
            "momentum_1m": momentum,
            "volume_spike": volume_spike,
            "volatility_hint": volatility_hint,
            "direction_hint": direction_map.get(direction_hint, 0.0),
        }
