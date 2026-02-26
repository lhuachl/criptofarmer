from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

from core.config_loader import load_config
from core.database import SupabaseDB
from core.daily_summary import DailySummaryService
from core.logger import setup_logger
from core.profit_allocator import ProfitAllocator
from modules.execution.ccxt_client import CCXTExecutionClient
from modules.llm_oracle.groq_client import GroqOracle
from modules.neural_engine.features import FeatureBuilder
from modules.neural_engine.model import NeuralEngine
from modules.scraper.investing_scraper import InvestingScraper
from modules.signal_generator.signal import SignalGenerator


logger = setup_logger()


def _in_window(config: dict) -> bool:
    now_utc = datetime.now(timezone.utc)
    start = int(config["trading"]["window_start_utc"])
    end = int(config["trading"]["window_end_utc"])
    return start <= now_utc.hour < end


async def _run_cycle(
    config: dict,
    db: SupabaseDB,
    scraper: InvestingScraper,
    llm: GroqOracle,
    neural: NeuralEngine,
    signals: SignalGenerator,
    exchange: CCXTExecutionClient,
):
    if not _in_window(config):
        logger.info("Fuera de ventana operativa UTC, esperando siguiente ciclo.")
        return

    events = await scraper.get_3star_events()
    if not events:
        logger.info("No se detectaron eventos de 3 estrellas en este ciclo.")
        return

    open_trades = 0
    max_open = int(config["trading"]["max_trades_simultaneous"])
    feature_builder = FeatureBuilder()

    for event in events:
        inserted_event = db.insert_event(event)
        event_id = inserted_event[0].get("id") if inserted_event else None

        llm_analysis = llm.analyze_event(event)
        market_snapshot = {"momentum_1m": 0.0, "volume_spike": 0.0}
        features = feature_builder.build(event, llm_analysis, market_snapshot)

        prediction = neural.predict(features)
        prediction_payload = {
            **prediction,
            "llm_direction_hint": llm_analysis.get("direction_hint", "NEUTRAL"),
            "llm_volatility_hint": llm_analysis.get("volatility_hint", 0.5),
            "llm_reason": llm_analysis.get("reason", "n/a"),
        }
        db.insert_prediction(event_id, prediction_payload)

        signal = signals.generate(prediction)
        logger.info("Event=%s Signal=%s", event.get("event_name"), signal)

        if signal.get("action") != "OPEN":
            continue

        if open_trades >= max_open:
            logger.info("Límite de trades simultáneos alcanzado, señal omitida.")
            continue

        open_trades += 1

        trade_data = {
            "event_id": event_id,
            "symbol": config["binance"]["symbol"],
            "side": signal["side"],
            "status": "simulated",
            "leverage": signal["leverage"],
            "score": signal["score"],
            "confidence": signal["confidence"],
            "opened_at": datetime.now(timezone.utc).isoformat(),
        }
        db.insert_trade(trade_data)


async def main():
    config = load_config("config/config.yaml")

    db = SupabaseDB(config)
    scraper = InvestingScraper(config)
    llm = GroqOracle(config)
    neural = NeuralEngine(config)
    signals = SignalGenerator(config)
    exchange = CCXTExecutionClient(config)
    allocator = ProfitAllocator(config, exchange, db)
    summary_service = DailySummaryService(db, config["execution"]["min_tradeability_score"])

    interval_min = int(config["scraper"]["check_interval_minutes"])
    summary_hour = int(config["trading"]["window_end_utc"])
    last_summary_date: str | None = None

    logger.info("Bot iniciado. Intervalo=%s min", interval_min)
    try:
        while True:
            await _run_cycle(config, db, scraper, llm, neural, signals, exchange)

            now = datetime.now(timezone.utc)
            if now.minute == 0 and _in_window(config):
                result = await allocator.allocate_profits()
                logger.info("Profit allocation: %s", result)

            summary_date = (now - timedelta(days=1)).date() if now.hour < summary_hour else now.date()
            if now.hour >= summary_hour and last_summary_date != summary_date.isoformat():
                summary = summary_service.build_and_store(summary_date)
                logger.info("Daily summary generated: %s", summary)
                last_summary_date = summary_date.isoformat()

            await asyncio.sleep(interval_min * 60)
    finally:
        await exchange.close()


if __name__ == "__main__":
    asyncio.run(main())
