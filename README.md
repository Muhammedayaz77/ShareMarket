# ShareMarket

**Hind Tech Group (HTG)** — personal, single-user NSE equity intraday research and paper-trading workspace.

## Technology

- Frontend: HTML5, CSS3, vanilla JavaScript ES modules, TradingView Lightweight Charts.
- Backend: Python 3.11+, FastAPI, SQLAlchemy.
- Local database: SQLite. Production database: MySQL via PyMySQL and Alembic.
- Broker: Angel One SmartAPI / SmartWebSocketV2.
- cPanel hosting: CloudLinux Passenger WSGI adapter via a2wsgi.
- Theme: HTG Medical Green, Light/Dark toggle. No frontend framework migration.

## Deployment status and safety

The repository contains a cPanel Passenger entry point at root-level passenger_wsgi.py. For the current cPanel deployment plan, the complete Git repository, domain document root, and Python application root are all `/home/CPANEL_USER/Repositories/ShareMarket` (cPanel application root value: `Repositories/ShareMarket`). Configure startup file `passenger_wsgi.py` and entry point `application`. Preserve the cPanel-managed Passenger `.htaccess` file and verify direct access to repository internals is blocked. Follow [docs/cpanel-deployment.md](docs/cpanel-deployment.md).

Production configuration intentionally fails closed unless a 32+ character personal browser session (issued after Angel One MPIN login) and persistent MySQL DATABASE_URL are configured. Never commit secrets or send them in chat.

The application is intended to be deployed first in demo/paper mode. Auto trading and manual live orders remain disabled. A successful deployment does not mean Angel One connectivity, fresh market data, broker permissions, or order execution has been verified. Do not enable live orders until the separate broker, risk, execution, reconciliation and outage-safety checks are completed.

## Implemented foundations

- Responsive dashboard, Medical Green theme, Light/Dark preference, settings and navigation.
- SQLAlchemy schema and Alembic initial migration for instruments, candles, scans, signals, orders, positions and trade journal.
- Angel One NSE cash instrument-master sync; historical candle fetch and persistence.
- SmartWebSocketV2 tick aggregation into 1-minute and 5-minute candles.
- RSI 14, EMA 9/20/50, session VWAP, MACD, ATR 14 and relative-volume calculations.
- Initial BUY/SELL confirmation rules, 100-point score foundation, up to 3 candidates per side and risk-based trade plans.
- TradingView Lightweight Charts with EMA/VWAP overlays, volume histogram and candlestick pattern markers.
- Angel One FULL market-depth snapshot endpoint for manual depth inspection (not yet a scanner liquidity filter).
- Correlated, credential-redacted Angel One API request/response diagnostics with rotating log files.
- Risk plan, configurable charge assumptions, paper order, persisted stop/target levels with tick-driven simulated exits, journal and stored-candle backtest.
- Guarded manual live-order adapter and order-book reconciliation route. Live order path remains locked.

## NIFTY 50 and SENSEX index workspace

The first index-analysis scope is limited to NIFTY 50 (NSE token 99926000) and SENSEX (BSE token 99919000), using the Angel One SmartAPI index segment mapping. The dashboard can request live OHLC quotes, fetch and persist 1m/5m/15m/30m/1h index candles, and calculate EMA 9/20/50, RSI 14, MACD, ATR, recent support/resistance and a transparent bullish/bearish/WAIT score.

API routes (all except the public health route require the ShareMarket access-key header):
- GET /api/v1/market/indices — live NIFTY 50 and SENSEX quote snapshot.
- POST /api/v1/market/indices/{nifty50|sensex}/history — fetch and store up to 30 days of index candles.
- GET /api/v1/market/indices/{nifty50|sensex}/candles?interval=FIVE_MINUTE — retrieve stored OHLC candles and EMA overlays for charts.
- GET /api/v1/market/indices/{nifty50|sensex}/analysis?interval=FIVE_MINUTE — analyse stored index candles.

Index volume is not traded volume and is intentionally excluded from signal scoring. Angel One index WebSocket ticks are aggregated into separate NSE/BSE 1-minute and 5-minute candles. Stale or insufficient data returns WAIT. The score is an explainable research heuristic, not a probability, guarantee or automatic order instruction. No live order is placed by this feature.

Angel One credentials can be updated from Settings → Update Angel One API Settings. API Key, Client Code and TOTP seed are encrypted at rest with AES-256-GCM in the application database. Before using this feature, configure a stable `ANGEL_CREDENTIALS_ENCRYPTION_KEY` in the backend environment (generate a URL-safe base64 32-byte key using the command in `.env.example`). Keep this key backed up and unchanged: losing or changing it makes saved credentials unreadable. Existing environment credentials remain a fallback until encrypted settings are saved. The dashboard uses a short-lived signed HttpOnly browser session created after successful Angel One MPIN login. `ANGEL_CREDENTIALS_ENCRYPTION_KEY` derives a separate signing key for this session and must remain stable.

The broker network-info endpoint now reports the observed public egress IP (when the external IP-check service is reachable) separately from the local interface IP. An observed IP does not prove static/dedicated allocation; confirm outbound IP stability with the hosting provider and confirm the correct IP/segment with Angel One before any live execution setup.

## Known validation still required

- Test actual Angel One account authentication and live feed from the deployed server during market hours.
- Confirm hosting network/static IP compatibility with Angel One requirements before any order-execution use.
- Validate complete liquid-universe history backfill, bid/ask spread/liquidity filters, PDH/PDL, opening-range confirmation, candlestick context and sector/index context.
- Run broad out-of-sample backtests and sustained paper trading.
- Validate partial-fill handling, position reconciliation, protective exits, rate limits, reconnects, duplicate requests and server restart behavior before any live execution.

## Local, GitHub preview and production environments

