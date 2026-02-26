# Playbook de Iteración (Pre-Primera Iteración)

Este documento define el enfoque operativo para iterar de forma segura y reproducible antes de pasar a una primera iteración de trading en testnet.

## 1) Objetivo de cada iteración

Cada iteración debe producir tres salidas verificables:

1. **Datos nuevos confiables** en Supabase.
2. **Métricas de calidad** (`daily_metrics`) para decidir continuar o ajustar.
3. **Cambios documentados** (`CHANGELOG.md`) con comandos exactos para reproducir.

Si una iteración no produce esas tres salidas, se considera incompleta.

## 2) Variables de entorno (.env)

Copiar base:

```bash
cp .env.example .env
```

Variables requeridas:

- `SUPABASE_URL`: URL del proyecto Supabase.
- `SUPABASE_KEY`: key para insertar/consultar tablas.
- `BINANCE_API_KEY`: API key Binance (testnet al inicio).
- `BINANCE_API_SECRET`: API secret Binance.
- `GROQ_API_KEY`: API key para análisis LLM.

Variables de wallets internas:

- `SUPPORT_WALLET`: destino del fondo de apoyo.
- `EMERGENCY_WALLET`: destino de reserva de emergencia.

Regla crítica:

- Nunca subir `.env` a git.
- Rotar keys si fueron expuestas accidentalmente.

## 3) De dónde sale cada dato (data lineage)

### Eventos macro

- **Origen**: Investing economic calendar.
- **Módulo**: `modules/scraper/investing_scraper.py`.
- **Frecuencia**: cada 15 min dentro de 13:00-21:00 UTC.
- **Filtro**: 3 estrellas + países configurados.
- **Destino**: tabla `events_3stars`.

### Contexto LLM

- **Origen**: Groq API.
- **Módulo**: `modules/llm_oracle/groq_client.py`.
- **Salida**: `direction_hint`, `volatility_hint`, `reason`.
- **Destino**: campos `llm_*` dentro de `nn_predictions`.

### Features y predicción NN

- **Origen**: combinación evento + contexto LLM + snapshot de mercado.
- **Módulos**: `modules/neural_engine/features.py` y `modules/neural_engine/model.py`.
- **Destino**: `nn_predictions`.

### Señales y trades

- **Origen**: `tradeability_score` + umbral (0.65).
- **Módulo**: `modules/signal_generator/signal.py`.
- **Ejecución**: `modules/execution/ccxt_client.py`.
- **Destino**: tabla `trades`.

### Métricas diarias

- **Origen**: consolidación al cierre de sesión.
- **Módulo**: `core/daily_summary.py`.
- **Destino**: `daily_metrics`.

### Dataset Fase 0

- **Origen**: exportador desde Supabase.
- **Módulo**: `scripts/export_phase0_dataset.py`.
- **Salida**: `data/historical_events_labeled.csv`.
- **Nota**: label inicial es heurística y debe sustituirse por ground truth real post-release.

## 4) Ciclo de iteración recomendado

## Paso A: Preparación (una sola vez)

```bash
uv venv
uv pip install -r requirements.txt
uv run python -m playwright install chromium
```

Crear tablas en Supabase (ver README) y validar conexión.

## Paso B: Recolección de datos

Antes de correr el bot, ejecutar preflight:

```bash
uv run python scripts/preflight_check.py
```

Opciones útiles:

```bash
uv run python scripts/preflight_check.py --skip-supabase
uv run python scripts/preflight_check.py --strict
```

Correr bot en ventana operativa:

```bash
uv run python main.py
```

Objetivo mínimo para Fase 0:

- 40+ eventos reales en `events_3stars`.
- Predicciones asociadas en `nn_predictions`.

## Paso C: Construcción de dataset

```bash
uv run python scripts/export_phase0_dataset.py --out data/historical_events_labeled.csv --limit 500
```

## Paso D: Evaluación

```bash
uv run python scripts/evaluate_phase0.py --csv data/historical_events_labeled.csv --save-metrics
```

## Paso E: Decisión go/no-go

Criterios sugeridos para avanzar de iteración:

- `directional_accuracy` no decrece en 3 corridas consecutivas.
- `chop_avoided_count` sube o se mantiene.
- Error operativo del bot = 0 en ventana completa.

Si no cumple:

- Ajustar features/umbral y repetir ciclo.

## 5) Checklist antes de primera iteración real (testnet)

- `binance.testnet: true` en config.
- Límite de 2 trades simultáneos activo.
- Riesgo por trade 0.75% verificado.
- Logs en `logs/` escribiendo correctamente.
- Inserciones en Supabase confirmadas para `events_3stars`, `nn_predictions`, `trades`, `daily_metrics`.
- Script de evaluación ejecuta sin errores.
- Changelog actualizado.

## 6) Cadencia de documentación por iteración

En cada iteración registrar en `CHANGELOG.md`:

1. Qué se cambió.
2. Qué se validó (tests/comandos).
3. Resultado de métricas clave.
4. Decisión para la siguiente iteración.

Formato recomendado:

- `Added`: componentes nuevos.
- `Changed`: ajustes en lógica.
- `Fixed`: errores corregidos.
- `Validation`: comandos ejecutados y estado.

## 7) Fuentes de verdad del proyecto

- Configuración de estrategia: `config/config.yaml`.
- Secretos y credenciales: `.env` local.
- Estado operacional diario: `daily_metrics` en Supabase.
- Evidencia de cambios: `CHANGELOG.md`.

## 8) Qué valida el preflight

- Variables críticas en `.env`.
- Paquetes necesarios importables en el entorno.
- Consistencia de `config.yaml` (riesgo, leverage, score, splits).
- Estado de `binance.testnet` (warning si está en live).
- Reachability de tablas principales en Supabase.
