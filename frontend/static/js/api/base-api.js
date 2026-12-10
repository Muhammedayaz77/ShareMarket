export class BaseApi {
  constructor(client) {
    if (!client) throw new TypeError("ApiClient dependency is required.");
    this.client = client;
  }

  request(path, options = {}) {
    return this.client.request(path, options);
  }
}
