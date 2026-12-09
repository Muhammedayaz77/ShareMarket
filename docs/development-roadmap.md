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
- [x] Establish SQLite-compatible SQLAlchemy schema and MySQL driver support (formal migrations still pending)

## Stage 3 — Angel One connectivity and market data
- [ ] Verify official SmartAPI SDK and current documentation
- [ ] Implement authentication without exposing secrets
- [x] Add Angel One NSE equity instrument-master synchronization endpoint
- [x] Persist Angel One historical candles with source provenance
- [ ] Validate live quotes and WebSocket lifecycle end-to-end
- [ ] Add live tick-to-candle aggregation, reconnect, rate-limit, spread and feed-quality handling

## Stage 4 — Technical analysis
- [x] Implement deterministic RSI 14; EMA 9/20/50; VWAP; MACD; ATR
- [ ] OHLCV and unusual-volume metrics
- [ ] Support/resistance, previous-day high/low, opening range
- [ ] Breakout/breakdown and candle/price-action confirmation
- [ ] Market/sector context, spread and liquidity filters

## Stage 5 — Scanner and ranking
- [ ] Eligible liquid NSE universe and exclusions
- [ ] Confirm signals preferably after 9:30 AM
- [x] Add initial deterministic BUY and SELL confirmation rules
- [x] Add deterministic 100-point ranking foundation
- [ ] Return up to 3 per side; never fill slots artificially

## Stage 6 — Risk and trade plans
- [x] Initial risk-based quantity and capital validation (needs full daily-loss accounting and broker reconciliation)
- [x] Initial entry, stop, targets, reward/risk and estimated charges
- [x] Initial Angel One NSE intraday charge schedule and configurable slippage estimate (must reconcile with contract note)
- [ ] Daily loss and one-position enforcement

## Stage 7 — Dashboard and manual trading
- [x] Initial scanner results and detailed trade-plan view
- [x] Add TradingView Lightweight Charts candlestick workspace
- [ ] Manual LIVE order workflow with order-status reconciliation (blocked until static-IP and broker compliance checks)

## Stage 8 — Backtesting and paper trading
- [x] Add initial historical replay/backtest engine with estimated charges and slippage
- [ ] No-lookahead and survivorship-bias checks
- [x] Add initial paper order, one-position guard and journal close workflow

## Stage 9 — Controlled auto trading (last)
- [ ] Verify current Angel One, NSE and SEBI requirements
- [ ] Confirm broker permissions, static IP and order tagging requirements where applicable
- [ ] Emergency kill switch and daily loss protection
- [ ] End-of-day square-off and reconciliation
- [ ] Explicit user activation required; default remains OFF

Live trading must not be enabled until all preceding gates pass.
