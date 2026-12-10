import { BaseApi } from "./base-api.js";

export class StaticDataApi extends BaseApi {
  request(path, options = {}) {
    if (!path.startsWith("/static/")) throw new Error("StaticDataApi received a non-static endpoint.");
    return super.request(path, options);
  }
}
