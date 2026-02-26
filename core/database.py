from __future__ import annotations

from datetime import date
from typing import Any

from supabase import Client, create_client


class SupabaseDB:
    def __init__(self, config):
        supabase_cfg = config.get("supabase", {})
        self.events_table = supabase_cfg.get("events_table", "events_3stars")
        self.predictions_table = supabase_cfg.get("predictions_table", "nn_predictions")
        self.trades_table = supabase_cfg.get("trades_table", "trades")
        self.daily_metrics_table = supabase_cfg.get("daily_metrics_table", "daily_metrics")
        self.regime_states_table = supabase_cfg.get("regime_states_table", "regime_states")

        url = supabase_cfg.get("url", "")
        key = supabase_cfg.get("key", "")
        if not url or not key:
            raise ValueError("SUPABASE_URL y SUPABASE_KEY son obligatorios para inicializar SupabaseDB")

        self.client: Client = create_client(url, key)

    def insert_event(self, data):
        response = self.client.table(self.events_table).insert(data).execute()
        return response.data

    def insert_prediction(self, event_id, nn_data):
        payload = {"event_id": event_id, **nn_data}
        response = self.client.table(self.predictions_table).insert(payload).execute()
        return response.data

    def insert_trade(self, trade_data):
        response = self.client.table(self.trades_table).insert(trade_data).execute()
        return response.data

    def get_daily_metrics(self, date):
        response = (
            self.client.table(self.daily_metrics_table)
            .select("*")
            .eq("date", str(date))
            .limit(1)
            .execute()
        )
        return response.data

    def upsert_daily_metrics(self, data: dict[str, Any]):
        response = self.client.table(self.daily_metrics_table).upsert(data).execute()
        return response.data

    def insert_regime_state(self, data: dict[str, Any]):
        response = self.client.table(self.regime_states_table).insert(data).execute()
        return response.data

    def log_profit_transfer(self, transfer_data: dict[str, Any]):
        response = self.client.table("profit_transfers").insert(transfer_data).execute()
        return response.data

    def list_events_for_date(self, target_date: date):
        date_start = f"{target_date.isoformat()}T00:00:00+00:00"
        date_end = f"{target_date.isoformat()}T23:59:59+00:00"
        response = (
            self.client.table(self.events_table)
            .select("*")
            .gte("scraped_at", date_start)
            .lte("scraped_at", date_end)
            .execute()
        )
        return response.data or []

    def list_predictions_for_date(self, target_date: date):
        date_start = f"{target_date.isoformat()}T00:00:00+00:00"
        date_end = f"{target_date.isoformat()}T23:59:59+00:00"
        response = (
            self.client.table(self.predictions_table)
            .select("*")
            .gte("created_at", date_start)
            .lte("created_at", date_end)
            .execute()
        )
        return response.data or []

    def list_trades_for_date(self, target_date: date):
        date_start = f"{target_date.isoformat()}T00:00:00+00:00"
        date_end = f"{target_date.isoformat()}T23:59:59+00:00"
        response = (
            self.client.table(self.trades_table)
            .select("*")
            .gte("opened_at", date_start)
            .lte("opened_at", date_end)
            .execute()
        )
        return response.data or []
