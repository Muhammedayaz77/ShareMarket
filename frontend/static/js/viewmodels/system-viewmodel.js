import { BaseViewModel } from "./base-viewmodel.js";

export class SystemViewModel extends BaseViewModel {
  request(path, options = {}) {
    if (!path.startsWith("/api/v1/system/") && !path.startsWith("/api/v1/health")) {
      throw new Error("SystemViewModel accepts system endpoints only.");
    }
    return super.request(path, options);
  }
}
