from __future__ import annotations

from core.risk_engine import score_to_leverage


class SignalGenerator:
    def __init__(self, config):
        self.config = config
        self.exec_cfg = config["execution"]
        self.risk_cfg = config["risk"]

    def generate(self, prediction: dict) -> dict:
        score = float(prediction.get("tradeability_score", 0.0))
        direction = prediction.get("direction", "NEUTRAL")

        if score < self.exec_cfg["min_tradeability_score"] or direction == "NEUTRAL":
            return {
                "action": "FLAT",
                "reason": "score_below_threshold_or_neutral",
                "score": score,
            }

        leverage = score_to_leverage(
            score,
            self.risk_cfg["leverage_min"],
            self.risk_cfg["leverage_max"],
        )

        return {
            "action": "OPEN",
            "side": "buy" if direction == "BULLISH" else "sell",
            "score": score,
            "confidence": prediction.get("confidence", 0.0),
            "leverage": leverage,
            "tp_pct_range": [self.exec_cfg["tp_pct_min"], self.exec_cfg["tp_pct_max"]],
            "sl_pct_range": [self.exec_cfg["sl_pct_min"], self.exec_cfg["sl_pct_max"]],
            "max_hold_minutes": self.config["trading"]["max_hold_minutes"],
        }
