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


## SmartAPI historical request pacing

The current SmartAPI rate-limit page lists historical candle data limits. Recent user reports on the SmartAPI forum also describe stricter effective throttling during peak periods. ShareMarket therefore applies a conservative 30-second minimum gap between historical-candle API requests per running backend process. Do not remove this throttle without checking current official limits and actual broker responses.

References:
- https://smartapi.angelone.in/docs/RateLimit
- https://smartapi.angelone.in/docs/MarketData
- https://smartapi.angelone.in/smartapi/forum/topic/5748/historical-getcandledata-http403-ab1021-at-approximately30-second-pacing-request-enforcing-quota-clarification/2


## Static IP scope

Angel One's current SmartAPI compliance page says registered static IP is required for API order execution. It does not state that historical candle retrieval or market-data access requires the registered static IP. Therefore ShareMarket can continue implementing and testing login/market-data access without purchasing a static IP; live order submission remains blocked until a registered static IP and all other execution gates are verified.

Official reference:
- https://smartapi.angelone.in/exchange-regulations
