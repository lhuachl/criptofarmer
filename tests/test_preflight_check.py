from scripts.preflight_check import check_config_values, summarize


def test_check_config_values_profit_split_fail_when_not_one():
    config = {
        "risk": {
            "max_risk_per_trade_pct": 0.75,
            "leverage_min": 8,
            "leverage_max": 15,
        },
        "execution": {"min_tradeability_score": 0.65},
        "profit_split": {
            "long_term_btc": 0.70,
            "compounding": 0.20,
            "support_fund": 0.07,
            "emergency": 0.05,
        },
        "binance": {"testnet": True},
    }

    results = check_config_values(config)
    by_name = {row["name"]: row for row in results}

    assert by_name["config:profit_split"]["status"] == "fail"


def test_summarize_returns_warn_state_without_failures():
    data = [
        {"name": "a", "status": "ok", "details": ""},
        {"name": "b", "status": "warn", "details": ""},
    ]
    out = summarize(data)
    assert out["status"] == "warn"
    assert out["fail"] == 0
