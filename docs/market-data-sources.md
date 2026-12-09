# Market data source decision

## Primary: Angel One SmartAPI

Use the user's own Angel One SmartAPI account for live market quotes, WebSocket streaming and historical candles. SmartAPI's official FAQ states that its streaming and historical data are available without separate SmartAPI charges, subject to account/API terms and applicable broker requirements.

Official references:
- https://smartapi.angelone.in/docs
- https://smartapi.angelone.in/docs/MarketData
- https://smartapi.angelone.in/docs/Historical
- https://github.com/angel-one/smartapi-python

The initial adapter implements TOTP login, profile verification, market quotes and historical candles. Credentials stay on the backend. WebSocket V2 streaming and instrument-master synchronization remain follow-up implementation tasks.

## Secondary: NSE public data

Do not scrape NSE website pages or unofficial JSON endpoints. NSE website terms prohibit systematic/automated collection. NSE's MCP/data access can support research and reference workflows, but its own description says intraday values are delayed around 1–3 minutes and not intended for real-time trading.

Official references:
- https://www.nseindia.com/nse-mcp
- https://www.nse.in/static/nse-terms-of-use
- https://www.nse.in/static/market-data/real-time-data-subscription
- https://www.nse.in/static/nse-data-and-analytics/data-information-vending

## Data quality rules

Persist provider, exchange timestamp, received timestamp and freshness status with each quote/candle. Stop live signals if feed freshness or instrument mapping cannot be verified. Never mix delayed NSE reference data with live Angel One values without labeling each source.
