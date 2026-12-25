# Angel One API diagnostics

The backend creates two separate rotating JSON Lines files:

- `logs/apiRequest.log`: application-level outbound Angel One operation names and sanitized request payloads.
- `logs/apiResponse.log`: sanitized responses, success/failure, duration and exception details.

Each file rotates at 2 MB and retains five backups. Runtime logs are ignored by Git.
Set `API_LOG_DIR` to use a private writable directory; otherwise the repository's
`logs/` directory is used.

Sensitive values (API keys, client codes, PINs, TOTP seeds, passwords and session
tokens) are redacted before writing. Keep diagnostic logs private because they can
contain account activity, order information and market data.

The logger captures application-level SmartAPI operations and final SDK outcomes.
It does not expose every internal retry made inside the SDK's HTTP transport.