The app selects its API destination from the hostname. Local development (`localhost`) calls the local FastAPI service; the GitHub Pages preview (`https://muhammedayaz77.github.io/ShareMarket/`) calls the existing production API at `https://sharemarket.hindtechgroup.co.in`; the live production site uses same-origin API calls. GitHub Pages hosts only the static frontend and does not run Python/FastAPI. The GitHub preview is GET-only: the backend blocks its POST/PUT/PATCH/DELETE requests so preview testing cannot change production records or broker-session state. Use local FastAPI + SQLite for write-workflow testing. See [docs/github-pages-preview.md](docs/github-pages-preview.md).

The production backend must allow the exact GitHub Pages origin through `CORS_ALLOWED_ORIGINS` (default: `https://muhammedayaz77.github.io`). The GitHub Pages preview is read-only and cannot access private API data without a personal session; connect from the same-origin production website.

## Local setup

Python 3.11+ and Node.js 22+ are recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
```

Set a local-only application key in .env (at least 32 characters), then run:

```bash
alembic upgrade head
python -m uvicorn backend.app.main:app --reload
```

Open http://127.0.0.1:8000 and http://127.0.0.1:8000/docs. Protected API requests require a short-lived personal browser session created by connecting Angel One with your MPIN.

## Market data sources and default demo mode

The application defaults to MARKET_DATA_MODE=demo; local synthetic chart/depth fixtures load for safe UI preview and are never valid for trading or scanner decisions. Angel One SmartAPI is the primary provider for authenticated live quotes, WebSocket ticks and intraday historical candles. NSE is the secondary source for official daily EOD bhavcopy only; it is not a real-time or intraday candle source.

To import an official NSE UDiFF/legacy equity bhavcopy CSV that you have downloaded from NSE:

```bash
python scripts/import_nse_bhavcopy.py /path/to/official-nse-bhavcopy.csv
```

The importer accepts EQ series, validates OHLCV, labels rows NSE_BHAVCOPY, and creates separate NSE-EOD:<SYMBOL> tokens. These daily candles are for historical reference/charting only and remain excluded from intraday scanner eligibility. Do not scrape NSE pages or unofficial endpoints. See [docs/market-data-sources.md](docs/market-data-sources.md).

## Historical test data

The historical seeder downloads recent NSE equity candles from Yahoo Finance and stores them with provider YAHOO_FINANCE and data type HISTORICAL_TEST_DATA. These are test/reference candles, not official exchange data or a live feed. The scanner excludes Yahoo test candles. Run the seeder only on the machine hosting the database.

```bash
python scripts/seed_historical_data.py --period 30d --interval 5m
```

## Database

Local SQLite:
`DATABASE_URL=sqlite:///./data/sharemarket.db`

Production MySQL example (server-side only):
`DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost:3306/DATABASE?charset=utf8mb4`

Use a dedicated database and user for ShareMarket. URL-encode reserved characters in credentials. Run `alembic upgrade head` after configuring DATABASE_URL.

## Main API endpoints

- `GET /api/health` — public liveness check only
- `GET /api/v1/system/status`, `GET /api/v1/system/settings`
- `POST /api/v1/market/instruments/sync`, `GET /api/v1/market/instruments`
- `POST /api/v1/broker/angelone/connect` (PIN entered at runtime, transient only), `POST /api/v1/broker/angelone/disconnect`, `GET /api/v1/broker/angelone/status`
- `GET /api/v1/broker/angelone/settings`, `PUT /api/v1/broker/angelone/settings` — secure credential status and encrypted credential updates.
- `GET /api/v1/broker/angelone/network-info` — observed public egress IP for manual Angel One whitelist verification.
- `POST /api/v1/broker/angelone/market-data/candles`
- `POST /api/v1/broker/angelone/stream/start`, `POST /api/v1/broker/angelone/stream/stop`
- `GET /api/v1/market/candles`, `GET /api/v1/market/candles/indicators`, `POST /api/v1/market/scan`
- `POST /api/v1/analysis/indicators`, `POST /api/v1/analysis/scan/rank`
- `POST /api/v1/trading/plan`, `POST /api/v1/trading/paper/orders`
- `GET /api/v1/trading/positions`, `GET /api/v1/trading/orders`, `POST /api/v1/trading/orders/reconcile`
- `POST /api/v1/trading/paper/positions/{id}/close`, `GET /api/v1/trading/journal`
- `POST /api/v1/backtest/run`, `POST /api/v1/backtest/run-stored`
- `POST /api/v1/trading/live/orders` remains locked.

## Capital and risk defaults

- Starting capital ₹5,000; maximum ₹10,000.
- Risk per trade ₹25–₹50; daily loss limit ₹100.
- One simultaneous position.
- Auto Trading OFF.
- Manual live orders OFF.

## Tests

```bash
python -m compileall -q backend passenger_wsgi.py
alembic upgrade head
python -m pytest -q
node --input-type=module --check < frontend/static/js/app.js
```

## API diagnostic logs

Angel One SDK operations are logged to separate `apiRequest.log` and `apiResponse.log` files under `logs/` by default. Set `API_LOG_DIR` to a private writable directory to change the location. Logs rotate at 2 MB with five backups. Credentials and profile contact fields are redacted. See [docs/api-logging.md](docs/api-logging.md).

## Mandatory project rules and requirements

Before changing this repository, read [APPLICATION_RULES.md](APPLICATION_RULES.md) and [REQUIREMENTS.md](REQUIREMENTS.md). These are the authoritative engineering workflow and product acceptance checklists. Keep [ARCHITECTURE.md](ARCHITECTURE.md), [docs/development-roadmap.md](docs/development-roadmap.md), and [docs/production-readiness.md](docs/production-readiness.md) aligned whenever implementation or deployment requirements change.
