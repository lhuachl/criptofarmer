from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


def load_config(config_path: str | Path) -> dict[str, Any]:
    load_dotenv()

    path = Path(config_path)
    with path.open("r", encoding="utf-8") as handle:
        config: dict[str, Any] = yaml.safe_load(handle)

    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    if supabase_url:
        config["supabase"]["url"] = supabase_url
    if supabase_key:
        config["supabase"]["key"] = supabase_key

    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    if api_key:
        config["binance"]["api_key"] = api_key
    if api_secret:
        config["binance"]["api_secret"] = api_secret

    groq_api_key = os.getenv("GROQ_API_KEY", "")
    config.setdefault("llm", {})["api_key"] = groq_api_key

    support_wallet = os.getenv("SUPPORT_WALLET", "")
    emergency_wallet = os.getenv("EMERGENCY_WALLET", "")
    config["wallets"] = {
        "support": support_wallet,
        "emergency": emergency_wallet,
    }

    return config
