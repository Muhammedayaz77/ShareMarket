import { BaseApi } from "./base-api.js";

export class SystemApi extends BaseApi {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/system/") && !path.startsWith("/api/v1/health")) {
      throw new Error("SystemApi received a non-system endpoint.");
    }
    return super.request(path, options);
  }
}
