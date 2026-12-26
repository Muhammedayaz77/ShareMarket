# ShareMarket Development Roadmap

This roadmap reports implemented code separately from items that still require broker credentials, real-market validation or production controls.

## Stage 1 — Repository foundation
- [x] Modular FastAPI / vanilla JavaScript repository
- [x] Safe environment template and secret ignore rules
- [x] GitHub Actions Python tests and JavaScript syntax checks

## Stage 2 — Frontend, database and settings
- [x] Preserve HTG Medical Green theme with Light/Dark preference
- [x] Responsive desktop/mobile navigation and dashboard sections
- [x] Separate page views for Scanner, Charts, Market Depth, Patterns, Orders, Positions, Journal, Backtesting, Risk, Broker and Settings
- [x] Settings page reads safe risk defaults from backend
- [x] SQLAlchemy schema for instruments, candles, scan runs, signals, orders, positions and journal
- [x] Yahoo Finance historical 5m/15m/daily test-data importer with explicit source labels and database upsert
- [x] Optional source-labelled CSV export alongside database persistence
- [x] Stored market-data status API and chart source labelling
- [ ] Execute the historical importer on the user's local database and verify populated rows through the running API
- [x] SQLite local database and MySQL PyMySQL driver
- [x] Alembic initial migration and MySQL DDL compilation test

## Stage 3 — Angel One and market data
- [x] Initial SmartAPI TOTP authentication/profile adapter
- [x] Angel One NSE equity instrument-master sync and token mapping
- [x] Historical candle request and source-labeled persistence
- [x] Conservative 30-second historical API request throttle
- [x] Initial SmartWebSocketV2 1-minute / 5-minute candle aggregation
- [ ] Verify authentication and feed using the user's Angel One account
- [ ] Verify static IP, API app permissions, order tagging and current broker requirements
- [ ] Add robust WebSocket reconnect, heartbeat, stale-feed shutdown and API rate-limit recovery
- [ ] Add automated Angel One history backfill for a selected liquid NSE universe with cache and broker quotas
- [x] Angel One FULL market-depth snapshot endpoint (manual inspection only)
- [ ] Validate bid/ask spread, market depth and liquidity metrics as scanner eligibility filters

## Stage 4 — Technical analysis
- [x] RSI 14, EMA 9/20/50, session VWAP, MACD and ATR 14
- [x] Relative volume and OHLCV validation
- [x] Frontend candlestick pattern detection, directional bias labels and chart markers (display/education only; not yet a scanner confirmation gate)
- [ ] Support/resistance, previous-day high/low and opening range
- [ ] Sector/index context, trend strength and liquidity/spread filters

## Stage 5 — Market scanner and ranking
- [x] Deterministic bullish and bearish confirmation rules
- [x] Configurable 100-point deterministic score foundation
- [x] Return up to 3 BUY and 3 SELL candidates; never force signals
- [x] Prefer signals after 09:30 IST and reject stale candles
- [x] Initial entry, stop, targets, quantity, capital, estimated loss and reward/risk plan
- [ ] Complete liquid NIFTY 50/Next 50/100/200/500 universe eligibility and exclusions
- [ ] Complete liquidity, spread, market/sector trend and opening-range confirmation

## Stage 6 — Risk and charges
- [x] Capital cap ₹5,000 initial / ₹10,000 maximum
- [x] ₹25–₹50 risk per trade, one open position and ₹100 realized daily loss allowance
- [x] Initial Angel One NSE intraday brokerage, STT, exchange, IPFT, SEBI, stamp duty, GST and slippage estimate
- [ ] Reconcile estimated fees with actual broker contract notes and actual fills
- [ ] Include unrealized P&L in live daily-loss protection and broker RMS reconciliation

## Stage 7 — Charts, orders and journal
- [x] TradingView Lightweight Charts candlestick chart
- [x] EMA 9/20/50 and VWAP overlays; RSI/MACD/ATR summary
- [x] Paper order form with risk validation and idempotency
- [x] Paper position stop/target monitoring on incoming WebSocket ticks
- [x] Persist paper-order stop-loss and target levels so tick monitoring can execute the simulated exit
- [x] Paper journal and order history
- [x] Guarded manual LIVE limit-order API and broker order-book reconciliation endpoint
- [ ] Verify partial fills, cancellations, rejected orders and broker/local position reconciliation
- [ ] Implement and test protective stop-loss order placement, target exits and emergency kill switch
- [x] Implement expiring signed personal browser session after Angel One MPIN login, HttpOnly session cookie and CSRF checks for state-changing requests
- [ ] Enable live manual orders only after all safety gates and broker compliance are independently verified

## Stage 8 — Backtesting and paper trading
- [x] Stored-candle backtest endpoint and dashboard controls
- [x] Next-candle-open entry, conservative stop-first fills, charges/slippage, daily loss stop and EOD square-off
- [x] Paper order workflow, stop/target monitoring and journal close workflow
- [ ] Validate strategy across multiple market regimes and out-of-sample periods
- [ ] Add survivorship-bias controls, detailed slippage calibration and trade analytics
- [ ] Add paper partial fills, reconnect recovery and end-of-day reconciliation

## Stage 9 — Controlled auto trading
- [x] Auto Trading defaults to OFF
- [x] Live order path requires manual-live permission, static-IP verification, execution-control verification, personal-auth verification and broker credentials
- [ ] Keep auto trading OFF until manual trading, paper trading, backtesting, broker reconciliation and all Angel One/NSE/SEBI compliance checks pass
- [ ] Implement controlled auto trading only after explicit user approval

**Current status:** personal session authentication is implemented in code and covered by regression tests. Full production readiness still requires the external cPanel, Angel One and market-hours checks listed above. This is not a live-trading-ready system.
