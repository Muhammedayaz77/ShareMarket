import { environment } from "./config/environment.js";
import { ApiClient } from "./api/api-client.js";
import { ApiHandler } from "./api/api-handler.js";
import { MarketApi } from "./api/market-api.js";
import { BrokerApi } from "./api/broker-api.js";
import { TradingApi } from "./api/trading-api.js";
import { SystemApi } from "./api/system-api.js";
import { BacktestApi } from "./api/backtest-api.js";
import { StaticDataApi } from "./api/static-data-api.js";
import { MarketViewModel } from "./viewmodels/market-viewmodel.js";
import { BrokerViewModel } from "./viewmodels/broker-viewmodel.js";
import { TradingViewModel } from "./viewmodels/trading-viewmodel.js";
import { SystemViewModel } from "./viewmodels/system-viewmodel.js";
import { BacktestViewModel } from "./viewmodels/backtest-viewmodel.js";
import { StaticDataViewModel } from "./viewmodels/static-data-viewmodel.js";

/** Composition root: construct dependencies once and inject them into ViewModels. */
export function createAppDependencies(overrides = {}) {
  const client = overrides.client || new ApiClient({
    baseUrl: environment.apiBaseUrl,
    clientEnvironment: environment.apiClientHeader,
    fetchImplementation: overrides.fetchImplementation,
  });
  const marketApi = overrides.marketApi || new MarketApi(client);
  const brokerApi = overrides.brokerApi || new BrokerApi(client);
  const tradingApi = overrides.tradingApi || new TradingApi(client);
  const systemApi = overrides.systemApi || new SystemApi(client);
  const backtestApi = overrides.backtestApi || new BacktestApi(client);
  const staticDataApi = overrides.staticDataApi || new StaticDataApi(client);
  const apiHandler = overrides.apiHandler || new ApiHandler({
    client, marketApi, brokerApi, tradingApi, systemApi, backtestApi, staticDataApi,
  });
  const viewModels = {
    market: new MarketViewModel({ apiHandler }),
    broker: new BrokerViewModel({ apiHandler }),
    trading: new TradingViewModel({ apiHandler }),
    system: new SystemViewModel({ apiHandler }),
    backtest: new BacktestViewModel({ apiHandler }),
    staticData: new StaticDataViewModel({ apiHandler }),
  };
  return { client, marketApi, brokerApi, tradingApi, systemApi, backtestApi, staticDataApi, apiHandler, viewModels, environment };
}
