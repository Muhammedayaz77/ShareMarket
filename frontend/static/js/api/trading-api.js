import { BaseApi } from "./base-api.js";

export class TradingApi extends BaseApi {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/trading/")) throw new Error("TradingApi received a non-trading endpoint.");
    return super.request(path, options);
  }
}
