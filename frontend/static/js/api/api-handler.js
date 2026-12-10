import { ApiClient } from "./api-client.js";
import { MarketApi } from "./market-api.js";
import { BrokerApi } from "./broker-api.js";
import { TradingApi } from "./trading-api.js";
import { SystemApi } from "./system-api.js";
import { BacktestApi } from "./backtest-api.js";
import { StaticDataApi } from "./static-data-api.js";

/** The only frontend entry point for HTTP requests. Domain APIs are injected. */
export class ApiHandler {
  constructor({ client, marketApi, brokerApi, tradingApi, systemApi, backtestApi, staticDataApi } = {}) {
    this.client = client || new ApiClient();
    this.marketApi = marketApi || new MarketApi(this.client);
    this.brokerApi = brokerApi || new BrokerApi(this.client);
    this.tradingApi = tradingApi || new TradingApi(this.client);
    this.systemApi = systemApi || new SystemApi(this.client);
    this.backtestApi = backtestApi || new BacktestApi(this.client);
    this.staticDataApi = staticDataApi || new StaticDataApi(this.client);
  }

  fetch(path, options = {}) {
    if (path.startsWith("/api/v1/market/")) return this.marketApi.request(path, options);
    if (path.startsWith("/api/v1/broker/")) return this.brokerApi.request(path, options);
    if (path.startsWith("/api/v1/trading/")) return this.tradingApi.request(path, options);
    if (path.startsWith("/api/v1/system/") || path.startsWith("/api/v1/health")) return this.systemApi.request(path, options);
    if (path.startsWith("/api/v1/backtest/")) return this.backtestApi.request(path, options);
    if (path.startsWith("/static/")) return this.staticDataApi.request(path, options);
    throw new Error("No API class is registered for endpoint: " + path);
  }
}
