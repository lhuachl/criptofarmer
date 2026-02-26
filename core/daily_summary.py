from __future__ import annotations

from datetime import date
from typing import Any


class DailySummaryService:
    def __init__(self, db, min_tradeability_score: float = 0.65):
        self.db = db
        self.min_tradeability_score = min_tradeability_score

    def build_and_store(self, target_date: date) -> dict[str, Any]:
        events = self.db.list_events_for_date(target_date)
        predictions = self.db.list_predictions_for_date(target_date)
        trades = self.db.list_trades_for_date(target_date)

        total_events = len(events)
        total_predictions = len(predictions)
        total_trades = len(trades)

        strong_signal_count = sum(
            1 for row in predictions if float(row.get("tradeability_score", 0.0)) >= self.min_tradeability_score
        )
        chop_avoided_count = max(total_predictions - strong_signal_count, 0)

        avg_confidence = (
            sum(float(row.get("confidence", 0.0)) for row in predictions) / total_predictions
            if total_predictions
            else 0.0
        )

        simulated_profit_pct = 0.0
        notes = (
            f"events={total_events}; predictions={total_predictions}; "
            f"trades={total_trades}; avg_confidence={avg_confidence:.4f}"
        )

        payload = {
            "date": target_date.isoformat(),
            "nn_accuracy": None,
            "simulated_profit_pct": simulated_profit_pct,
            "chop_avoided_count": chop_avoided_count,
            "notes": notes,
        }
        self.db.upsert_daily_metrics(payload)

        return {
            "date": target_date.isoformat(),
            "total_events": total_events,
            "total_predictions": total_predictions,
            "total_trades": total_trades,
            "chop_avoided_count": chop_avoided_count,
            "avg_confidence": avg_confidence,
            "simulated_profit_pct": simulated_profit_pct,
        }
