# Development Roadmap

## Stage 1 — Repository foundation
- [x] Initialize modular repository layout
- [x] Add safe environment template and ignore rules
- [x] Add FastAPI health/status endpoints
- [x] Add dashboard shell
- [x] Add automated tests and CI

## Stage 2 — Existing frontend and environment inspection
- [x] Confirm existing dashboard structure and preserve vanilla JavaScript / Medical Green theme
- [x] Add static asset mounting and responsive navigation controls
- [x] Add safe read-only settings endpoint and dashboard settings section
- [ ] Establish local SQLite database and migrations

## Stage 3 — Angel One connectivity and market data
- [ ] Verify official SmartAPI SDK and current documentation
- [ ] Implement authentication without exposing secrets
- [ ] Implement instrument master and NSE symbol/token mapping
- [ ] Validate historical candles, quotes, and WebSocket lifecycle
- [ ] Add freshness, reconnect, rate-limit, and data-quality handling

## Stage 4 — Technical analysis
- [ ] RSI 14; EMA 9/20/50; VWAP; MACD; ATR
- [ ] OHLCV and unusual-volume metrics
- [ ] Support/resistance, previous-day high/low, opening range
- [ ] Breakout/breakdown and candle/price-action confirmation
- [ ] Market/sector context, spread and liquidity filters

## Stage 5 — Scanner and ranking
- [ ] Eligible liquid NSE universe and exclusions
- [ ] Confirm signals preferably after 9:30 AM
- [ ] Deterministic BUY and SELL confirmation rules
- [ ] Configurable 100-point ranking
- [ ] Return up to 3 per side; never fill slots artificially

## Stage 6 — Risk and trade plans
- [ ] Risk-based quantity and capital validation
- [ ] Entry, stop, targets, reward/risk and estimated charges
- [ ] Brokerage, STT, GST, exchange, stamp duty, SEBI fees and slippage
- [ ] Daily loss and one-position enforcement

## Stage 7 — Dashboard and manual trading
- [ ] Scanner results and detailed trade-plan view
- [ ] Chart and indicator panels
- [ ] Manual order workflow with order-status reconciliation

## Stage 8 — Backtesting and paper trading
- [ ] Historical replay with realistic costs and slippage
- [ ] No-lookahead and survivorship-bias checks
- [ ] Paper orders, partial-fill simulation and journal

## Stage 9 — Controlled auto trading (last)
- [ ] Verify current Angel One, NSE and SEBI requirements
- [ ] Confirm broker permissions, static IP and order tagging requirements where applicable
- [ ] Emergency kill switch and daily loss protection
- [ ] End-of-day square-off and reconciliation
- [ ] Explicit user activation required; default remains OFF

Live trading must not be enabled until all preceding gates pass.
