# ShareMarket Architecture

The application uses an MVVM-inspired frontend and a layered FastAPI backend. Keep provider, transport, business rules, persistence, and presentation separated.

## Frontend (HTML, CSS, Vanilla JavaScript)

- **Views:** `frontend/index.html` and CSS render the workspace.
- **ViewModels:** `frontend/static/js/viewmodels/` coordinate view workflows and receive dependencies through constructors.
- **API Handler:** `frontend/static/js/api/api-handler.js` is the only HTTP entry point used by ViewModels.
- **Domain API classes:** `MarketApi`, `BrokerApi`, `TradingApi`, `SystemApi`, `BacktestApi`, and `StaticDataApi` each own one endpoint family.
- **API Client:** `ApiClient` owns the fetch transport and common request headers.
- **Composition root:** `dependencies.js` constructs the graph and injects the API handler into ViewModels.

Do not call browser `fetch()` directly from views or UI event handlers. Add endpoint behavior to the appropriate domain API class and route it through `ApiHandler`.

## Backend (Python / FastAPI)

- **API Controllers:** `backend/app/api/routes/` define one router module per domain.
- **Dependency providers:** `backend/app/core/dependencies.py` provides application services, repositories, settings, and database handlers using FastAPI `Depends`.
- **Services:** `backend/app/services/` contain business logic and provider adapters.
- **Repositories:** `backend/app/repositories/` own SQL persistence queries.
- **Models:** `backend/app/models/` define persisted entities.
- **Database Handler:** `DatabaseHandler` is the market-data access boundary used by API controllers and backtesting.
- **Composition/lifecycle:** `backend/app/main.py` initializes the database and application lifecycle.

Inject dependencies into route handlers instead of constructing provider services or repositories inside endpoints. Keep Angel One credentials and sessions server-side.

## Market data provider rule

Historical CSV and Angel One candles use the normalized candle/instrument model. Scanner, chart and backtest consumers should use the Database Handler/repository interface, not provider-specific CSV parsing. When the live provider is enabled, provider selection belongs behind the service/data-access boundary; frontend Views and ViewModels should not change.

## Safety

- Auto trading remains OFF by default.
- Historical test data is not live market data and must never be treated as a live signal source.
- No API key, PIN, TOTP seed, JWT, or feed token may be exposed to frontend code.
