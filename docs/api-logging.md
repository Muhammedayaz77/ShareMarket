# ShareMarket API diagnostics

API Request, API Response and Error events are written to the configured application database (SQLite locally, MySQL in production) and mirrored to small rotating JSONL files for server-side troubleshooting.

## In-app Logs page

Open **Logs** in the sidebar. The three tabs show the newest events first:
- **API Request** — method, endpoint, query, client address and event ID.
- **API Response** — correlated event ID, HTTP status, sanitized JSON response, success flag and duration.
- **Error** — HTTP error responses and unhandled API exceptions.

Use **Refresh logs** to reload the selected category.

## Retention

The default database retention is **3 days**. In the Logs page, select **1–30 days** and press **Save retention**. The selected value is stored in `app_runtime_settings` and survives application restarts. Records older than the selected number of days are automatically purged during application startup, each API audit write, and each log read. This means old records are removed at the next app activity if the server is completely idle at the expiry moment.

The retention window applies to database records. Rotating diagnostic files are independently bounded by a 2 MB file size and five backups per category; configure `API_LOG_DIR` to a private writable directory with persistent storage if those files are needed.

## Coverage and security

The HTTP middleware records API traffic handled by FastAPI, including access failures, HTTP 4xx/5xx responses and raised exceptions. The Logs endpoint itself is excluded to avoid recursive logging. Existing Angel One service-level request/response events are also stored.

Request bodies and HTTP headers are deliberately not stored. JSON response values are recursively redacted for API keys, client codes, PINs, passwords, TOTP/OTP values, JWT/session/feed tokens, authorization values and common contact fields. The Logs page is protected by the private `SHAREMARKET_ACCESS_KEY`.

The UI pattern library is educational. A pattern detection is not a trade signal; verify live candle source, trend context, support/resistance, volume, candle close and confirmation before acting.
