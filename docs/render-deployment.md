# Render deployment preparation

## Blueprint

The repository includes `render.yaml` for the `main` branch.

- Runtime: Python
- Build: `pip install -r backend/requirements.txt`
- Start: `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/api/health`
- Frontend: served by FastAPI at `/`; use the Render service URL for the dashboard.
- Auto-deploy: disabled intentionally.

## Important deployment blocker

Do not manually deploy this service publicly yet. The current API does not enforce a private single-user access token or login gate. CORS is not authentication. Until that access gate is implemented and tested, a public service could expose personal paper-trading data and broker-session actions to unauthorised callers.

The Angel One broker endpoints must only be enabled after the access gate is in place. Keep all live-order controls OFF.

## Render environment

The Blueprint prompts for the required `SHAREMARKET_ACCESS_KEY` secret. Generate a strong random value locally (for example, `openssl rand -hex 32`) and paste it directly into Render. Do not send it in ChatGPT or commit it to GitHub. The dashboard asks for this key before it makes any protected API request. The key is held in page memory only; re-enter it after reloading the page.

Add these Angel One values only in the Render Dashboard's Environment page:

- `ANGEL_API_KEY`
- `ANGEL_CLIENT_CODE`
- `ANGEL_TOTP_SECRET`

The access key protects the API endpoints but is not a replacement for HTTPS, a private device, or secure handling of the secret.

Do not add the Angel One trading PIN as an environment variable. The PIN is entered at runtime for the broker login flow. Do not commit secrets to GitHub.

## Database and instance limitations

The blueprint uses the app's existing SQLite default for a temporary smoke test. A free Render filesystem is not durable, so SQLite data can be lost on restart/redeploy. The free web service can also spin down while idle; it is not suitable for dependable intraday WebSocket streaming or automated trading. Configure a persistent production MySQL database and verify broker connectivity, service uptime, and any Angel One static-IP/order requirements before considering live execution.

## Deploy steps (after security gate is completed)

1. In Render, choose **New +** → **Blueprint**.
2. Connect GitHub and select `Muhammedayaz77/ShareMarket`.
3. Select branch `main` and the repository's `render.yaml`.
4. Review the service settings; keep auto-deploy disabled until the security review is complete.
5. After the private access gate is implemented, add credentials in Render Environment (never in GitHub).
6. Deploy and verify `https://<your-render-service>.onrender.com/api/health`.
7. Open the service root URL for the dashboard. The GitHub Pages URL is static hosting and is not the target for the FastAPI-backed application.

A successful health check proves only that FastAPI is running. It does not prove Angel One authentication, live ticks, data accuracy, or order execution.
