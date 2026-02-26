from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from core.config_loader import load_config
from core.database import SupabaseDB


def _to_float(value: Any) -> float:
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).replace("%", "").replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return 0.0


def _hint_to_num(value: str) -> float:
    mapping = {"BEARISH": -1.0, "NEUTRAL": 0.0, "BULLISH": 1.0}
    return mapping.get(str(value).upper().strip(), 0.0)


def _heuristic_label(actual: float, forecast: float) -> str:
    if actual > forecast:
        return "BULLISH"
    if actual < forecast:
        return "BEARISH"
    return "NEUTRAL"


def build_phase0_dataset(events: list[dict], predictions: list[dict]) -> pd.DataFrame:
    by_event_id = {row.get("event_id"): row for row in predictions if row.get("event_id") is not None}

    records = []
    for event in events:
        event_id = event.get("id")
        pred = by_event_id.get(event_id, {})

        actual = _to_float(event.get("actual"))
        forecast = _to_float(event.get("forecast"))
        previous = _to_float(event.get("previous"))

        scraped_at = str(event.get("scraped_at", ""))
        hour_utc = 0.0
        if "T" in scraped_at:
            try:
                hour_utc = float(scraped_at.split("T", 1)[1].split(":", 1)[0])
            except ValueError:
                hour_utc = 0.0

        llm_direction_hint = str(pred.get("llm_direction_hint", "NEUTRAL"))
        llm_volatility_hint = _to_float(pred.get("llm_volatility_hint", 0.5))

        row = {
            "event_id": event_id,
            "hour_utc": hour_utc,
            "surprise": actual - forecast,
            "delta_prev": actual - previous,
            "momentum_1m": 0.0,
            "volume_spike": 0.0,
            "volatility_hint": max(0.0, min(llm_volatility_hint, 1.0)),
            "direction_hint": _hint_to_num(llm_direction_hint),
            "label": _heuristic_label(actual, forecast),
            "country": event.get("country", ""),
            "event_name": event.get("event_name", ""),
        }
        records.append(row)

    frame = pd.DataFrame(records)
    if frame.empty:
        return pd.DataFrame(
            columns=[
                "event_id",
                "hour_utc",
                "surprise",
                "delta_prev",
                "momentum_1m",
                "volume_spike",
                "volatility_hint",
                "direction_hint",
                "label",
                "country",
                "event_name",
            ]
        )

    frame = frame.sort_values(by="event_id", ascending=True)
    return frame


def main():
    parser = argparse.ArgumentParser(description="Exporta dataset CSV para Fase 0 desde Supabase")
    parser.add_argument("--config", default="config/config.yaml", help="Ruta config YAML")
    parser.add_argument("--out", default="data/historical_events_labeled.csv", help="Ruta CSV de salida")
    parser.add_argument("--limit", type=int, default=500, help="Máximo de eventos a exportar")
    args = parser.parse_args()

    config = load_config(args.config)
    db = SupabaseDB(config)

    events_resp = db.client.table(db.events_table).select("*").order("id", desc=False).limit(args.limit).execute()
    events = events_resp.data or []

    event_ids = [row.get("id") for row in events if row.get("id") is not None]
    predictions = []
    if event_ids:
        pred_resp = db.client.table(db.predictions_table).select("*").in_("event_id", event_ids).execute()
        predictions = pred_resp.data or []

    frame = build_phase0_dataset(events, predictions)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out_path, index=False)

    print(
        {
            "status": "ok",
            "rows": int(len(frame)),
            "output": str(out_path),
            "note": "label es heurístico; reemplazar con etiqueta real de movimiento post-release para evaluación final",
        }
    )


if __name__ == "__main__":
    main()
