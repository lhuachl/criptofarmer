from __future__ import annotations


def calculate_position_size_usdt(
    account_equity_usdt: float,
    entry_price: float,
    stop_loss_pct: float,
    max_risk_per_trade_pct: float,
) -> float:
    if account_equity_usdt <= 0 or entry_price <= 0:
        return 0.0
    if stop_loss_pct <= 0 or max_risk_per_trade_pct <= 0:
        return 0.0

    risk_amount = account_equity_usdt * (max_risk_per_trade_pct / 100)
    move_per_btc = entry_price * (stop_loss_pct / 100)
    if move_per_btc == 0:
        return 0.0

    btc_size = risk_amount / move_per_btc
    position_notional_usdt = btc_size * entry_price
    return max(position_notional_usdt, 0.0)


def score_to_leverage(score: float, leverage_min: int, leverage_max: int) -> int:
    bounded_score = max(0.0, min(score, 1.0))
    return int(round(leverage_min + (leverage_max - leverage_min) * bounded_score))
