# cPanel deployment — ShareMarket

This guide deploys the FastAPI application and its bundled vanilla-JS dashboard through cPanel Python App / CloudLinux Passenger. The cPanel application is a WSGI host, so the repository includes a2wsgi and the root-level passenger_wsgi.py adapter.

## Deployment layout

- Git repository: /home/CPANEL_USER/Repositories/ShareMarket
- Python application root: `Repositories/ShareMarket` (the folder containing passenger_wsgi.py)
- Startup file: passenger_wsgi.py
- Entry point: application
- Application URL: the ShareMarket subdomain, for example https://sharemarket.hindtechgroup.co.in
- Python: 3.10.22 (existing configured cPanel application)

The repository root, domain document root, and Python application root intentionally point to the same directory: `/home/CPANEL_USER/Repositories/ShareMarket`. The complete Git repository and application code live here; there is no second source-code copy under `Repositories/`. Keep the cPanel-managed `.htaccess` file in this directory because it contains the Passenger routing configuration. The FastAPI application serves `/`, `/app-static/*` and API routes from this repository. The deployment task does not delete or copy application files; it only creates `tmp/` and touches `tmp/restart.txt` to restart Passenger.

**Important security check:** because this directory is also the public domain root, verify that the cPanel/Passenger `.htaccess` rules prevent direct HTTP access to repository internals and sensitive files, including `.git/`, `.env`, Python source, backend configuration, logs, database files, and deployment metadata. Do not remove or replace the cPanel-generated Passenger directives while applying access restrictions.

Do not set the application root to backend/ or frontend/. The FastAPI module imports from backend.app and serves frontend/ relative to the repository root.

## 1. Git clone

In cPanel → Git Version Control → Create:
- Clone URL: https://github.com/Muhammedayaz77/ShareMarket.git
- Repository path: Repositories/ShareMarket (use the actual account home path shown by cPanel)
- Repository name: ShareMarket

This plan intentionally places the repository in the domain document root. Do not create a second repository copy elsewhere. Preserve Passenger routing and verify that HTTP requests cannot read repository internals or sensitive files.

## 2. Create a separate MySQL database

In cPanel → MySQL Database Wizard:
- Create a database dedicated to ShareMarket.
- Create a dedicated database user with a strong unique password.
- Grant only the privileges needed by this single application (normally ALL on this dedicated database because Alembic must create/alter its schema).
- Record the exact database name, username, password and host shown by cPanel. cPanel often prefixes database and user names.

Never reuse the PharmaFlow database or credentials.

## 3. Create Python application

In cPanel → Setup Python App:
- Python version: 3.10.22 (keep the existing configured runtime).
- Application root: `Repositories/ShareMarket` (relative to the cPanel home directory; same physical directory as the domain document root).
- Application URL: select the ShareMarket subdomain and root path.
- Application startup file: passenger_wsgi.py
- Application entry point: application
- Environment: production

Create the app, then use the virtualenv command displayed by cPanel to activate its environment.

## 4. Install dependencies and migrate database

From the cPanel Python App page, use its virtualenv activation command, then run:

```bash
cd ~/Repositories/ShareMarket
pip install --upgrade pip
pip install -r backend/requirements.txt
alembic upgrade head
```

If the cPanel terminal starts outside the repository, change to the actual repository path first. Do not run Alembic until the production DATABASE_URL is set correctly.

### If cPanel Terminal is not available

You do not need cPanel Terminal just to create the new tables in this release. On application startup, `init_db()` calls SQLAlchemy `Base.metadata.create_all()`; it creates missing tables, including `api_audit_logs` and `option_quote_snapshots`, after the updated models are deployed. Therefore:
1. Use **Git Version Control → Update from Remote**.
2. Open **Setup Python App → Restart**.
3. Open the website and check **Logs**, **My Profile & Funds**, and **NIFTY Option Chain**.

For Alembic revision tracking (recommended, but not required for these additive tables), use **cPanel → Cron Jobs** as a one-time command if Terminal is unavailable. Copy the exact Python executable path shown on the Setup Python App page and use this command, replacing the placeholders:

```bash
cd /home/CPANEL_USER/Repositories/ShareMarket && /home/CPANEL_USER/virtualenv/Repositories/ShareMarket/3.10/bin/python -m alembic upgrade head >> /home/CPANEL_USER/Repositories/ShareMarket-migration.log 2>&1
```

Schedule it every minute temporarily, check `sharemarket-migration.log` for a successful upgrade, then remove the cron entry immediately. Do not guess the virtualenv path or run the command against the wrong database. The application must already have the production `DATABASE_URL` configured.

## 5. Set environment variables in Python App

Set these in the cPanel Python App environment-variable section. Do not commit them to GitHub and do not send them in chat.

Required:
- APP_NAME=ShareMarket
- COMPANY_NAME=Hind Tech Group
- APP_ENV=production
- APP_HOST=0.0.0.0
- LOG_LEVEL=INFO
- CORS_ALLOWED_ORIGINS=https://muhammedayaz77.github.io (exact-origin CORS only; GitHub Pages remains read-only and cannot read private APIs without a production session)
- DATABASE_URL=mysql+pymysql://CPANEL_DB_USER:URL_ENCODED_PASSWORD@localhost:3306/CPANEL_DB_NAME?charset=utf8mb4
- MARKET_DATA_MODE=demo initially
- TRADING_MODE=paper
- AUTO_TRADING_ENABLED=false
- MANUAL_LIVE_ORDERS_ENABLED=false
- ANGEL_STATIC_IP_VERIFIED=false
- LIVE_EXECUTION_CONTROLS_VERIFIED=false
- PERSONAL_AUTH_VERIFIED=false
- INITIAL_CAPITAL_INR=5000
- MAX_CAPITAL_INR=10000
- MIN_RISK_PER_TRADE_INR=25
- MAX_RISK_PER_TRADE_INR=50
- DAILY_LOSS_LIMIT_INR=100
- MAX_SIMULTANEOUS_POSITIONS=1

