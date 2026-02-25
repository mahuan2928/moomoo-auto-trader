# Moomoo Auto Trader

An extensible framework for automated US equity trading using the **Moomoo / Futu Open API (OpenD)** for execution, paired with modular data ingestion (market, news, policy), NLP-based sentiment analysis, and strategy/risk orchestration.

## High-Level Architecture

```
+------------------------+          +----------------------+          +-----------------+
|  Data Ingestion Layer  |  ---->   |  Strategy & Risk     |  ---->   |  Execution Hub  |
|  - Futu quotes/level2  |          |  - Technical signals |          |  - Futu OpenD   |
|  - External APIs       |          |  - NLP sentiment     |          |  - Paper/live   |
|  - SEC/Fed feeds       |          |  - Risk guards       |          |  - Logging      |
+------------------------+          +----------------------+          +-----------------+
                                ^                                         |
                                |                                         v
                          +------------------+                     +-----------------+
                          |  Persistence     |  <---------------  |  Monitoring &   |
                          |  - SQLite/PG     |                     |  Alerting CLI   |
                          +------------------+                     +-----------------+
```

### Core modules (located under `src/moomoo_auto_trader`)

| Module            | Responsibility |
|-------------------|----------------|
| `config/`         | Settings management (dotenv, YAML, secret handling) |
| `core/`           | Event loop, scheduler, service lifecycle |
| `data/`           | Futu market adapter, optional external market APIs |
| `news/`           | News/policy feeds, NLP sentiment + classification |
| `strategy/`       | Signal engine, feature pipelines, portfolio logic |
| `risk/`           | Position sizing, exposure caps, compliance rules |
| `execution/`      | Order routing via Futu SDK (paper + live) |
| `cli/`            | Typer-based CLI entry points (run loops, backtests) |
| `utils/`          | Shared helpers (logging, time, persistence) |

## Futu / Moomoo OpenD Setup

1. **Install OpenD**
   - Download the latest OpenD gateway (macOS/Win) from [https://openapi.futunn.com/futu-api-doc/opend/intro.html](https://openapi.futunn.com/futu-api-doc/opend/intro.html).
   - Install & launch it locally (runs as a desktop tray app).

2. **Login & configure**
   - Sign in with the same Moomoo credentials you trade with.
   - In OpenD settings, enable: *API access*, *US trading permissions*, and *quote subscriptions* you need.
   - Note the **OpenD TCP port** (default 11111) and make sure `127.0.0.1:<port>` is reachable.

3. **Account binding**
   - Approve the client device inside OpenD; set a **trading password** (needed for order APIs).
   - Enable *paper trading* mode first; switch to live once strategies are validated.

4. **SDK credentials**
   - The client SDK connects using host/port only (no API key). Authentication happens through the logged-in OpenD instance.
   - Keep OpenD running whenever you run the automation. Without it, the SDK cannot reach Moomoo servers.

## Local Environment Setup

```bash
cd moomoo-auto-trader
python -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install -e .
cp .env.example .env  # (to be added) configure OpenD host, ports, news API keys, etc.
```

The CLI entry point (`moomoo-trader`) will expose subcommands such as:

- `run-data-loop` – subscribe to quotes/news and persist them
- `run-strategy` – execute the strategy engine + risk manager
- `run-paper` – end-to-end loop publishing paper orders
- `backtest` – historical strategy evaluation

## Roadmap

1. **Scaffolding (this commit)**
   - Package layout, config schema, CLI skeleton.
2. **Futu Adapter (next)**
   - Streaming quotes, order placement, account state wrappers.
3. **News/Pipeline**
   - Feed connectors (NewsAPI / SEC / Fed), NLP sentiment classification.
4. **Strategy & Risk**
   - Feature pipeline + baseline rules (e.g., sentiment-weighted MA cross, volatility filter).
5. **Execution + Monitoring**
   - Paper/live trading orchestration, alerting, dashboards.

## Notes

- This repository intentionally separates **data acquisition**, **signal generation**, and **execution** so you can iterate or swap components safely.
- External API keys (news feeds, alternative data) are pulled from environment variables; we’ll flesh out `.env.example` alongside the implementation.
- For compliance/safety: include dry-run and manual-approval switches even after automation works.

## Quick-start manual

1. **Clone + install**
   ```bash
   git clone https://github.com/mahuan2928/moomoo-auto-trader.git
   cd moomoo-auto-trader
   python3 -m venv .venv && source .venv/bin/activate
   pip install --upgrade pip
   pip install -e .
   python -m textblob.download_corpora
   ```
2. **Configure environment**
   - Copy `.env.example` → `.env`.
   - Fill in `FUTU__HOST/PORT`, `FUTU__ENABLE_TRADING` (keep `false` until live), trading password, news feeds (`NEWS__SOURCES__*`), and optional OpenAI keys (`OPENAI__*`).
3. **Set up Futu OpenD**
   - Install OpenD, log in with your Moomoo account, enable API + US trading permissions, confirm the TCP port, and keep OpenD running.
4. **Verify config**
   ```bash
   moomoo-trader show-config
   ```
5. **Dry-run the strategy**
   ```bash
   moomoo-trader run-once --tickers AAPL,MSFT,SPY
   ```
   This pulls news (plus OpenAI impact analysis if enabled), fetches quotes via OpenD, computes strategy/risk decisions, and places **simulate** orders.
6. **Automate**
   - Wrap the CLI call in a cron/systemd job or a small Python loop for continuous monitoring.
7. **Go live (optional)**
   - After validating, flip `FUTU__ENABLE_TRADING=true`, ensure OpenD has trading password access, and rerun the process. Monitor logs closely.

Tip: keep OpenD + the CLI output visible so you can respond to authentication prompts or API rate limits quickly.

### Enabling OpenAI news analysis

1. Set `OPENAI__ENABLED=true` in `.env`.
2. Provide your API key via `OPENAI_API_KEY=sk-...` (or whichever env var you configured in `openai.api_key_env`).
3. Install dependencies (the `openai` package is already declared).
4. The news pipeline will automatically request structured policy/impact summaries for each fetched article and feed them into the strategy layer.

Use this sparingly—LLM calls can be rate-limited and billable. The pipeline logs and skips articles if the API responds with errors.
