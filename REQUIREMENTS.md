# ShareMarket Requirements and Acceptance Checklist

This is the authoritative product requirements register. Status must reflect the code and evidence, not intention. `[x]` means implemented and covered by tests; `[ ]` means incomplete or not yet verified. External broker/hosting checks must not be marked complete from unit tests.

## 1. Product and technology
- [x] Personal, single-user Indian equity intraday research and paper-trading application.
- [x] Frontend: HTML5, CSS3, vanilla JavaScript ES modules; preserve existing interface.
- [x] Backend: Python and FastAPI.
- [x] Database support: SQLite local; MySQL production with SQLAlchemy/Alembic.
- [x] Angel One SmartAPI and SmartWebSocketV2 integration foundation.
- [x] TradingView Lightweight Charts integration.
- [x] Modular MVVM-inspired frontend and layered backend.
- [ ] Verify complete end-to-end behaviour on supported local and production environments.

## 2. Authentication, configuration and diagnostics
- [x] Angel One API Key, Client Code and TOTP seed encrypted at rest using AES-256-GCM when configured.
- [x] MPIN is entered at runtime and not stored by the frontend.
- [x] Remove the separate ShareMarket access-key prompt; connect opens the Angel One MPIN dialog directly.
- [x] Implement signed, expiring HttpOnly personal sessions issued after successful MPIN login, logout and CSRF protection for state-changing API requests.
- [ ] Confirm same-origin production session behaviour on cPanel and retain GitHub Pages read-only mode.
- [x] API request/response/error audit logging with redaction and retention.
- [ ] Verify log viewing and filters end-to-end on production.
- [ ] Verify safe log rotation, persistence and permission configuration on cPanel.

## 3. Angel One connectivity
- [x] SmartAPI authentication/service adapter foundation.
- [x] Encrypted credential settings endpoints.
- [x] Server egress IP detection and persistence endpoint.
- [x] SmartWebSocketV2 stream start/stop and tick retrieval endpoints.
- [ ] Verify real Angel One login from cPanel with the user's account.
- [ ] Verify WebSocket connection, heartbeat, reconnect, stale-feed handling and server restart recovery.
- [ ] Verify instrument master sync and historical candles from the deployed host.
- [ ] Verify current Angel One API permissions, IP allowlisting, static IP, order tagging, rate limits and applicable retail-algo requirements before any live order workflow.

## 4. Market data and scanner
- [x] NSE equity instrument-master sync foundation.
- [x] Historical candle fetch/persistence foundation.
- [x] Live tick aggregation foundation.
- [x] RSI 14, EMA 9/20/50, VWAP, MACD, ATR and relative volume foundation.
- [x] Initial deterministic bullish/bearish confirmation and configurable 100-point scoring foundation.
- [x] Return up to 3 BUY and 3 SELL candidates; do not force signals.
- [ ] Complete and validate liquid eligible universe across NIFTY 50/Next 50/100/200/500 and suitable additional NSE equities.
- [ ] Add/validate spread, depth, liquidity and unusual-volume eligibility filters.
- [ ] Complete PDH/PDL, support/resistance, opening-range and breakout/breakdown confirmation.
- [ ] Complete sector/index context and trend-strength confirmation.
- [ ] Verify scanner behaviour using fresh live Angel One candles during market hours.
- [ ] Verify signal timestamps, data source labels and stale-data rejection.

## 5. Trade plans and risk
- [x] Initial risk-based trade plan foundation.
- [x] ₹5,000 initial capital and ₹10,000 maximum capital defaults.
- [x] ₹25–₹50 planned risk per trade.
- [x] ₹100 daily loss limit and one simultaneous position.
- [x] Paper trading mode and risk validation foundation.
- [x] Initial brokerage/tax/charge estimation foundation.
- [ ] Validate all applicable charges against current official broker/exchange rates and actual contract notes.
- [ ] Validate slippage, partial fills, realized/unrealized P&L and daily-loss protection with broker reconciliation.
- [ ] Ensure every signal displays entry range, SL, targets, quantity, capital, risk/reward, maximum loss, charges, rationale, risks, score and timestamp.

## 6. Charts, journal and backtesting
- [x] TradingView Lightweight Charts candlesticks and indicator overlays.
- [x] Paper orders and position persistence foundation.
- [x] Paper stop/target tick-monitoring foundation.
- [x] Trade journal and stored-candle backtest foundation.
- [ ] Validate backtests across multiple market regimes and out-of-sample periods.
- [ ] Validate EOD square-off, fees, slippage and conservative fill assumptions.
- [ ] Validate paper-trade recovery and journal reconciliation after process restart.

## 7. Manual and automatic execution
- [x] Auto Trading defaults OFF.
- [x] Live order endpoint is guarded and disabled by default.
- [x] Initial order-book reconciliation foundation.
- [ ] Complete duplicate-order prevention, partial-fill handling and robust order/position reconciliation.
- [ ] Implement and test protective stop-loss/target execution and emergency kill switch.
- [ ] Verify daily loss protection and EOD square-off under failure/restart scenarios.
- [ ] Keep auto trading OFF until all safety gates, compliance checks and explicit user approval are satisfied.
- [ ] Do not enable live order execution as part of this production UI/authentication fix.

## 8. Production and deployment
- [x] cPanel Passenger WSGI adapter.
- [x] Production configuration requires MySQL and disables live/automatic trading.
- [x] cPanel migration runner exists.
- [ ] Verify production migration against the actual configured cPanel MySQL database.
- [ ] Verify cPanel Python version, dependency installation and Passenger restart on the actual account.
- [ ] Verify production homepage, static assets, all dashboard sections and API endpoints.
- [ ] Verify production logs, database writes/reads, browser console and server logs.
- [ ] Verify production Angel One login and live feed during market hours.
- [ ] Confirm backup and rollback procedure before each production deployment.

## 9. Acceptance rule
A release may be called **ready for production deployment** only when:
1. All code-level requirements included in that release are implemented.
2. Regression and full CI tests pass.
3. No known release-blocking bug remains in the changed workflows.
4. Migrations and environment changes are documented.
5. Production configuration and security checks pass.
6. External checks are either completed or explicitly excluded from the release with user approval.

A release must never be described as having "no bugs" or as a fully live-trading-ready system. Unit tests cannot prove the absence of all defects or replace real broker/hosting verification.
