/** Runtime routing for the local app, GitHub Pages preview and live production site. */
const GITHUB_PAGES_HOST = "muhammedayaz77.github.io";
const PRODUCTION_HOST = "sharemarket.hindtechgroup.co.in";
const PRODUCTION_API_ORIGIN = "https://sharemarket.hindtechgroup.co.in";

export function resolveEnvironment(hostname = globalThis.location?.hostname || "localhost") {
  const host = String(hostname || "").toLowerCase();

  if (host === GITHUB_PAGES_HOST) {
    return Object.freeze({
      mode: "github-preview",
      apiBaseUrl: PRODUCTION_API_ORIGIN,
      apiClientHeader: "github-preview",
      readOnly: true,
      label: "GITHUB PREVIEW · LIVE API · READ ONLY",
    });
  }

  if (host === "localhost" || host === "127.0.0.1" || host === "::1") {
    return Object.freeze({
      mode: "local",
      apiBaseUrl: "",
      apiClientHeader: "local",
      readOnly: false,
      label: "LOCAL · LOCAL FASTAPI",
    });
  }

  if (host === PRODUCTION_HOST) {
    return Object.freeze({
      mode: "production",
      apiBaseUrl: "",
      apiClientHeader: "production",
      readOnly: false,
      label: "PRODUCTION · LIVE",
    });
  }

  return Object.freeze({
    mode: "unknown",
    apiBaseUrl: "",
    apiClientHeader: "unknown",
    readOnly: true,
    label: "UNKNOWN HOST · READ ONLY",
  });
}

export const environment = resolveEnvironment();
