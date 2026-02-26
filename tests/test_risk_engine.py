from core.risk_engine import calculate_position_size_usdt, score_to_leverage


def test_calculate_position_size_usdt_positive_case():
    value = calculate_position_size_usdt(
        account_equity_usdt=1000,
        entry_price=100000,
        stop_loss_pct=1.0,
        max_risk_per_trade_pct=0.75,
    )
    assert value > 0


def test_score_to_leverage_range():
    leverage = score_to_leverage(0.65, leverage_min=8, leverage_max=15)
    assert 8 <= leverage <= 15
