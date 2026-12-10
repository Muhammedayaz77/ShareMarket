import { BaseApi } from "./base-api.js";

export class BacktestApi extends BaseApi {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/backtest/")) throw new Error("BacktestApi received a non-backtest endpoint.");
    return super.request(path, options);
  }
}
