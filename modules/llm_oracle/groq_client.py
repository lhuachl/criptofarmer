from __future__ import annotations

import json
from typing import Any

from groq import Groq


class GroqOracle:
    def __init__(self, config):
        self.config = config
        llm_cfg = config.get("llm", {})
        self.enabled = llm_cfg.get("enabled", True)
        self.model = llm_cfg.get("model", "llama-3.1-8b-instant")
        self.api_key = llm_cfg.get("api_key", "")
        self.client = Groq(api_key=self.api_key) if self.enabled and self.api_key else None

    def analyze_event(self, event: dict[str, Any]) -> dict[str, Any]:
        if not self.client:
            return {
                "direction_hint": "NEUTRAL",
                "volatility_hint": 0.5,
                "reason": "groq_disabled_or_missing_key",
            }

        prompt = (
            "Analiza el posible impacto direccional corto en BTC/USDT por este evento macro y responde JSON "
            "con direction_hint (BULLISH/BEARISH/NEUTRAL), volatility_hint (0-1), reason (corto).\n"
            f"Evento: {event}"
        )

        completion = self.client.chat.completions.create(
            model=self.model,
            temperature=0.1,
            messages=[
                {
                    "role": "system",
                    "content": "Eres un analista cuantitativo. Responde estrictamente JSON válido.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )

        content = completion.choices[0].message.content or ""
        parsed = self._safe_parse_json(content)
        normalized = self._normalize_output(parsed)
        normalized["raw"] = content
        return normalized

    def _safe_parse_json(self, content: str) -> dict[str, Any]:
        try:
            payload = json.loads(content)
            if isinstance(payload, dict):
                return payload
        except json.JSONDecodeError:
            pass
        return {}

    def _normalize_output(self, payload: dict[str, Any]) -> dict[str, Any]:
        direction_hint = str(payload.get("direction_hint", "NEUTRAL")).upper().strip()
        if direction_hint not in {"BULLISH", "BEARISH", "NEUTRAL"}:
            direction_hint = "NEUTRAL"

        try:
            volatility_hint = float(payload.get("volatility_hint", 0.5))
        except (TypeError, ValueError):
            volatility_hint = 0.5
        volatility_hint = max(0.0, min(volatility_hint, 1.0))

        reason = str(payload.get("reason", "parsed_json"))[:240]
        return {
            "direction_hint": direction_hint,
            "volatility_hint": volatility_hint,
            "reason": reason,
        }
