import { BaseViewModel } from "./base-viewmodel.js";

export class BrokerViewModel extends BaseViewModel {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/broker/")) throw new Error("BrokerViewModel accepts broker endpoints only.");
    return super.request(path, options);
  }
}
