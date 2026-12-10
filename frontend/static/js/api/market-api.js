import { BaseApi } from "./base-api.js";

export class MarketApi extends BaseApi {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/market/")) throw new Error("MarketApi received a non-market endpoint.");
    return super.request(path, options);
  }
}
