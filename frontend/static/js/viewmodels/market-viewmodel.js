import { BaseViewModel } from "./base-viewmodel.js";

export class MarketViewModel extends BaseViewModel {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/market/")) throw new Error("MarketViewModel accepts market endpoints only.");
    return super.request(path, options);
  }
}
