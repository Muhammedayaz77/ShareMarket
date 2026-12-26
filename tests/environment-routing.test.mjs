import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

async function importSource(relativePath) {
  const source = await readFile(new URL(relativePath, import.meta.url), "utf8");
  const encoded = Buffer.from(source, "utf8").toString("base64");
  return import(`data:text/javascript;base64,${encoded}`);
}

const { resolveEnvironment } = await importSource("../frontend/static/js/config/environment.js");
const { ApiClient } = await importSource("../frontend/static/js/api/api-client.js");

test("GitHub Pages uses the production API in read-only preview mode", () => {
  const result = resolveEnvironment("muhammedayaz77.github.io");
  assert.equal(result.mode, "github-preview");
  assert.equal(result.apiBaseUrl, "https://sharemarket.hindtechgroup.co.in");
  assert.equal(result.apiClientHeader, "github-preview");
  assert.equal(result.readOnly, true);
});

test("localhost continues to use the local FastAPI service", () => {
  const result = resolveEnvironment("127.0.0.1");
  assert.equal(result.mode, "local");
  assert.equal(result.apiBaseUrl, "");
  assert.equal(result.readOnly, false);
});

test("production frontend continues to use its same-origin API", () => {
  const result = resolveEnvironment("sharemarket.hindtechgroup.co.in");
  assert.equal(result.mode, "production");
  assert.equal(result.apiBaseUrl, "");
  assert.equal(result.readOnly, false);
});

test("ApiClient sends the environment marker and private access key to the configured API", async () => {
  const requests = [];
  const client = new ApiClient({
    baseUrl: "https://sharemarket.hindtechgroup.co.in/",
    clientEnvironment: "github-preview",
    fetchImplementation: async (url, options) => {
      requests.push({ url, options });
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    },
  });
  client.setAccessKey("test-only-key");
  await client.request("/api/v1/system/settings");
  assert.equal(requests[0].url, "https://sharemarket.hindtechgroup.co.in/api/v1/system/settings");
  assert.equal(requests[0].options.headers["X-ShareMarket-Access-Key"], "test-only-key");
  assert.equal(requests[0].options.headers["X-ShareMarket-Client-Environment"], "github-preview");
});
