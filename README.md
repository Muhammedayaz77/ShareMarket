# ShareMarket

**Hind Tech Group (HTG)** — personal, single-user NSE equity intraday research and paper-trading workspace.

## Technology

- Frontend: HTML5, CSS3, vanilla JavaScript ES modules, TradingView Lightweight Charts.
- Backend: Python 3.11+, FastAPI, SQLAlchemy.
- Local database: SQLite. Production database: MySQL via PyMySQL and Alembic.
- Broker: Angel One SmartAPI / SmartWebSocketV2.
- Theme: HTG Medical Green, Light/Dark toggle. No frontend framework migration.

## Current development state

Implemented foundations:
- Responsive dashboard, Medical Green theme, Light/Dark preference, settings and navigation.
- SQLAlchemy schema and Alembic initial migration for instruments, candles, scans, signals, orders, positions and trade journal.
- Angel One NSE cash instrument-master sync; historical candle fetch and persistence.
- SmartWebSocketV2 tick aggregation into 1-minute and 5-minute candles.
- Deterministic RSI 14, EMA 9/20/50, session VWAP, MACD, ATR 14 and relative-volume calculations.
- Initial BUY/SELL confirmation rules, 100-point score foundation, up to 3 candidates per side and risk-based trade plans.
- TradingView Lightweight Charts with EMA/VWAP overlays, volume histogram and candlestick pattern markers.
- Angel One FULL market-depth snapshot endpoint for manual depth inspection (not yet a scanner liquidity filter).
- Risk plan, configurable charge assumptions, paper order, persisted stop/target levels with tick-driven simulated exits, journal and stored-candle backtest.
- Guarded manual live-order adapter and order-book reconciliation route. Live order path remains locked.

Still incomplete / not production-ready:
- Angel One PIN login dialog is prompted on local dashboard open; PIN is submitted transiently to the backend and removed from the request model after authentication. PIN is not stored in `.env`, browser storage or the database.
- After successful login, the app syncs the Angel One NSE equity instrument master, starts SmartWebSocketV2 for up to 500 NSE equities, and polls the backend tick cache into the Live NSE Market Feed dashboard table.
- Actual Angel One account authentication and live feed still require a real login from the user's local machine; GitHub CI cannot validate private broker credentials or receive account ticks.
- Static IP is an order-execution requirement, not a prerequisite for all market-data access. Market-data login/feed still needs account testing. Static IP, broker order permissions, personal login/security, partial-fill handling, position reconciliation and protective stop execution remain unverified/incomplete.
- Scanner still needs full liquid-universe history backfill, bid/ask spread/liquidity filters, PDH/PDL, opening-range confirmation, scanner-integrated candlestick context and sector/index context.
- Strategy needs broad out-of-sample backtest and paper validation.

## Local setup

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r backend/requirements.txt
copy .env.example .env
alembic upgrade head
python -m uvicorn backend.app.main:app --reload
```

Open http://127.0.0.1:8000 and http://127.0.0.1:8000/docs.

## Market data sources and default demo mode

The application defaults to `MARKET_DATA_MODE=demo`; local synthetic chart/depth fixtures load for safe UI preview and are never valid for trading or scanner decisions. Angel One SmartAPI remains the primary provider for authenticated live quotes, WebSocket ticks and intraday historical candles. NSE is the secondary source for official daily EOD bhavcopy only; it is not a real-time or intraday candle source.

To import an official NSE UDiFF/legacy equity bhavcopy CSV that you have downloaded from NSE:

```bash
python scripts/import_nse_bhavcopy.py /path/to/official-nse-bhavcopy.csv
```

The importer accepts EQ series, validates OHLCV, labels rows `NSE_BHAVCOPY`, and creates separate `NSE-EOD:<SYMBOL>` tokens. These daily candles are for historical reference/charting only and remain excluded from intraday scanner eligibility. Do not scrape NSE pages or unofficial endpoints. See [docs/market-data-sources.md](docs/market-data-sources.md).

## Historical test data (no Angel One login required)

Install dependencies and start the backend environment first. Then run:

```powershell
python scripts/seed_historical_data.py --period 30d --interval 5m
```

Default symbols: RELIANCE, HDFCBANK, ICICIBANK, SBIN, TCS, INFY, ITC, LT, AXISBANK and BHARTIARTL. Yahoo Finance intraday history is limited by the upstream provider; the 5-minute interval generally supports recent history only. You can choose a smaller set with `--symbols SBIN,RELIANCE` or use daily candles with `--interval 1d --period 1y`.

The script writes directly to the configured database, creates clearly marked `YF:` instrument tokens, and stores candles with provider `YAHOO_FINANCE`. It is repeatable/upsert-based. These are historical/test candles, not an official NSE feed, not guaranteed complete, and never eligible for live scanner signals. Do not use them for live trading decisions.

Verify stored data at `GET /api/v1/market/data/status`, then select a stock and use Load chart. The chart reads from the database; indicator calculations are generated from those stored candles. `GET /api/v1/market/candles/indicators` returns provider labels.

## Database

Local SQLite:
`DATABASE_URL=sqlite:///./data/sharemarket.db`

