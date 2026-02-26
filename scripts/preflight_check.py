from __future__ import annotations

import argparse
import importlib
import json
import os
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.config_loader import load_config
from core.database import SupabaseDB


REQUIRED_ENV_VARS = [
    "SUPABASE_URL",
    "SUPABASE_KEY",
    "BINANCE_API_KEY",
    "BINANCE_API_SECRET",
    "GROQ_API_KEY",
]

REQUIRED_PACKAGES = [
    "ccxt",
    "playwright",
    "supabase",
    "groq",
    "torch",
    "pandas",
    "numpy",
    "yaml",
]

REQUIRED_TABLES = [
    "events_3stars",
    "nn_predictions",
    "trades",
    "daily_metrics",
    "regime_states",
    "profit_transfers",
]


def _ok(name: str, details: str = "") -> dict[str, Any]:
    return {"name": name, "status": "ok", "details": details}


def _warn(name: str, details: str = "") -> dict[str, Any]:
    return {"name": name, "status": "warn", "details": details}


def _fail(name: str, details: str = "") -> dict[str, Any]:
    return {"name": name, "status": "fail", "details": details}


def check_env(required_vars: list[str]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for var in required_vars:
        value = os.getenv(var, "").strip()
        if value:
            results.append(_ok(f"env:{var}", "present"))
        else:
            results.append(_fail(f"env:{var}", "missing or empty"))
    return results


def check_packages(packages: list[str]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for pkg in packages:
        try:
            importlib.import_module(pkg)
            results.append(_ok(f"pkg:{pkg}", "importable"))
        except Exception as exc:
            results.append(_fail(f"pkg:{pkg}", str(exc)))
    return results


def check_config_values(config: dict[str, Any]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []

    risk_pct = float(config["risk"]["max_risk_per_trade_pct"])
    if risk_pct <= 0 or risk_pct > 1.0:
        results.append(_warn("config:risk.max_risk_per_trade_pct", f"current={risk_pct}; expected <=1.0"))
    else:
        results.append(_ok("config:risk.max_risk_per_trade_pct", f"current={risk_pct}"))

    leverage_min = int(config["risk"]["leverage_min"])
    leverage_max = int(config["risk"]["leverage_max"])
    if leverage_min <= 0 or leverage_max < leverage_min:
        results.append(_fail("config:risk.leverage", f"invalid range {leverage_min}-{leverage_max}"))
    else:
        results.append(_ok("config:risk.leverage", f"range {leverage_min}-{leverage_max}"))

    score_threshold = float(config["execution"]["min_tradeability_score"])
    if not 0.0 <= score_threshold <= 1.0:
        results.append(_fail("config:execution.min_tradeability_score", f"out of range {score_threshold}"))
    else:
        results.append(_ok("config:execution.min_tradeability_score", f"current={score_threshold}"))

    split = config["profit_split"]
    split_sum = float(split["long_term_btc"] + split["compounding"] + split["support_fund"] + split["emergency"])
    if abs(split_sum - 1.0) > 1e-8:
        results.append(_fail("config:profit_split", f"sum={split_sum}; expected=1.0"))
    else:
        results.append(_ok("config:profit_split", f"sum={split_sum}"))

    testnet = bool(config["binance"].get("testnet", True))
    if testnet:
        results.append(_ok("config:binance.testnet", "true"))
    else:
        results.append(_warn("config:binance.testnet", "false (live mode)"))

    return results


def check_supabase_tables(config: dict[str, Any], tables: list[str]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    try:
        db = SupabaseDB(config)
    except Exception as exc:
        return [_fail("supabase:init", str(exc))]

    for table in tables:
        try:
            db.client.table(table).select("*").limit(1).execute()
            results.append(_ok(f"supabase:table:{table}", "reachable"))
        except Exception as exc:
            results.append(_fail(f"supabase:table:{table}", str(exc)))
    return results


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    fail_count = sum(1 for item in results if item["status"] == "fail")
    warn_count = sum(1 for item in results if item["status"] == "warn")
    ok_count = sum(1 for item in results if item["status"] == "ok")

    status = "ok"
    if fail_count > 0:
        status = "fail"
    elif warn_count > 0:
        status = "warn"

    return {
        "status": status,
        "ok": ok_count,
        "warn": warn_count,
        "fail": fail_count,
        "checks": results,
    }


def run_preflight(config_path: str, skip_supabase: bool = False) -> dict[str, Any]:
    config = load_config(config_path)

    results: list[dict[str, Any]] = []
    results.extend(check_env(REQUIRED_ENV_VARS))
    results.extend(check_packages(REQUIRED_PACKAGES))
    results.extend(check_config_values(config))

    if skip_supabase:
        results.append(_warn("supabase:skip", "table checks skipped by flag"))
    else:
        results.extend(check_supabase_tables(config, REQUIRED_TABLES))

    return summarize(results)


def main() -> None:
    parser = argparse.ArgumentParser(description="Preflight check antes de cada iteración")
    parser.add_argument("--config", default="config/config.yaml", help="Ruta a config YAML")
    parser.add_argument("--skip-supabase", action="store_true", help="Omitir validación de tablas Supabase")
    parser.add_argument("--strict", action="store_true", help="Falla con exit code 1 si hay warnings")
    args = parser.parse_args()

    report = run_preflight(args.config, skip_supabase=args.skip_supabase)
    print(json.dumps(report, indent=2, ensure_ascii=False))

    if report["status"] == "fail":
        raise SystemExit(1)
    if args.strict and report["status"] == "warn":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
