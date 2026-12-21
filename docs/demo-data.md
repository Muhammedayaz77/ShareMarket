# Demo data policy

The default application mode is `MARKET_DATA_MODE=demo`. The files in `frontend/static/data/` are **synthetic fixtures**, not NSE history and not live market data. They exist only to exercise chart, pattern and market-depth UI when Angel One is not connected.

- `demo-candles.json`: generated 5-minute sample candles for UI testing.
- `demo-market-depth.json`: illustrative five-level bid/ask book. It must never be used for trade decisions.
- Demo fixtures are not persisted as exchange candles, are not valid backtest input and are excluded from scanner eligibility.
- Angel One SmartAPI is the primary source for verified live quotes, WebSocket ticks and historical intraday candles.
- NSE official bhavcopy is a secondary source for daily EOD OHLCV only. Import an already downloaded official CSV with `python scripts/import_nse_bhavcopy.py /path/to/file.csv`.
- NSE EOD data cannot recreate intraday candles. Historical market depth cannot be reconstructed from OHLCV.
- Every API response and UI view must preserve provider/source and timestamp; never mix demo, EOD, historical broker and live records without explicit labels.
