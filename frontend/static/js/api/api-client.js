export class ApiClient {
  constructor({ baseUrl = "", fetchImplementation = globalThis.fetch } = {}) {
    if (typeof fetchImplementation !== "function") throw new TypeError("A fetch implementation must be injected.");
    this.baseUrl = baseUrl;
    this.fetchImplementation = fetchImplementation;
  }

  request(path, options = {}) {
    const url = path.startsWith("http") ? path : this.baseUrl + path;
    return this.fetchImplementation(url, {
      ...options,
      headers: { Accept: "application/json", ...(options.headers || {}) },
    });
  }
}
