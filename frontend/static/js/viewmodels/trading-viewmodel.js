import { BaseViewModel } from "./base-viewmodel.js";

export class TradingViewModel extends BaseViewModel {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/trading/")) throw new Error("TradingViewModel accepts trading endpoints only.");
    return super.request(path, options);
  }
}
