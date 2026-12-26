# ShareMarket API diagnostics

The backend writes three separate, rotating JSON Lines files in the configured `API_LOG_DIR` (or the repository-root `logs/` directory by default):

- `apiRequest.log` — API method, path, query string, client address and event ID.
- `apiResponse.log` — correlated event ID, HTTP status, sanitized JSON response, success flag and elapsed time.
- `apiError.log` — HTTP error responses and unhandled API exceptions with the same event ID.

Each file rotates at 2 MB and retains five backups. The in-app **Logs** page reads the latest records and has three tabs: **API Request**, **API Response** and **Error**. Use the Refresh logs button to reload the selected category.

## Coverage

The HTTP middleware records API requests handled by FastAPI, including 4xx/5xx responses and raised exceptions. The existing Angel One service audit records remain available in the same request/response files. WebSocket tick messages are not logged one-by-one because they can create excessive volume.

## Security

Request bodies and HTTP headers are deliberately not stored. This avoids persisting MPINs, access keys and broker credentials. JSON response values are recursively redacted for API keys, client codes, PINs, passwords, TOTP/OTP values, JWT/session/feed tokens, authorization values and common contact fields before they are written. The logs endpoint is protected by the private `SHAREMARKET_ACCESS_KEY`.

The log viewer displays the newest records first (up to 200 per request). The viewer does not read rotated backup files. Configure `API_LOG_DIR` to a private, writable and persistent server directory if logs must survive deployments or application restarts. Never publish raw log files; they can contain account, order and market activity even after credential redaction.
