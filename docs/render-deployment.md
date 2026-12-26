# Render deployment preparation

This is an optional deployment path. The primary cPanel/Passenger instructions are in [cpanel-deployment.md](cpanel-deployment.md). The Render Blueprint is `render.yaml`; automatic deployments are disabled intentionally so changes can be reviewed before a production update.

## Blueprint

- Runtime: Python 3.11
- Build: `pip install -r backend/requirements.txt`
- Start: `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/api/health`
- Frontend: served by FastAPI at `/`
- Auto-deploy: disabled

## Required environment

The application access-key middleware is implemented. Every API route except the public liveness endpoint `/api/health` requires the `x-sharemarket-access-key` header. The frontend asks for the key and keeps it in page memory; it is not a replacement for secure device and secret handling.

Before the production service can start, configure these values privately in Render:

- `SHAREMARKET_ACCESS_KEY`: a random secret of at least 32 characters.
- `CORS_ALLOWED_ORIGINS`: `https://muhammedayaz77.github.io` for the GitHub Pages preview.
- `DATABASE_URL`: a persistent MySQL URL using the `mysql+pymysql://` scheme. Production configuration rejects SQLite.
- `API_LOG_DIR`: the Blueprint defaults this to `/tmp/sharemarket-logs`. Render ephemeral storage means diagnostic logs may not survive a restart or deploy.

Generate the application key locally with:

```bash
openssl rand -hex 32
```

Paste it directly into Render. Never send it in chat or commit it to GitHub.

Add Angel One values only in Render's private Environment page, after broker configuration has been verified:

- `ANGEL_API_KEY`
- `ANGEL_CLIENT_CODE`
- `ANGEL_TOTP_SECRET`

Do not add the trading PIN as an environment variable. It is entered at runtime for broker login. Do not put credentials in `render.yaml`.

## Database and service limitations

A persistent MySQL database is mandatory because production settings reject SQLite. Do not rely on a free ephemeral filesystem for database persistence. The free web service may spin down while idle and is not suitable for dependable intraday WebSocket streaming or automated trading. Verify uptime, broker connectivity, network/static-IP requirements and supported service plan before considering live-market use.

## Deploy steps (only when explicitly approved)

1. In Render, choose **New +** → **Blueprint**.
2. Connect GitHub and select `Muhammedayaz77/ShareMarket`, branch `main`.
3. Review the service settings and keep auto-deploy disabled.
4. Configure `SHAREMARKET_ACCESS_KEY` and a persistent MySQL `DATABASE_URL` in the Render Environment page.
5. Add Angel One credentials only after verifying the broker setup; keep all live-order controls false.
6. Deploy and verify `/api/health`, the dashboard, protected API access and database operations.
7. Test broker login, instrument sync, WebSocket tick freshness and historical candles separately during market hours.

A successful health check proves only that FastAPI is running. It does not prove Angel One authentication, live ticks, data accuracy, broker permissions or safe order execution. Auto trading and manual live orders remain OFF.
