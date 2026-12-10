import { ApiClient } from "./api/api-client.js";
import { ApiHandler } from "./api/api-handler.js";
import { MarketApi } from "./api/market-api.js";
import { BrokerApi } from "./api/broker-api.js";
import { TradingApi } from "./api/trading-api.js";
import { SystemApi } from "./api/system-api.js";
import { BacktestApi } from "./api/backtest-api.js";
import { StaticDataApi } from "./api/static-data-api.js";

/** Composition root: construct dependencies once and inject them into ViewModels. */
export function createAppDependencies(overrides = {}) {
  const client = overrides.client || new ApiClient({ fetchImplementation: overrides.fetchImplementation });
  const marketApi = overrides.marketApi || new MarketApi(client);
  const brokerApi = overrides.brokerApi || new BrokerApi(client);
  const tradingApi = overrides.tradingApi || new TradingApi(client);
  const systemApi = overrides.systemApi || new SystemApi(client);
  const backtestApi = overrides.backtestApi || new BacktestApi(client);
  const staticDataApi = overrides.staticDataApi || new StaticDataApi(client);
  const apiHandler = overrides.apiHandler || new ApiHandler({
    client, marketApi, brokerApi, tradingApi, systemApi, backtestApi, staticDataApi,
  });
  return { client, marketApi, brokerApi, tradingApi, systemApi, backtestApi, staticDataApi, apiHandler };
}
