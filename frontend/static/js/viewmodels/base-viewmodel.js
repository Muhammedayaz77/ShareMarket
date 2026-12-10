export class BaseViewModel {
  constructor({ apiHandler }) {
    if (!apiHandler) throw new TypeError("ApiHandler dependency is required.");
    this.apiHandler = apiHandler;
  }

  request(path, options = {}) {
    return this.apiHandler.fetch(path, options);
  }
}
