export class ApiClient {
  constructor({ baseUrl = "", clientEnvironment = "local", fetchImplementation = globalThis.fetch?.bind(globalThis) } = {}) {
    if (typeof fetchImplementation !== "function") throw new TypeError("A fetch implementation must be injected.");
    const normalizedBaseUrl = String(baseUrl || "");
    this.baseUrl = normalizedBaseUrl.endsWith("/") ? normalizedBaseUrl.slice(0, -1) : normalizedBaseUrl;
    this.clientEnvironment = String(clientEnvironment || "unknown");
    this.fetchImplementation = fetchImplementation;
    this.accessKey = "";
    this.pendingRequests = [];
  }
  setAccessKey(value) {
    this.accessKey = String(value || "");
    if (this.accessKey) {
      const queued = this.pendingRequests.splice(0);
      queued.forEach(({ path, options, resolve, reject }) => this._send(path, options).then(resolve, reject));
    }
  }
  clearAccessKey() { this.accessKey = ""; }
  cancelPendingRequests(message = "Application access was cancelled.") {
    const queued = this.pendingRequests.splice(0);
    queued.forEach(({ reject }) => reject(new Error(message)));
  }
  verifyAccessKey(value) {
    const url = this.baseUrl + "/api/v1/system/settings";
    return this.fetchImplementation(url, {
      method: "GET",
      headers: {
        Accept: "application/json",
        "X-ShareMarket-Access-Key": String(value || ""),
        "X-ShareMarket-Client-Environment": this.clientEnvironment,
      },
    });
  }
  request(path, options = {}) {
    if (path.startsWith("/api/") && !this.accessKey) {
      return new Promise((resolve, reject) => this.pendingRequests.push({ path, options, resolve, reject }));
    }
    return this._send(path, options);
  }
  _send(path, options) {
    const url = path.startsWith("http") ? path : this.baseUrl + path;
    const headers = {
      Accept: "application/json",
      "X-ShareMarket-Client-Environment": this.clientEnvironment,
      ...(options.headers || {}),
    };
    if (this.accessKey) headers["X-ShareMarket-Access-Key"] = this.accessKey;
    return this.fetchImplementation(url, { ...options, headers });
  }
}
