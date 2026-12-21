# Market data source decision

## Default application mode: demo

ShareMarket defaults to `MARKET_DATA_MODE=demo`. The UI loads local synthetic fixtures immediately so charts, pattern detection and market-depth layouts can be reviewed without broker credentials. Demo fixtures are not market observations and must never be used for signals, backtests or order decisions. Paper/live execution remains governed by the separate trading safety controls.

Allowed modes:
- `demo`: local synthetic fixtures; safe UI preview.
- `historical`: persisted, source-labelled historical candles.
- `live`: verified Angel One feed only; requires a valid broker session and fresh timestamps.

## Primary market source: Angel One SmartAPI

Use the user's own Angel One SmartAPI account for live market quotes, WebSocket streaming and historical candles. SmartAPI's official FAQ states that streaming and historical data are available without separate SmartAPI charges, subject to account/API terms and applicable broker requirements.

Official references:
- https://smartapi.angelone.in/docs
- https://smartapi.angelone.in/docs/MarketData
- https://smartapi.angelone.in/docs/Historical
- https://github.com/angel-one/smartapi-python

The existing adapter implements TOTP login, profile verification, market quotes, historical candles and WebSocket V2 streaming. Credentials stay on the backend. Historical requests are conservatively paced.

## Secondary market source: NSE official EOD data

Do not scrape NSE website pages or unofficial JSON endpoints. NSE website terms prohibit systematic/automated collection. NSE public EOD bhavcopy files can be downloaded through official NSE data pages and imported locally using:

```bash
python scripts/import_nse_bhavcopy.py /path/to/official-nse-bhavcopy.csv
```

The importer accepts common NSE UDiFF and legacy bhavcopy column names, imports EQ series only, validates OHLCV and records provider `NSE_BHAVCOPY`. It creates distinct `NSE-EOD:<SYMBOL>` tokens so NSE daily data cannot overwrite Angel One instrument tokens. NSE bhavcopy is daily EOD data; it cannot recreate intraday candles and is not eligible for intraday scanner signals.

Official references:
- https://www.nseindia.com/market-data
- https://www.nseindia.com/all-reports
- https://www.nse.in/static/nse-terms-of-use
- https://www.nse.in/static/market-data/real-time-data-subscription
- https://www.nse.in/static/nse-data-and-analytics/data-information-vending

## Data quality rules

Persist provider, exchange timestamp, received timestamp and freshness status with each quote/candle. Stop live signals if feed freshness or instrument mapping cannot be verified. Never mix delayed NSE reference data with live Angel One values without labeling each source. Historical EOD rows are for reference/charting only; the scanner continues to accept only fresh Angel One intraday candles.

## SmartAPI historical request pacing

ShareMarket applies a conservative 30-second minimum gap between historical-candle API requests per running backend process. Do not remove this throttle without checking current official limits and actual broker responses.

References:
- https://smartapi.angelone.in/docs/RateLimit
- https://smartapi.angelone.in/docs/MarketData
- https://smartapi.angelone.in/smartapi/forum/topic/5748/historical-getcandledata-http403-ab1021-at-approximately30-second-pacing-request-enforcing-quota-clarification/2

## Static IP scope

Angel One's current SmartAPI compliance page says registered static IP is required for API order execution. Market-data development can continue without enabling order submission; live order submission remains blocked until a registered static IP and all other execution gates are verified.

Official reference:
- https://smartapi.angelone.in/exchange-regulations
