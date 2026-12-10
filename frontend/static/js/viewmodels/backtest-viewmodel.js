import { BaseViewModel } from "./base-viewmodel.js";

export class BacktestViewModel extends BaseViewModel {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/backtest/")) throw new Error("BacktestViewModel accepts backtest endpoints only.");
    return super.request(path, options);
  }
}
