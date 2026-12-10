import { BaseViewModel } from "./base-viewmodel.js";

export class StaticDataViewModel extends BaseViewModel {
  request(path, options = {}) {
    if (!path.startsWith("/static/")) throw new Error("StaticDataViewModel accepts static data paths only.");
    return super.request(path, options);
  }
}
