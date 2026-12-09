# Demo data policy

The files in `frontend/static/data/` are **synthetic fixtures**, not NSE history and not live market data. They exist only to exercise the chart, pattern and market-depth UI when Angel One is not connected.

- `demo-candles.json`: generated 5-minute sample candles for UI testing.
- `demo-market-depth.json`: illustrative five-level bid/ask book. It must never be used for trade decisions.
- Historical OHLCV should be imported from Angel One SmartAPI Historical API (requires authenticated account and valid NSE symbol token), or from NSE daily bhavcopy archives. NSE daily bhavcopy is EOD data and cannot recreate intraday candles.
- Historical market depth cannot be reconstructed from OHLCV. Store depth snapshots only when a verified live market-depth feed is available.
- Every API response and UI view must preserve its provider/source and timestamp; never mix demo and live records.
