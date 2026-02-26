# Changelog

## 2026-02-26

### Added
- Estructura completa `btc_scalping_bot/` modular para escalabilidad.
- Configuración inicial en `config/config.yaml` y `.env.example`.
- Núcleo:
  - `core/config_loader.py`
  - `core/logger.py`
  - `core/database.py`
  - `core/risk_engine.py`
  - `core/profit_allocator.py`
- Módulos:
  - Scraper Investing: `modules/scraper/investing_scraper.py`
  - LLM Groq: `modules/llm_oracle/groq_client.py`
  - NN y features: `modules/neural_engine/model.py`, `modules/neural_engine/features.py`
  - Señales: `modules/signal_generator/signal.py`
  - Ejecución CCXT testnet/simulada: `modules/execution/ccxt_client.py`
- Orquestador asíncrono en `main.py` con ciclo cada 15 min y allocator horario.
- Dependencias en `requirements.txt`.
- Contenedor base en `Dockerfile`.
- Test unitario inicial en `tests/test_risk_engine.py`.
- Documentación de instalación, tablas SQL y roadmap en `README.md`.

### Changed
- `modules/llm_oracle/groq_client.py` ahora fuerza formato JSON (`response_format`) y normaliza `direction_hint`, `volatility_hint`, `reason`.
- `core/database.py` agrega métodos de lectura diaria para eventos, predicciones y trades.
- `main.py` incorpora resumen diario automático al cierre de sesión (21:00 UTC).

### Added (Iteración Semana 2)
- `core/daily_summary.py` para consolidar métricas de sesión y persistir en `daily_metrics`.
- `scripts/evaluate_phase0.py` para evaluación walk-forward sobre dataset etiquetado.
- `tests/test_groq_client.py` para validar parseo y normalización del cliente Groq.
- `scripts/export_phase0_dataset.py` para generar dataset CSV de Fase 0 desde Supabase.
- `data/historical_events_labeled.sample.csv` como muestra inicial para ejecutar evaluación.
- `tests/test_export_phase0_dataset.py` para validar la construcción de dataset.

### Changed (Iteración continua)
- `main.py` ahora guarda contexto LLM junto a cada predicción (`llm_direction_hint`, `llm_volatility_hint`, `llm_reason`).
- `scripts/evaluate_phase0.py` añade parámetros `--train-ratio`, `--min-train-rows`, `--save-metrics`, `--metrics-date`.

### Added (Documentación operativa)
- `docs/ITERATION_PLAYBOOK.md` con enfoque pre-primera iteración: `.env`, data lineage, ciclo de iteración, checklist y criterios go/no-go.

### Added (Preflight automático)
- `scripts/preflight_check.py` para validar entorno antes de cada iteración (`.env`, paquetes, config, tablas Supabase).
- `tests/test_preflight_check.py` para validaciones unitarias de reglas de preflight.

### Changed (Documentación)
- `README.md` agrega sección de enfoque antes de primera iteración y referencia al playbook.
- `.env.example` reorganizado por bloques para configuración más clara.
- `docs/ITERATION_PLAYBOOK.md` ahora incluye preflight obligatorio y flags `--skip-supabase` / `--strict`.
