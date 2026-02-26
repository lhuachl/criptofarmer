from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd

from core.database import SupabaseDB
from modules.neural_engine.model import NeuralEngine


def _label_to_int(label: str) -> int:
    normalized = str(label).strip().upper()
    mapping = {"BEARISH": 0, "NEUTRAL": 1, "BULLISH": 2}
    return mapping.get(normalized, 1)


def _int_to_label(value: int) -> str:
    mapping = {0: "BEARISH", 1: "NEUTRAL", 2: "BULLISH"}
    return mapping.get(value, "NEUTRAL")


def load_dataset(csv_path: Path) -> pd.DataFrame:
    frame = pd.read_csv(csv_path)
    required = {
        "hour_utc",
        "surprise",
        "delta_prev",
        "momentum_1m",
        "volume_spike",
        "volatility_hint",
        "direction_hint",
        "label",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Faltan columnas requeridas: {sorted(missing)}")
    return frame


def run_walk_forward(
    engine: NeuralEngine,
    frame: pd.DataFrame,
    train_ratio: float = 0.7,
    min_train_rows: int = 20,
) -> dict:
    split = max(min_train_rows, int(len(frame) * train_ratio))
    split = min(split, len(frame) - 1)
    train = frame.iloc[:split]
    test = frame.iloc[split:]

    historical_data = [
        {
            "x": [
                float(row.hour_utc),
                float(row.surprise),
                float(row.delta_prev),
                float(row.momentum_1m),
                float(row.volume_spike),
                float(row.volatility_hint),
                float(row.direction_hint),
            ],
            "y": _label_to_int(row.label),
        }
        for row in train.itertuples(index=False)
    ]

    train_out = engine.train(historical_data)

    y_true = []
    y_pred = []
    trade_scores = []
    for row in test.itertuples(index=False):
        features = {
            "hour_utc": float(row.hour_utc),
            "surprise": float(row.surprise),
            "delta_prev": float(row.delta_prev),
            "momentum_1m": float(row.momentum_1m),
            "volume_spike": float(row.volume_spike),
            "volatility_hint": float(row.volatility_hint),
            "direction_hint": float(row.direction_hint),
        }
        pred = engine.predict(features)
        y_true.append(_label_to_int(row.label))
        y_pred.append(_label_to_int(pred["direction"]))
        trade_scores.append(float(pred["tradeability_score"]))

    if not y_true:
        return {
            "status": "insufficient_test_data",
            "train": train_out,
            "rows": len(frame),
        }

    y_true_arr = np.array(y_true)
    y_pred_arr = np.array(y_pred)
    accuracy = float((y_true_arr == y_pred_arr).mean())
    directional_mask = y_true_arr != 1
    directional_accuracy = (
        float((y_true_arr[directional_mask] == y_pred_arr[directional_mask]).mean())
        if directional_mask.any()
        else 0.0
    )

    return {
        "status": "ok",
        "rows": len(frame),
        "train_rows": len(train),
        "test_rows": len(test),
        "accuracy": accuracy,
        "directional_accuracy": directional_accuracy,
        "avg_tradeability_score": float(np.mean(trade_scores)),
        "train": train_out,
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluador Fase 0 (walk-forward)")
    parser.add_argument("--csv", required=True, help="Ruta al CSV histórico etiquetado")
    parser.add_argument("--config", default="config/config.yaml", help="Ruta config YAML")
    parser.add_argument("--train-ratio", type=float, default=0.7, help="Proporción de entrenamiento")
    parser.add_argument("--min-train-rows", type=int, default=20, help="Mínimo de filas para entrenamiento")
    parser.add_argument("--save-metrics", action="store_true", help="Guardar métricas en Supabase daily_metrics")
    parser.add_argument("--metrics-date", default="", help="Fecha YYYY-MM-DD para guardar métricas")
    args = parser.parse_args()

    from core.config_loader import load_config

    config = load_config(args.config)
    engine = NeuralEngine(config)

    frame = load_dataset(Path(args.csv))
    result = run_walk_forward(
        engine,
        frame,
        train_ratio=args.train_ratio,
        min_train_rows=args.min_train_rows,
    )

    if args.save_metrics:
        db = SupabaseDB(config)
        date_value = args.metrics_date or datetime.now(timezone.utc).date().isoformat()
        notes = (
            f"phase0_eval rows={result.get('rows', 0)} "
            f"train={result.get('train_rows', 0)} test={result.get('test_rows', 0)}"
        )
        payload = {
            "date": date_value,
            "nn_accuracy": result.get("accuracy"),
            "simulated_profit_pct": 0.0,
            "chop_avoided_count": 0,
            "notes": notes,
        }
        db.upsert_daily_metrics(payload)
        result["saved_metrics_date"] = date_value

    print(result)


if __name__ == "__main__":
    main()