Add Angel One values only after verifying the broker account and only in cPanel environment variables:
- ANGEL_API_KEY
- ANGEL_CLIENT_CODE
- ANGEL_TOTP_SECRET
- ANGEL_CREDENTIALS_ENCRYPTION_KEY (required for signed browser sessions and encrypted credential updates; generate once using the command in the section below)
- `API_LOG_DIR` (optional; use a private writable directory for `apiRequest.log`, `apiResponse.log` and `apiError.log`; default is the repository-root `logs/` directory)

Do not add the trading PIN. It is entered in the dashboard login dialog for the session.

URL-encode reserved characters in the MySQL username/password before placing them in DATABASE_URL. Keep the database password private.

## 6. Restart and smoke-test

First use **Git Version Control → Update from Remote** to pull the complete latest `main` commit into `/home/CPANEL_USER/Repositories/ShareMarket`. Do not upload only selected files: the HTML shell, JavaScript modules and FastAPI backend must come from the same commit. The Git deployment task only touches the Passenger restart marker in this same directory. Then click **Restart** on the Python App page. The homepage and `/app-static/*` responses send `Cache-Control: no-store` to prevent stale dashboard assets from being reused. Then verify:
- https://sharemarket.hindtechgroup.co.in/api/health returns status ok.
- The root URL serves the dashboard.
- Static CSS loads from /app-static/css/styles.css.
- Click Connect Angel One and enter your MPIN. Successful broker authentication creates the private browser session used by protected APIs.
- System settings show paper mode and all live-order controls disabled.
- Database-backed features work after a test record is saved and read back.
- Open the Angel One login dialog, click **Update** beside Submit/Cancel, and confirm the server public IP is saved and remains visible after closing/reopening the dialog.
- Open **Logs** in the sidebar and check API Request, API Response and Error tabs.

The public /api/health endpoint is a liveness check only. It does not prove database readiness, Angel One connectivity, fresh market data or trading readiness.

## 7. Market data and trading safety

Start with MARKET_DATA_MODE=demo and TRADING_MODE=paper. After the application is stable, configure Angel One credentials and test manual broker login, NSE instrument sync, WebSocket connection, tick freshness and historical candles during market hours. Only then consider MARKET_DATA_MODE=live.

Live order execution remains locked. Do not change any live-order safety flags to true as part of deployment. A working dashboard or live quote feed is not proof that order execution is safe. Static-IP approval, broker permissions, partial fills, reconciliation, protective exits, outage handling and end-to-end paper validation must be independently completed first.

## Troubleshooting

- 404 at /: confirm the Python App URL is mapped to the subdomain and the app root points to the repository root.
- Passenger startup error: confirm passenger_wsgi.py and backend/requirements.txt are in the repository and dependencies were installed in the cPanel virtualenv.
- 500 at /: inspect cPanel Errors; common causes are missing dependencies, wrong Python version, incorrect app root or invalid environment variables.
- API returns 401: connect Angel One with your MPIN to create a personal browser session. The session expires after 8 hours; reconnect to create a new one.
- API returns 403: refresh the page and retry; the browser session's CSRF token may be stale.
- Database errors: verify the cPanel-prefixed database/user names, host, grants and URL-encoded password, then run alembic upgrade head and restart Passenger.

## Secure Angel One credential updates

Set `ANGEL_CREDENTIALS_ENCRYPTION_KEY` as a cPanel Python App environment variable before using **Settings → Update Angel One API Settings**. Generate it once with:

```bash
python -c "import secrets,base64; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"
```

Keep the same key in a secure password manager/backup and do not rotate or delete it while encrypted credentials exist in the database. The dashboard stores API Key, Client Code and TOTP seed encrypted with AES-256-GCM. The dashboard uses an expiring signed HttpOnly browser session issued after successful Angel One MPIN login, with CSRF protection for write requests. `ANGEL_CREDENTIALS_ENCRYPTION_KEY` is also used to derive a separate session-signing key; keep it stable and private. The Angel One login dialog's **Update** button fetches the current server public egress IP and stores it in the `app_runtime_settings` database table. It displays the saved IP and last-updated time; if the lookup fails, the previous saved IP remains unchanged. Run `alembic upgrade head` after pulling this release so the table exists. The app does not change Angel One's IP whitelist; update that manually through the broker's official process.

The sidebar **Logs** page shows API Request, API Response and Error records from the server. Records are stored in the production database; default retention is 3 days and can be changed from 1 to 30 days in the Logs page. Run `alembic upgrade head` to create the `api_audit_logs` table before restarting the app. The viewer requires the personal browser session issued after Angel One MPIN login. The middleware records API method/path/query/client metadata, HTTP status and sanitized JSON response data; request bodies and headers are intentionally excluded. Credentials and tokens are redacted. Configure `API_LOG_DIR` to a private writable directory with persistent storage if logs must survive deployments.
