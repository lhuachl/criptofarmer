# BTC Scalping Bot (Binance Futures + Investing 3★ + NN + Supabase)

Sistema modular para scalping en BTC/USDT Perpetual orientado a eventos macro de **3 estrellas** (Investing.com), con filtrado de tradeabilidad vía red neuronal y trazabilidad total en Supabase.

## Alcance actual (Semana 1 + base Semana 2)

- Estructura modular completa (`core`, `modules`, `config`, `tests`).
- `SupabaseDB` implementado con inserts base.
- `InvestingScraper` con Playwright + stealth y filtro de 3 estrellas por país.
- `NeuralEngine` base (MLP) con `predict` + `train`.
- `SignalGenerator` con regla `score >= 0.65` y `FLAT` automático.
- Loop asíncrono principal cada 15 min en ventana 13:00-21:00 UTC.
- `ProfitAllocator` inicial con registro de transferencias.
- `GroqOracle` con parseo JSON robusto y normalización de salida.
- Resumen diario automático a las 21:00 UTC con persistencia en `daily_metrics`.
- Evaluador `Fase 0` tipo walk-forward para medir precisión NN sobre dataset etiquetado.

## Arquitectura

```text
btc_scalping_bot/
├── config/config.yaml
├── core/
├── modules/
├── data/
├── logs/
├── tests/
├── .env.example
├── requirements.txt
├── Dockerfile
└── main.py
```

## Requisitos

- Python 3.12+
- Cuenta Supabase (free tier)
- API keys para Binance testnet + Groq (opcional)

## Instalación

```bash
cd btc_scalping_bot
uv venv
uv pip install -r requirements.txt
uv run python -m playwright install chromium
cp .env.example .env
```

## Configuración

1. Edita `.env`:
   - `SUPABASE_URL`
   - `SUPABASE_KEY`
   - `BINANCE_API_KEY`
   - `BINANCE_API_SECRET`
   - `GROQ_API_KEY`

2. Ajusta `config/config.yaml` según tu operación.

## Enfoque antes de la primera iteración

- Define entorno como **testnet** y no cambies a live hasta cerrar Fase 0/Fase 1.
- Verifica conexión y escritura en Supabase desde día 1.
- Ejecuta ciclo completo: recolección -> exportación dataset -> evaluación -> métricas -> decisión.
- Documenta cada cambio y resultado en `CHANGELOG.md`.

Guía completa de iteración, data lineage y checklist operativo:

- `docs/ITERATION_PLAYBOOK.md`

Preflight recomendado antes de cada corrida:

```bash
cd btc_scalping_bot
uv run python scripts/preflight_check.py
```

## Tablas recomendadas en Supabase (MVP)

```sql
create table if not exists events_3stars (
  id bigint generated always as identity primary key,
  scraped_at timestamptz,
  timestamp text,
  country text,
  event_name text,
  actual text,
  forecast text,
  previous text,
  impact_stars int,
  source text
);

create table if not exists nn_predictions (
  id bigint generated always as identity primary key,
  event_id bigint references events_3stars(id),
  direction text,
  tradeability_score float8,
  confidence float8,
  class_probs jsonb,
  created_at timestamptz default now()
);

create table if not exists trades (
  id bigint generated always as identity primary key,
  event_id bigint,
  symbol text,
  side text,
  status text,
  leverage int,
  score float8,
  confidence float8,
  opened_at timestamptz
);

create table if not exists daily_metrics (
  date date primary key,
  nn_accuracy float8,
  simulated_profit_pct float8,
  chop_avoided_count int,
  notes text
);

create table if not exists regime_states (
  id bigint generated always as identity primary key,
  ts timestamptz default now(),
  regime text,
  confidence float8,
  details jsonb
);

create table if not exists profit_transfers (
  id bigint generated always as identity primary key,
  timestamp timestamptz,
  realized_pnl float8,
  long_term_btc float8,
  compounding float8,
  support_fund float8,
  emergency float8,
  long_term_result jsonb,
  support_result jsonb,
  emergency_result jsonb
);
```

## Ejecución

```bash
cd btc_scalping_bot
uv run python main.py
```

## Testing

```bash
cd btc_scalping_bot
./.venv/bin/python -m pytest -q
```

## Evaluador Fase 0 (walk-forward)

Dataset requerido (CSV etiquetado) con columnas:

- `hour_utc`
- `surprise`
- `delta_prev`
- `momentum_1m`
- `volume_spike`
- `volatility_hint`
- `direction_hint`
- `label` (`BEARISH`, `NEUTRAL`, `BULLISH`)

Ejecutar:

```bash
cd btc_scalping_bot
uv run python scripts/evaluate_phase0.py --csv data/historical_events_labeled.csv
```

Guardar métricas de evaluación en Supabase (`daily_metrics`):

```bash
cd btc_scalping_bot
uv run python scripts/evaluate_phase0.py \
  --csv data/historical_events_labeled.csv \
  --save-metrics \
  --metrics-date 2026-02-26
```

## Exportar dataset Fase 0 desde Supabase

Este exportador crea un CSV base para entrenamiento/evaluación usando eventos y predicciones existentes.

```bash
cd btc_scalping_bot
uv run python scripts/export_phase0_dataset.py --out data/historical_events_labeled.csv --limit 500
```

Incluye etiqueta `label` heurística como punto de arranque. Para validación real de modelo, reemplázala con etiqueta basada en movimiento post-release (ground truth).

También tienes un dataset de ejemplo en `data/historical_events_labeled.sample.csv`.

## Roadmap por fases

- **Semana 2**: dataset de entrenamiento real, calibración de umbral y métricas por régimen.
- **Semanas 3-4**: ejecución testnet completa con gestión real de TP/SL/hold/2 trades.
- **Mes 2+**: walk-forward backtest y reentrenamiento cada 28 días.

## Seguridad y riesgo

- Este repositorio está preparado para **testnet** por defecto.
- No subir `.env` ni llaves API.
- Trading real implica riesgo alto; validar exhaustivamente antes de producción.
