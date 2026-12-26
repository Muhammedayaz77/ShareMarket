# ShareMarket Application Rules

This file is the mandatory engineering and delivery rulebook for every change to ShareMarket. Read it before inspecting or modifying code. If another document conflicts with this file, preserve the stricter security, trading-safety and user-approved scope requirements, then update the conflicting document in the same change.

## 1. Product scope
- Personal, single-user Indian NSE equity intraday research and paper-trading application.
- Preserve HTML5, CSS3, vanilla JavaScript ES modules, Python, FastAPI, Angel One SmartAPI / SmartWebSocketV2 and TradingView Lightweight Charts.
- Do not introduce React, Angular, Vue, a mobile app, multi-user/tenant features or a different broker without explicit approval.
- Preserve the existing UI design and working functionality unless a change is required and approved.

## 2. Git and change control
- Inspect the current GitHub `main` branch and relevant files before every change.
- All approved development changes are committed directly to `main`. Do not create feature branches or PRs.
- Before each major change, create a clearly named `backup/*` branch pointing to the exact current `main` commit. Backup branches are copies/checkpoints only and must never be used for development.
- Never overwrite unrelated changes. Fetch the latest file/blob SHA before each sequential update.
- Keep commits small and meaningful. Update requirements, roadmap, architecture and deployment documentation in the same change when behaviour or setup changes.
- Never tell the user to deploy until code changes are committed to main, CI is green, relevant regression tests pass, and deployment instructions/configuration are complete.
- Never claim a test, production check, broker connection or deployment succeeded unless its result was actually observed.

## 3. Mandatory inspection before coding
1. Read this file and `REQUIREMENTS.md`.
2. Read `ARCHITECTURE.md`, `README.md`, the relevant `docs/*` pages and current roadmap.
3. Inspect the current implementation, callers, database models/migrations, tests and environment variables.
4. Identify affected files and backwards-compatibility/deployment impact.
5. Reuse existing services, repositories, API clients, ViewModels and UI components. Do not duplicate or rewrite working code unnecessarily.
6. For a reported UI issue, inspect the actual HTML, CSS, JavaScript event flow and responsive breakpoints. Request a new screenshot only if current visual evidence is essential and cannot be established from the repository.

## 4. Architecture rules
### Frontend
- Keep HTML/CSS/vanilla JS ES modules only.
- Follow the existing MVVM-inspired structure: Views render; ViewModels coordinate; API/domain services own requests and data; ApiHandler/ApiClient provide the shared transport.
- Do not call raw fetch from UI event handlers when an existing API service/ViewModel is available.
- Keep responsive layouts usable on desktop and mobile. Dialogs must remain scrollable and controls reachable on short screens.
- Use accessible labels, keyboard handling, meaningful loading/empty/error states and prevent duplicate submissions.

### Backend
- Keep FastAPI route controllers, Pydantic models, services, repositories and SQLAlchemy models separated.
- Use type hints, dependency injection, bounded timeouts, explicit error handling and useful structured logs.
- Keep broker credentials and tokens server-side. Never return secrets or write them to logs.
- Add/adjust Alembic migrations for schema changes. Do not rely on create_all as a replacement for production migration history.

## 5. Security
- Never put secrets in source code, frontend bundles, Git history, screenshots or chat.
- Never solve an authentication issue by exposing private account, broker, settings, logs or trading APIs publicly.
- Personal authentication must be server-enforced, session-based, expiring, protected against CSRF where cookies are used, and compatible with same-origin production. Public endpoints must be explicitly allowlisted and non-sensitive.
- MPIN is transient input only and must not be persisted or logged.
- Preserve exact-origin CORS and GitHub Pages read-only restrictions.
- Validate request data server-side. Apply safe rate limits to authentication and sensitive operations.
- Logs must redact API keys, client credentials, MPIN, TOTP, JWT/feed tokens, cookies and personal account data.

## 6. Trading safety
- Auto Trading defaults OFF. Manual live orders remain disabled until separately approved and all safety/compliance gates pass.
- AI may explain/rank but must not bypass deterministic validation or risk controls.
- Never invent market data, prices, timestamps, fills or broker status. Label live, delayed, historical and demo data.
- Reject stale/invalid data, duplicate orders, unsuitable liquidity, capital/risk-limit breaches and invalid risk/reward.
- Preserve ₹5,000 initial capital, ₹10,000 maximum capital, ₹25–₹50 planned risk/trade, ₹100 daily loss limit and one simultaneous position unless explicitly changed by the user.
- No live trading enablement as part of a routine bug-fix or deployment.

## 7. Test and acceptance rules
For each change:
- Add a regression test that fails before the fix and passes after it.
- Run relevant Python tests, JavaScript syntax/tests, compile checks and migration checks.
- Test successful, invalid, missing, timeout and failure paths where relevant.
- Test GitHub Pages read-only behaviour and local/production environment routing when affected.
- Verify mobile/responsive layout when UI changes are involved.
- Check that no secrets appear in responses or logs.
- Review the complete diff and run the full CI suite before declaring the change ready.
- External checks that cannot be performed in CI (cPanel environment, MySQL, Angel One login, WebSocket, static IP and market-hours freshness) must remain explicitly marked unverified until tested on the real service.

## 8. Completion reporting
Every task update must state:
- What changed and exact file paths.
- Tests actually run and their results.
- Any migrations or environment-variable changes.
- What remains blocked/unverified and why.
- Whether production deployment is safe to perform.
Do not say "all bugs fixed" or "production ready" based only on static inspection or passing unit tests.

## 9. Documentation maintenance
- `REQUIREMENTS.md` is the authoritative feature/scope and acceptance checklist.
- `docs/development-roadmap.md` tracks implementation status; never mark an item complete without evidence.
- `docs/production-readiness.md` tracks deployment gates and external validation.
- `README.md` is the user-facing overview and setup guide.
- `ARCHITECTURE.md` is the architecture reference.
- Update all affected documents with every requirement, behaviour, migration, environment or deployment change.
