import { BaseApi } from "./base-api.js";

export class BrokerApi extends BaseApi {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/broker/")) throw new Error("BrokerApi received a non-broker endpoint.");
    return super.request(path, options);
  }
}
