from __future__ import annotations

from datetime import datetime, timezone


class ProfitAllocator:
    def __init__(self, config, exchange, db):
        self.config = config
        self.exchange = exchange
        self.db = db
        self.split = config["profit_split"]

    async def allocate_profits(self):
        realized_pnl = await self.exchange.fetch_realized_pnl()
        if realized_pnl <= 0:
            return {"status": "no_profit", "realized_pnl": realized_pnl}

        long_term_amount = realized_pnl * self.split["long_term_btc"]
        compounding_amount = realized_pnl * self.split["compounding"]
        support_amount = realized_pnl * self.split["support_fund"]
        emergency_amount = realized_pnl * self.split["emergency"]

        long_term_result = await self.exchange.buy_spot_btc(long_term_amount)
        support_result = await self.exchange.transfer_support_fund(support_amount)
        emergency_result = await self.exchange.transfer_emergency_fund(emergency_amount)

        allocation_log = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "realized_pnl": realized_pnl,
            "long_term_btc": long_term_amount,
            "compounding": compounding_amount,
            "support_fund": support_amount,
            "emergency": emergency_amount,
            "long_term_result": long_term_result,
            "support_result": support_result,
            "emergency_result": emergency_result,
        }

        self.db.log_profit_transfer(allocation_log)
        return {"status": "ok", **allocation_log}
