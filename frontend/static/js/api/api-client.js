export class ApiClient {
  constructor({ baseUrl = "", fetchImplementation = globalThis.fetch } = {}) {
    if (typeof fetchImplementation !== "function") throw new TypeError("A fetch implementation must be injected.");
    this.baseUrl = baseUrl;
    this.fetchImplementation = fetchImplementation;
    this.accessKey = "";
  }
  setAccessKey(value) { this.accessKey = String(value || ""); }
  clearAccessKey() { this.accessKey = ""; }
  request(path, options = {}) {
    const url = path.startsWith("http") ? path : this.baseUrl + path;
    const headers = { Accept: "application/json", ...(options.headers || {}) };
    if (this.accessKey) headers["X-ShareMarket-Access-Key"] = this.accessKey;
    return this.fetchImplementation(url, { ...options, headers });
  }
}
