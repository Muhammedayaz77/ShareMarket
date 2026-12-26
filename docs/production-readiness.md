# Production readiness checklist

## Can deploy after configuration
- [x] Root-level Passenger WSGI adapter for FastAPI.
- [x] ASGI-to-WSGI dependency declared.
- [x] Dedicated production MySQL required by production configuration.
- [x] Expiring signed personal browser session with CSRF protection implemented; requires ANGEL_CREDENTIALS_ENCRYPTION_KEY.
- [x] Auto trading and manual live orders rejected when enabled in production configuration.
- [x] cPanel-specific setup and troubleshooting guide.
- [ ] cPanel MySQL database and user created.
- [ ] cPanel Python 3.11 application created with repository root and Passenger entry point.
- [ ] Production environment variables configured privately.
- [ ] Alembic migrations applied successfully.
- [ ] Public liveness, private dashboard, static assets and database CRUD smoke tests passed.

## Broker/data verification required
- [ ] Angel One credentials configured privately and login tested.
- [ ] Instrument master sync verified.
- [ ] WebSocket connection and tick freshness verified during market hours.
- [ ] Historical candles and provider labels verified.
- [ ] Hosting static IP and broker requirements confirmed.
- [ ] Reconnect, timeout, rate-limit and server restart behavior tested.

## Trading must remain disabled until separately approved
- [ ] Sustained paper trading and broad out-of-sample backtesting completed.
- [ ] Partial fills, duplicate orders, order reconciliation and position state verified.
- [ ] Protective stop/target execution and outage recovery tested.
- [ ] Independent risk review completed.

The application is not considered ready for live order execution merely because it is deployed or receives live quotes. Keep AUTO_TRADING_ENABLED=false and MANUAL_LIVE_ORDERS_ENABLED=false.