Production MySQL example (server-side only):
`DATABASE_URL=mysql+pymysql://USER:PASSWORD@HOST:3306/DATABASE?charset=utf8mb4`

Never commit .env, API keys, client codes, PINs, TOTP seeds or session tokens.

## Main API endpoints

- `GET /api/v1/system/status`, `GET /api/v1/system/settings`
- `POST /api/v1/market/instruments/sync`, `GET /api/v1/market/instruments`
- `POST /api/v1/broker/angelone/connect` (JSON body `{\"pin\": \"...\"}`; transient only), `POST /api/v1/broker/angelone/disconnect`, `GET /api/v1/broker/angelone/status`
- `POST /api/v1/broker/angelone/market-data/candles` (Angel One history; conservative request throttle)
- `POST /api/v1/broker/angelone/stream/start`, `POST /api/v1/broker/angelone/stream/stop`
- `GET /api/v1/market/candles`, `GET /api/v1/market/candles/indicators`, `POST /api/v1/market/scan`
- `POST /api/v1/analysis/indicators`, `POST /api/v1/analysis/scan/rank`
- `POST /api/v1/trading/plan`, `POST /api/v1/trading/paper/orders`
- `GET /api/v1/trading/positions`, `GET /api/v1/trading/orders`, `POST /api/v1/trading/orders/reconcile`
- `POST /api/v1/trading/paper/positions/{id}/close`, `GET /api/v1/trading/journal`
- `POST /api/v1/backtest/run`, `POST /api/v1/backtest/run-stored`
- `POST /api/v1/trading/live/orders` remains locked unless every server-side safety gate is explicitly verified.

## Capital and safety defaults

- Starting capital ₹5,000; maximum ₹10,000.
- Risk per trade ₹25–₹50; daily loss limit ₹100.
- One simultaneous position.
- Auto Trading OFF.
- Manual live orders OFF; static IP, execution controls and personal authentication verification OFF.

Charge assumptions and caveats are in [docs/charges-and-risk.md](docs/charges-and-risk.md). Development status is in [docs/development-roadmap.md](docs/development-roadmap.md).

## Tests

```bash
python -m pytest -q
node --input-type=module --check < frontend/static/js/app.js
node --input-type=module --check < frontend/static/js/services/chart.js
alembic upgrade head
```

Do not deploy a public backend or use live orders until security, broker connectivity, execution and compliance gates are completed and you explicitly approve deployment.


## Historical test data: database + CSV export

The historical seeder downloads recent NSE equity candles from Yahoo Finance and stores them in the configured local database with provider `YAHOO_FINANCE` and data type `HISTORICAL_TEST_DATA`. It also writes source-labelled CSV files to `data/historical_test_data/` by default.

```powershell
python scripts/seed_historical_data.py --period 30d --interval 5m
```

Use `--interval 1d --period 1y` for daily history. The downloaded CSV files are test/reference data, not official exchange data or a live feed. The scanner excludes Yahoo test candles. The command must be run on the machine hosting the local database; GitHub cannot populate a developer's local SQLite file remotely.

## Workspace navigation

The frontend now has separate module views: Dashboard, Market Scanner, Charts & Analysis, Market Depth, Candlestick Patterns, Orders, Positions, Trade Journal, Backtesting, Risk Management, Broker Connection and Settings. Only the selected module is shown in the workspace; the dashboard is a summary, not a container for every trading tool.
