export class ApiClient {
  constructor({ baseUrl = "", clientEnvironment = "local", fetchImplementation = globalThis.fetch?.bind(globalThis) } = {}) {
    if (typeof fetchImplementation !== "function") throw new TypeError("A fetch implementation must be injected.");
    const normalizedBaseUrl = String(baseUrl || "");
    this.baseUrl = normalizedBaseUrl.endsWith("/") ? normalizedBaseUrl.slice(0, -1) : normalizedBaseUrl;
    this.clientEnvironment = String(clientEnvironment || "unknown");
    this.fetchImplementation = fetchImplementation;
  }

  _csrfToken() {
    if (typeof document === "undefined") return "";
    const entry = document.cookie.split("; ").find((part) => part.startsWith("sharemarket_csrf="));
    return entry ? decodeURIComponent(entry.slice("sharemarket_csrf=".length)) : "";
  }

  request(path, options = {}) {
    const url = path.startsWith("http") ? path : this.baseUrl + path;
    const method = String(options.method || "GET").toUpperCase();
    const headers = {
      Accept: "application/json",
      "X-ShareMarket-Client-Environment": this.clientEnvironment,
      ...(options.headers || {}),
    };
    if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
      const csrf = this._csrfToken();
      if (csrf) headers["X-CSRF-Token"] = csrf;
    }
    return this.fetchImplementation(url, {
      ...options,
      method,
      headers,
      credentials: this.baseUrl ? "include" : "same-origin",
    });
  }
}
