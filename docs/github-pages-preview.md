# GitHub Pages production-API preview

## Environment separation

ShareMarket has three runtime targets selected by hostname. No secret or API key is embedded in the static frontend.

| Runtime | Frontend | API destination | Data behaviour |
| --- | --- | --- | --- |
| Local development | `http://127.0.0.1:8000` | Same local FastAPI process | Local SQLite / local .env |
| GitHub preview | `https://muhammedayaz77.github.io/ShareMarket/` | `https://sharemarket.hindtechgroup.co.in` | Production API, GET-only preview |
| Live production | `https://sharemarket.hindtechgroup.co.in` | Same-origin production FastAPI | Existing production configuration/database |

GitHub Pages serves only HTML, CSS and JavaScript. It does not run Python or FastAPI. The preview therefore reads API data from the existing production FastAPI service.

## Production safety

Requests from the GitHub preview include `X-ShareMarket-Client-Environment: github-preview`. The production API rejects all non-GET/HEAD/OPTIONS requests carrying this marker. This prevents the preview from changing production database records, starting/stopping the production broker session, submitting paper/live orders, or triggering sync/scan/history-write operations.

The preview can render the full dashboard and read production-backed GET endpoints. Buttons that require a write or broker action are intentionally blocked in preview mode. Use the local FastAPI/SQLite environment to test write workflows. The live production website remains unchanged and continues to use same-origin API requests.

All protected API requests still require the private `SHAREMARKET_ACCESS_KEY`, entered at runtime. It is not stored in GitHub Pages, source code, localStorage or the repository. CORS allows only the exact GitHub Pages origin by default; additional origins must be explicitly configured in the backend environment using `CORS_ALLOWED_ORIGINS` (comma-separated origins).

## Enable GitHub Pages once

1. Open repository Settings → Pages.
2. Under Build and deployment, select **GitHub Actions** as the source.
3. Merge the Pages workflow into `main`.
4. The workflow publishes the static repository site after frontend changes.
5. Open `https://muhammedayaz77.github.io/ShareMarket/`.

This deployment publishes the GitHub preview only. It does not deploy or change the cPanel production backend. For preview-to-production API calls to work, production must run the backend code that enables the GitHub Pages CORS origin and preview read-only middleware. Do not change production environment secrets or database settings for this preview.

## Validation

- GitHub Pages static HTML/JS/CSS is served from the repository.
- The preview resolves the production API origin centrally.
- Browser requests include the preview marker and private access-key header.
- Backend CORS preflight permits the exact GitHub Pages origin and required headers.
- Preview POST/PUT/PATCH/DELETE requests are rejected before route handlers execute.
- Local and production hostnames continue using same-origin/local API routing.
