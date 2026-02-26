from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import ccxt.async_support as ccxt


class CCXTExecutionClient:
    def __init__(self, config):
        self.config = config
        binance_cfg = config["binance"]

        options = {"defaultType": "future"}
        if binance_cfg.get("testnet", True):
            options["defaultType"] = "future"

        self.exchange = ccxt.binanceusdm(
            {
                "apiKey": binance_cfg.get("api_key", ""),
                "secret": binance_cfg.get("api_secret", ""),
                "enableRateLimit": True,
                "options": options,
            }
        )

        if binance_cfg.get("testnet", True):
            self.exchange.set_sandbox_mode(True)

    async def close(self):
        await self.exchange.close()

    async def fetch_account_equity_usdt(self) -> float:
        balance = await self.exchange.fetch_balance()
        total = balance.get("total", {})
        return float(total.get("USDT", 0.0))

    async def fetch_realized_pnl(self) -> float:
        return 0.0

    async def create_market_order(self, symbol: str, side: str, amount: float, params: dict[str, Any] | None = None):
        payload = params or {}
        return await self.exchange.create_order(symbol, "market", side, amount, None, payload)

    async def buy_spot_btc(self, amount_usdt: float):
        if amount_usdt <= 0:
            return {"status": "skipped", "reason": "amount<=0"}
        return {
            "status": "simulated",
            "action": "buy_spot_btc",
            "amount_usdt": amount_usdt,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    async def transfer_support_fund(self, amount_usdt: float):
        return {
            "status": "simulated",
            "action": "transfer_support_fund",
            "amount_usdt": amount_usdt,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    async def transfer_emergency_fund(self, amount_usdt: float):
        return {
            "status": "simulated",
            "action": "transfer_emergency_fund",
            "amount_usdt": amount_usdt,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
