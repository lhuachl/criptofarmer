from modules.llm_oracle.groq_client import GroqOracle


def test_normalize_output_defaults_to_neutral_when_invalid_direction():
    oracle = GroqOracle({"llm": {"enabled": False}})
    normalized = oracle._normalize_output(
        {"direction_hint": "SIDEWAYS", "volatility_hint": 2.4, "reason": "x"}
    )
    assert normalized["direction_hint"] == "NEUTRAL"
    assert normalized["volatility_hint"] == 1.0


def test_safe_parse_json_invalid_returns_empty():
    oracle = GroqOracle({"llm": {"enabled": False}})
    parsed = oracle._safe_parse_json("not json")
    assert parsed == {}
