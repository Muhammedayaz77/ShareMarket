# Angel One API diagnostics

The backend writes two separate JSON Lines files:

- `logs/apiRequest.log` — application-level operation name and sanitized request payload.
- `logs/apiResponse.log` — matching event ID, sanitized response, success flag, error text and elapsed time in milliseconds.

Both files rotate at 2 MB and retain five backup files. They are runtime-only and
ignored by Git. Set `API_LOG_DIR` to a private, writable directory on the server.
If unset, the application writes to the repository-root `logs/` directory.

## Instrumented operations

The current Angel One service records login/session creation, profile verification,
market quotes, historical candles, order placement, order-book reads, WebSocket
connection, subscription, errors and close events. Each request/response pair uses
the same `event_id` so it can be correlated across the two files.

WebSocket tick messages are intentionally not written one-by-one: a full market
stream can produce a very large log and expose unnecessary trading activity.
The live tick cache and candle aggregator continue to work as before.

## Security and limitations

API keys, client codes, PIN/TOTP values, broker session tokens, authorization
headers and profile contact fields are redacted before writing. Symbol tokens
such as NSE instrument token `3045` are retained because they are required to
diagnose market-data requests.

The SmartAPI SDK owns its internal HTTP transport. These logs capture the
application-level SDK method, sanitized arguments, returned SDK payload and
exceptions; they do not claim to capture every low-level HTTP retry, raw header
or wire-level response. Never upload log files publicly. They can contain order
and market activity even after credential redaction.
