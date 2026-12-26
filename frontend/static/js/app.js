import { initializePriceChart } from "./services/chart.js";
import { createAppDependencies } from "./dependencies.js";

// Dependency composition root: inject the central API facade into UI workflows.
const { client, viewModels, environment } = createAppDependencies();

document.documentElement.dataset.environment = environment.mode;
const environmentBadge = document.querySelector("#deployment-environment");
if (environmentBadge) {
  environmentBadge.textContent = environment.label;
  environmentBadge.title = environment.mode === "github-preview"
    ? "GitHub Pages uses the live production API in read-only mode."
    : environment.label;
}
const environmentAccountLabel = document.querySelector("#deployment-environment-label");
if (environmentAccountLabel) environmentAccountLabel.textContent = environment.label;
if (environment.mode === "github-preview") {
  const notice = document.querySelector("#environment-notice");
  if (notice) {
    notice.hidden = false;
    notice.textContent = "GitHub preview · Connected to the live production API for reading data. Write actions and broker session controls are blocked to protect production.";
  }
}

/* Persist the user's Medical Green light/dark theme preference. */
const themeToggle = document.querySelector("#theme-toggle");
const themeMeta = document.querySelector('meta[name="theme-color"]');
const savedTheme = window.localStorage.getItem("sharemarket-theme");
const initialTheme = savedTheme === "dark" ? "dark" : "light";

function applyTheme(theme) {
  const isDark = theme === "dark";
  document.documentElement.dataset.theme = isDark ? "dark" : "light";
  if (themeToggle) {
    themeToggle.textContent = isDark ? "☀️" : "🌙";
    themeToggle.setAttribute("aria-pressed", String(isDark));
    themeToggle.setAttribute("aria-label", isDark ? "Switch to light mode" : "Switch to dark mode");
    themeToggle.title = isDark ? "Switch to light mode" : "Switch to dark mode";
  }
  if (themeMeta) themeMeta.setAttribute("content", isDark ? "#0b1220" : "#F3F8F4");
  const themeModeLabel = document.querySelector("#settings-theme-mode");
  if (themeModeLabel) themeModeLabel.textContent = isDark ? "Dark" : "Light";
}

applyTheme(initialTheme);
themeToggle?.addEventListener("click", () => {
  const nextTheme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  window.localStorage.setItem("sharemarket-theme", nextTheme);
  applyTheme(nextTheme);
});

const sessionDate = document.querySelector("#session-date");
const backendStatus = document.querySelector("#backend-status");
const brokerStatus = document.querySelector("#broker-status");
const connectButtons = [
  document.querySelector("#connect-broker"),
  document.querySelector("#broker-connect-secondary"),
  document.querySelector("#bottom-connect-broker"),
].filter(Boolean);
const scanButton = document.querySelector("#scan-market");

if (sessionDate) {
  sessionDate.textContent = new Intl.DateTimeFormat("en-IN", {
    weekday: "short",
    day: "2-digit",
    month: "short",
    year: "numeric",
    timeZone: "Asia/Kolkata",
  }).format(new Date());
}

// The dashboard talks only to its same-origin FastAPI backend. SmartAPI
// credentials and session tokens remain server-side; the browser never sees them.
const marketDataStatus = document.querySelector("#market-data-status");
const marketFeedStatus = document.querySelector("#market-feed-status");
const websocketStatus = document.querySelector("#websocket-status");

function setBrokerUi({ backend, connected, feed, websocket }) {
  if (backendStatus) backendStatus.textContent = backend;
  if (brokerStatus) brokerStatus.textContent = connected ? "Session verified" : "Not connected";
  if (marketDataStatus) marketDataStatus.lastChild.textContent = connected ? (websocket === "Streaming" ? " LIVE FEED CONNECTED" : " BROKER SESSION READY · FEED STARTING") : " MARKET DATA NOT CONNECTED";
  if (marketFeedStatus) marketFeedStatus.textContent = feed || "Not started";
  if (websocketStatus) websocketStatus.textContent = websocket || "Disconnected";
}

let angelSessionConnected = false;
let liveFeedTimer = null;
let liveTokenSymbols = new Map();

async function refreshBrokerStatus() {
  try {
    const response = await viewModels.broker.request("/api/v1/broker/angelone/status", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error("Backend unavailable");
    const status = await response.json();
    angelSessionConnected = Boolean(status.connected);
    setBrokerUi({
      backend: status.configured ? "Backend online · credentials configured" : "Backend online · credentials missing",
      connected: Boolean(status.connected),
      feed: status.connected ? "Session ready; feed pending" : "Unavailable",
      websocket: status.stream_connected ? "Streaming" : (status.streaming ? "Connecting" : "Disconnected"),
    });
  } catch {
    setBrokerUi({ backend: "Backend not available on this website", connected: false, feed: "Unavailable", websocket: "Disconnected" });
  }
}

function ensureAngelPinDialog() {
  let dialog = document.getElementById("angel-pin-dialog");
  if (dialog) return dialog;
  const style = document.createElement("style");
  style.textContent = ".angel-pin-backdrop[hidden],.angel-settings-backdrop[hidden]{display:none!important}.angel-pin-backdrop,.angel-settings-backdrop{position:fixed;inset:0;z-index:9999;background:rgba(2,8,18,.78);display:grid;place-items:center;padding:20px}.angel-pin-card,.angel-settings-card{width:min(440px,100%);box-sizing:border-box;background:var(--surface,#111d2c);color:var(--text,#f4f7fb);border:1px solid var(--border,#26364a);border-radius:18px;padding:26px;box-shadow:0 24px 80px #0008}.angel-pin-card h2,.angel-settings-card h2{margin:0 0 8px}.angel-pin-card p,.angel-settings-card p{color:var(--muted,#94a3b8);line-height:1.5}.angel-pin-card label,.angel-settings-card label{display:block;margin:14px 0 6px;color:var(--text,#cbd5e1);font-size:13px;font-weight:600}.angel-pin-card input,.angel-settings-card input{width:100%;box-sizing:border-box;padding:13px;border-radius:10px;background:var(--surface-2,#0b1522);color:var(--text,#fff);border:1px solid var(--border,#334155);font-size:15px}.angel-pin-card #angel-pin-input{font-size:22px;letter-spacing:7px;text-align:center}.angel-pin-actions{display:flex;gap:10px;justify-content:flex-end;margin-top:20px;flex-wrap:wrap}.angel-pin-actions button{padding:11px 16px;border:1px solid var(--border,#334155);border-radius:9px;cursor:pointer;font-weight:700}#angel-api-settings-update{background:#159a73;color:white;border-color:#159a73}#angel-api-ip-copy{margin-top:8px;background:transparent;color:var(--text,#f4f7fb)}#angel-pin-submit{background:#159a73;color:white;border-color:#159a73;min-width:125px}#angel-pin-submit:disabled{opacity:.55;cursor:not-allowed}#angel-pin-cancel,#angel-api-settings-open,#angel-api-settings-close{background:transparent;color:var(--text,#f4f7fb)}.angel-pin-error{color:#ff9292!important;min-height:22px;margin:10px 0 0}.angel-settings-note{font-size:12px}.angel-config-status{font-size:12px;color:#159a73;margin-top:5px}.angel-pin-backdrop,.angel-settings-backdrop{display:flex;align-items:flex-start;justify-content:center;overflow-y:auto;overscroll-behavior:contain;padding:max(12px,env(safe-area-inset-top)) 12px max(12px,env(safe-area-inset-bottom))}.angel-pin-card,.angel-settings-card{margin:auto 0;max-height:calc(100vh - 24px);max-height:calc(100dvh - 24px);overflow-y:auto;padding:clamp(16px,4vw,26px)}.angel-pin-actions{flex-wrap:wrap}.angel-pin-actions button{min-height:44px;flex:1 1 105px}@media(max-width:420px){.angel-pin-card,.angel-settings-card{border-radius:14px}.angel-pin-actions{gap:8px}.angel-pin-actions button{flex:1 1 100px}}";
  document.head.append(style);
  dialog = document.createElement("div");
  dialog.id = "angel-pin-dialog";
  dialog.className = "angel-pin-backdrop";
  dialog.hidden = true;
  dialog.innerHTML = '<section class="angel-pin-card" role="dialog" aria-modal="true" aria-labelledby="angel-pin-title"><h2 id="angel-pin-title">Connect Angel One</h2><p>Enter your Angel One MPIN to start a secure login session.</p><form id="angel-pin-form" autocomplete="off"><label for="angel-pin-input">Angel One MPIN</label><input id="angel-pin-input" type="password" inputmode="numeric" pattern="[0-9]{4,6}" minlength="4" maxlength="6" autocomplete="off" required><p class="angel-pin-error" id="angel-pin-error" role="alert"></p><div class="angel-pin-actions"><button type="submit" id="angel-pin-submit">Submit</button><button type="button" id="angel-pin-cancel">Cancel</button></div></form><div class="angel-pin-actions"><button type="button" id="angel-pin-update-ip">Update</button></div><p class="angel-pin-ip">Server public IP: <strong id="angel-pin-public-ip">Not saved yet</strong></p><p class="angel-pin-error" id="angel-pin-ip-status" role="status"></p><div id="angel-session-actions" hidden><p>Angel One session connected.</p><div class="angel-pin-actions"><button type="button" id="angel-disconnect">Disconnect</button><button type="button" id="angel-pin-done">Done</button></div></div></section>';
  document.body.append(dialog);
  const input = dialog.querySelector("#angel-pin-input");
  const form = dialog.querySelector("#angel-pin-form");
  const error = dialog.querySelector("#angel-pin-error");
  const submit = dialog.querySelector("#angel-pin-submit");
  const actions = dialog.querySelector("#angel-session-actions");
  let cooldownTimer = null;
  let cooldownRemaining = 0;
  function close() {
    if (cooldownTimer) window.clearInterval(cooldownTimer);
    cooldownTimer = null;
    cooldownRemaining = 0;
    submit.disabled = false;
    submit.textContent = "Submit";
    input.value = "";
    error.textContent = "";
    dialog.hidden = true;
  }
  function startCooldown() {
    if (cooldownTimer) window.clearInterval(cooldownTimer);
    cooldownRemaining = 30;
    submit.disabled = true;
    submit.textContent = "Wait 30s";
    cooldownTimer = window.setInterval(() => {
      cooldownRemaining -= 1;
      if (cooldownRemaining > 0) { submit.textContent = "Wait " + cooldownRemaining + "s"; return; }
      window.clearInterval(cooldownTimer);
      cooldownTimer = null;
      cooldownRemaining = 0;
      submit.disabled = false;
      submit.textContent = "Submit";
    }, 1000);
  }
  async function openApiSettings() {
    if (!client.accessKey) {
      const unlocked = await requestApplicationAccess();
      if (!unlocked) return;
    }
    let panel = document.getElementById("angel-api-settings-dialog");
    if (!panel) {
      panel = document.createElement("div");
      panel.id = "angel-api-settings-dialog";
      panel.className = "angel-settings-backdrop";
      panel.hidden = true;
      panel.innerHTML = '<section class="angel-settings-card" role="dialog" aria-modal="true" aria-labelledby="angel-api-settings-title"><h2 id="angel-api-settings-title">Angel One API Settings</h2><p>Update credentials securely. Values are encrypted on the backend and are never returned to this page.</p><form id="angel-api-settings-form" autocomplete="off"><label for="angel-api-key-status">Angel One API Key</label><input id="angel-api-key-status" type="password" autocomplete="new-password" required><label for="angel-client-code-status">Client Code</label><input id="angel-client-code-status" type="password" autocomplete="new-password" required><label for="angel-totp-status">TOTP Secret</label><input id="angel-totp-status" type="password" autocomplete="new-password" required><label for="angel-api-ip-status">Observed Server Public IP</label><input id="angel-api-ip-status" type="text" readonly value="Checking…"><button type="button" id="angel-api-ip-copy">Copy IP</button><p class="angel-settings-note">The observed egress IP may change and does not prove a static IP. If it changes, contact your hosting provider and update the registered IP through Angel One official process. This app cannot change Angel One whitelist.</p><p id="angel-api-settings-message" class="angel-config-status" role="status"></p><div class="angel-pin-actions"><button type="button" id="angel-api-settings-close">Cancel</button><button type="submit" id="angel-api-settings-update">Update</button></div></form></section>';
      document.body.append(panel);
      const settingsForm = panel.querySelector("#angel-api-settings-form");
      panel.querySelector("#angel-api-ip-copy").addEventListener("click", async () => {
        const ipValue = panel.querySelector("#angel-api-ip-status").value;
        try {
          if (!ipValue || ipValue.startsWith("Unable")) throw new Error("No server IP is available to copy.");
          await navigator.clipboard.writeText(ipValue);
          panel.querySelector("#angel-api-settings-message").textContent = "Server IP copied. Verify it with your hosting provider before Angel One registration.";
        } catch (copyError) {
          panel.querySelector("#angel-api-settings-message").textContent = copyError.message || "Could not copy server IP.";
        }
      });
      panel.querySelector("#angel-api-settings-close").addEventListener("click", () => { settingsForm.reset(); panel.hidden = true; });
      settingsForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const updateButton = panel.querySelector("#angel-api-settings-update");
        const settingsMessage = panel.querySelector("#angel-api-settings-message");
        updateButton.disabled = true;
        settingsMessage.textContent = "Encrypting and saving credentials…";
        try {
          const response = await viewModels.broker.request("/api/v1/broker/angelone/settings", {
            method: "PUT", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ api_key: panel.querySelector("#angel-api-key-status").value.trim(), client_code: panel.querySelector("#angel-client-code-status").value.trim(), totp_secret: panel.querySelector("#angel-totp-status").value.trim() })
          });
          const data = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(data.detail || "Credential update failed.");
          settingsForm.reset(); settingsMessage.textContent = data.message || "Credentials updated. Reconnect Angel One.";
          await refreshBrokerStatus();
        } catch (settingsError) { settingsMessage.textContent = settingsError.message || "Credential update failed."; }
        finally { updateButton.disabled = false; }
      });
    }
    panel.hidden = false;
    const message = panel.querySelector("#angel-api-settings-message");
    try {
      const [statusResponse, ipResponse] = await Promise.all([
        viewModels.broker.request("/api/v1/broker/angelone/settings", { headers: { Accept: "application/json" } }),
        viewModels.broker.request("/api/v1/broker/angelone/network-info", { headers: { Accept: "application/json" } })
      ]);
      const status = await statusResponse.json(); const ip = await ipResponse.json();
      if (!statusResponse.ok) throw new Error(status.detail || "Could not read broker configuration.");
      const fields = status.configured_fields || {};
      panel.querySelector("#angel-api-key-status").placeholder = fields.api_key ? "Configured — enter replacement API key" : "Enter API key";
      panel.querySelector("#angel-client-code-status").placeholder = fields.client_code ? "Configured — enter replacement client code" : "Enter client code";
      panel.querySelector("#angel-totp-status").placeholder = fields.totp_secret ? "Configured — enter replacement TOTP secret" : "Enter TOTP secret";
      panel.querySelector("#angel-api-ip-status").value = ip.public_ip || "Unable to detect server public IP";
      message.textContent = status.storage_ready ? (status.configured ? "Credentials are configured. Enter all three values to replace them." : "Credential storage ready. Enter all three credentials.") : "Configure ANGEL_CREDENTIALS_ENCRYPTION_KEY in the backend environment before using Update.";
    } catch (settingsError) { message.textContent = settingsError.message || "Settings could not be loaded."; }
  }
  dialog.querySelector("#angel-pin-cancel").addEventListener("click", close);
  dialog.querySelector("#angel-pin-done").addEventListener("click", close);
  async function refreshSavedServerIp() {
    const ipLabel = dialog.querySelector("#angel-pin-public-ip");
    const statusLabel = dialog.querySelector("#angel-pin-ip-status");
    try {
      const response = await viewModels.broker.request("/api/v1/broker/angelone/network-info", { headers: { Accept: "application/json" } });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Could not load saved server IP.");
      if (ipLabel) ipLabel.textContent = data.public_ip || "Not saved yet — click Update";
      if (statusLabel) statusLabel.textContent = data.updated_at ? "Last saved: " + new Date(data.updated_at).toLocaleString("en-IN") : "No IP has been saved yet.";
    } catch (error) {
      if (ipLabel) ipLabel.textContent = "Unavailable";
      if (statusLabel) statusLabel.textContent = error.message || "Could not load saved server IP.";
    }
  }
  async function updateServerIp() {
    const updateButton = dialog.querySelector("#angel-pin-update-ip");
    const ipLabel = dialog.querySelector("#angel-pin-public-ip");
    const statusLabel = dialog.querySelector("#angel-pin-ip-status");
    if (environment.readOnly) {
      if (statusLabel) statusLabel.textContent = "GitHub preview is read-only. Use the production website to save the server IP.";
      return;
    }
    updateButton.disabled = true;
    updateButton.textContent = "Updating…";
    if (statusLabel) statusLabel.textContent = "Fetching current server public IP…";
    try {
      const response = await viewModels.broker.request("/api/v1/broker/angelone/network-info/refresh", { method: "POST" });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Server IP update failed.");
      if (ipLabel) ipLabel.textContent = data.public_ip || "Unavailable";
      if (statusLabel) statusLabel.textContent = data.message || "Server IP saved.";
    } catch (error) {
      const failureMessage = error.message || "Server IP update failed.";
      await refreshSavedServerIp();
      if (statusLabel) statusLabel.textContent = failureMessage + " Previous saved IP was kept.";
    } finally {
      updateButton.disabled = false;
      updateButton.textContent = "Update";
    }
  }
  dialog.querySelector("#angel-pin-update-ip").addEventListener("click", updateServerIp);
  dialog._openApiSettings = openApiSettings;
  dialog._show = function () {
    dialog.hidden = false;
    form.hidden = angelSessionConnected;
    actions.hidden = !angelSessionConnected;
    input.value = "";
    error.textContent = "";
    if (!cooldownRemaining) { submit.disabled = false; submit.textContent = "Submit"; }
    refreshSavedServerIp();
    if (!angelSessionConnected) input.focus();
  };
  dialog.querySelector("#angel-disconnect").addEventListener("click", async function () {
    try {
      if (liveFeedTimer) { window.clearInterval(liveFeedTimer); liveFeedTimer = null; }
      const response = await viewModels.broker.request("/api/v1/broker/angelone/disconnect", { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Disconnect failed");
      angelSessionConnected = false;
      await refreshBrokerStatus();
      close();
      window.alert("Angel One disconnected.");
    } catch (disconnectError) { error.textContent = disconnectError.message || "Disconnect failed."; }
  });
  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    if (cooldownRemaining > 0) return;
    const pin = input.value;
    if (!/^[0-9]{4,6}$/.test(pin)) { error.textContent = "Enter a valid 4–6 digit MPIN."; return; }
    startCooldown();
    submit.textContent = "Verifying…";
    error.textContent = "";
    try {
      const response = await viewModels.broker.request("/api/v1/broker/angelone/connect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pin }) });
      const data = await response.json().catch(() => ({}));
      if (!response.ok || !data.connected) throw new Error(data.detail || "Angel One login failed. Check credentials, MPIN and TOTP clock.");
      angelSessionConnected = true;
      input.value = "";
      await refreshBrokerStatus();
      form.hidden = true;
      actions.hidden = false;
      try { await startAngelOneMarketFeed(); }
      catch (feedError) { error.textContent = "Login successful, but feed setup needs attention: " + (feedError.message || "unknown feed error"); }
    } catch (loginError) {
      input.value = "";
      error.textContent = loginError.message || "Connection failed.";
    }
  });
  return dialog;
}
async function connectToAngelOne(button) {
  try {
    // Production APIs require the private ShareMarket access key before Angel One MPIN.
    // The previous flow never invoked this existing access-key dialog, leaving API calls queued.
    if (!client.accessKey) {
      const unlocked = await requestApplicationAccess();
      if (!unlocked) throw new Error("ShareMarket access was cancelled.");
    }
    await refreshBrokerStatus();
    const dialog = ensureAngelPinDialog();
    dialog._show();
  } catch (error) {
    window.alert(error.message || "Could not unlock the ShareMarket API.");
  }
}
connectButtons.forEach((button) => {
  button.addEventListener("click", () => connectToAngelOne(button));
});
document.getElementById("open-angel-api-settings")?.addEventListener("click", () => ensureAngelPinDialog()._openApiSettings());
function requestApplicationAccess() {
  if (client.accessKey) return Promise.resolve(true);

  let overlay = document.getElementById("sharemarket-access-dialog");
  if (overlay?._accessPromise) return overlay._accessPromise;

  let resolveAccess;
  const accessPromise = new Promise((resolve) => { resolveAccess = resolve; });
  overlay = document.createElement("div");
  overlay.id = "sharemarket-access-dialog";
  overlay.style.cssText = "position:fixed;inset:0;z-index:10000;background:rgba(2,8,18,.88);display:flex;align-items:flex-start;justify-content:center;overflow-y:auto;overscroll-behavior:contain;padding:max(12px,env(safe-area-inset-top)) 12px max(12px,env(safe-area-inset-bottom))";
  overlay._accessPromise = accessPromise;
  overlay.innerHTML = '<section style="width:min(420px,100%);max-height:calc(100vh - 24px);max-height:calc(100dvh - 24px);overflow-y:auto;box-sizing:border-box;margin:auto 0;background:#111d2c;color:#f4f7fb;border:1px solid #26364a;border-radius:18px;padding:clamp(16px,4vw,26px)"><h2>ShareMarket private access</h2><p style="color:#94a3b8;line-height:1.5">Enter your private application access key. This is different from your Angel One API Key, Client Code, TOTP secret and trading PIN. Get it from the backend SHAREMARKET_ACCESS_KEY setting. The key stays in this page memory and is not saved in browser storage.</p><form id="sharemarket-access-form"><label for="sharemarket-access-input">Application access key</label><input id="sharemarket-access-input" type="password" autocomplete="off" required style="width:100%;box-sizing:border-box;padding:13px;margin:12px 0;border-radius:10px;background:#0b1522;color:white;border:1px solid #334155"><p id="sharemarket-access-error" role="alert" style="color:#ff9292;min-height:22px"></p><div style="display:flex;gap:10px;flex-wrap:wrap"><button id="sharemarket-access-cancel" type="button" style="min-height:44px;flex:1;padding:12px 16px;border:1px solid #334155;border-radius:9px;background:transparent;color:white;cursor:pointer">Cancel</button><button id="sharemarket-access-submit" type="submit" style="min-height:44px;flex:1;padding:12px 16px;border:0;border-radius:9px;cursor:pointer">Submit / Unlock</button></div></form></section>';
  document.body.append(overlay);
  const form = overlay.querySelector("#sharemarket-access-form");
  const input = overlay.querySelector("#sharemarket-access-input");
  const error = overlay.querySelector("#sharemarket-access-error");
  const submit = overlay.querySelector("#sharemarket-access-submit");
  const cancel = overlay.querySelector("#sharemarket-access-cancel");
  cancel.addEventListener("click", () => {
    client.clearAccessKey();
    client.cancelPendingRequests("Private application access was cancelled.");
    input.value = "";
    overlay.remove();
    overlay._accessPromise = null;
    resolveAccess(false);
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const key = input.value;
    if (!key) return;
    submit.disabled = true;
    error.textContent = "Verifying…";
    try {
      const response = await client.verifyAccessKey(key);
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Access verification failed.");
      }
      client.setAccessKey(key);
      input.value = "";
      overlay.remove();
      await refreshBrokerStatus();
      resolveAccess(true);
    } catch (err) {
      client.clearAccessKey();
      input.value = "";
      error.textContent = err.message || "Invalid access key.";
    } finally {
      if (overlay.isConnected) submit.disabled = false;
    }
  });
  input.focus();
  return accessPromise;
}
// Default dashboard is viewable without logging into Angel One or entering the private app key.
// Protected API calls remain guarded by the backend and require the app access key when configured.
window.addEventListener('pagehide', () => { if (angelSessionConnected) { client.request('/api/v1/broker/angelone/disconnect', {method:'POST', keepalive:true}).catch(() => {}); client.clearAccessKey(); } });

async function startAngelOneMarketFeed(){
 const message=document.getElementById('live-feed-message'),badge=document.getElementById('live-feed-badge');
 try{
  if(message)message.textContent='Syncing official Angel One NSE instrument master…';
  const sr=await viewModels.market.request('/api/v1/market/instruments/sync',{method:'POST'});const sd=await sr.json();if(!sr.ok)throw new Error(sd.detail||'Instrument sync failed.');
  const ir=await viewModels.market.request('/api/v1/market/instruments?limit=500');const id=await ir.json();if(!ir.ok||!id.items?.length)throw new Error('No NSE equity instruments available after sync.');
  liveTokenSymbols=new Map(id.items.map(x=>[String(x.token),x.symbol]));
  const tokens=id.items.map(x=>String(x.token)).filter(Boolean);
  liveTokenSymbols.set("99926000","NIFTY 50");liveTokenSymbols.set("99919000","SENSEX");
  if(message)message.textContent='Starting SmartWebSocketV2 for '+tokens.length+' NSE equities…';
  const wr=await viewModels.broker.request('/api/v1/broker/angelone/stream/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mode:2,token_list:[{exchangeType:1,tokens:[...tokens,"99926000"]},{exchangeType:3,tokens:["99919000"]}]})});
  const wd=await wr.json();if(!wr.ok)throw new Error(wd.detail||'WebSocket start failed.');
  if(badge)badge.textContent='CONNECTING';
  const startControl=document.getElementById('start-live-feed');const stopControl=document.getElementById('stop-live-feed');if(startControl)startControl.disabled=true;if(stopControl)stopControl.disabled=false;
  if(liveFeedTimer)clearInterval(liveFeedTimer);await refreshLiveTicks();liveFeedTimer=setInterval(refreshLiveTicks,2000);
  await loadChartInstruments();await loadPaperSymbols();await refreshIndexQuotes();
 }catch(e){if(message)message.textContent=e.message||'Market feed start failed.';if(badge)badge.textContent='FEED ERROR';throw e;}
}
async function refreshLiveTicks(){
 if(!angelSessionConnected)return;const body=document.getElementById('live-ticks'),message=document.getElementById('live-feed-message'),badge=document.getElementById('live-feed-badge');
 try{
  const pair=await Promise.all([viewModels.broker.request('/api/v1/broker/angelone/stream/ticks'),viewModels.broker.request('/api/v1/broker/angelone/status')]);
  const ticks=await pair[0].json(),status=await pair[1].json();if(!pair[0].ok)throw new Error(ticks.detail||'Tick request failed.');
  if(badge)badge.textContent=status.stream_state||'CONNECTING';setBrokerUi({backend:'Backend online · credentials configured',connected:true,feed:status.stream_connected?'Live feed connected':'Feed '+(status.stream_state||'connecting'),websocket:status.stream_connected?'Streaming':(status.streaming?'Connecting':'Disconnected')});
  if(message)message.textContent=status.last_tick_at?'Last tick '+new Date(status.last_tick_at).toLocaleString('en-IN')+' · '+(ticks.count||0)+' instruments':'WebSocket '+(status.stream_state||'CONNECTING')+' · Waiting for exchange ticks. Outside market hours, no new ticks may arrive.';
  if(!ticks.ticks?.length)return;body.replaceChildren();
  ticks.ticks.slice(0,100).forEach(t=>{const tr=document.createElement('tr'),token=String(t.token||''),raw=t.last_traded_price??t.ltp,price=raw==null?'—':'₹'+(Number(raw)/100).toFixed(2),stamp=t.exchange_timestamp?new Date(Number(t.exchange_timestamp)).toLocaleTimeString('en-IN'):'—';
   [((liveTokenSymbols.get(token)||'NSE EQUITY')+' / '+token),price,stamp,'Angel One SmartWebSocketV2'].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td);});body.append(tr);});
 }catch(e){if(message)message.textContent=e.message||'Tick refresh failed.';}
}
async function stopAngelOneMarketFeed(){
 if(liveFeedTimer){clearInterval(liveFeedTimer);liveFeedTimer=null;}
 const r=await viewModels.broker.request('/api/v1/broker/angelone/stream/stop',{method:'POST'}),d=await r.json();if(!r.ok)throw new Error(d.detail||'Feed stop failed.');
 document.getElementById('live-feed-badge').textContent='STOPPED';document.getElementById('live-feed-message').textContent='Feed stopped. Angel One login session remains connected.';
 document.getElementById('start-live-feed').disabled=false;document.getElementById('stop-live-feed').disabled=true;
}
document.getElementById('start-live-feed')?.addEventListener('click',()=>startAngelOneMarketFeed().catch(e=>window.alert(e.message)));
document.getElementById('stop-live-feed')?.addEventListener('click',()=>stopAngelOneMarketFeed().catch(e=>window.alert(e.message)));

async function runMarketScan() {
  if (!scanButton) return;
  scanButton.disabled = true;
  scanButton.textContent = "Scanning…";
  try {
    const response = await viewModels.market.request("/api/v1/market/scan", { method: "POST" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Market scan failed");
    const rows = [...(result.buy || []), ...(result.sell || [])];
    const tbody = document.getElementById("scanner-results");
    if (tbody) {
      tbody.replaceChildren();
      if (!rows.length) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 7;
        td.innerHTML = '<div class="table-empty"><span class="empty-symbol">⌕</span><strong>No confirmed opportunities</strong><p>Not enough fresh candles or no setup passed all confirmation rules.</p></div>';
        tr.append(td); tbody.append(tr);
      } else {
        rows.forEach((item) => {
          const tr = document.createElement("tr");
          const plan = item.trade_plan || {};
          const money = (value) => value == null ? "—" : "₹" + Number(value).toFixed(2);
          const values = [item.symbol || "—", money(item.close), item.direction, money(plan.entry), money(plan.stop_loss), money(plan.target_1) + " / " + money(plan.target_2), String(item.score) + "/100"];
          values.forEach((value, index) => {
            const td = document.createElement("td");
            td.textContent = value;
            if (index === 2) td.className = item.direction === "BUY" ? "signal-buy" : "signal-sell";
            if (index === 3 && plan.quantity) td.title = `Qty ${plan.quantity} · Capital ₹${plan.capital_required} · Max loss ₹${plan.maximum_estimated_loss} · R:R ${Number(plan.reward_risk).toFixed(2)}`;
            tr.append(td);
          });
          tbody.append(tr);
        });
      }
    }
    document.querySelectorAll(".scanner-tab").forEach((tab) => {
      const count = tab.querySelector("b");
      if (count) count.textContent = tab.dataset.filter === "buy" ? String(result.buy.length) : tab.dataset.filter === "sell" ? String(result.sell.length) : String(rows.length);
    });
    const stamp = document.getElementById("last-scan-time");
    if (stamp) stamp.textContent = "Last scan: " + new Date(result.data_timestamp).toLocaleTimeString("en-IN");
    window.alert(`Scan completed. ${result.buy.length} BUY and ${result.sell.length} SELL candidates passed the deterministic filters. No signals are forced.`);
  } catch (error) {
    window.alert(error.message || "Market scan unavailable. Confirm the backend and candle data.");
  } finally {
    scanButton.disabled = false;
    scanButton.innerHTML = '⌕ <span>SCAN MARKET</span>';
  }
}
scanButton?.addEventListener("click", runMarketScan);

document.querySelectorAll(".scanner-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".scanner-tab").forEach((item) => {
      item.classList.toggle("active", item === tab);
    });
  });
});

// Mobile sidebar controls remain available across every workspace page.
const mobileMenuToggle = document.querySelector("#mobile-menu-toggle");
const mobileBackdrop = document.querySelector("#mobile-nav-backdrop");
const sidebar = document.querySelector("#primary-sidebar");
function closeMobileMenu() {
  sidebar?.classList.remove("is-open");
  mobileBackdrop?.classList.remove("is-visible");
  mobileMenuToggle?.setAttribute("aria-expanded", "false");
}
mobileMenuToggle?.addEventListener("click", () => {
  const isOpen = sidebar?.classList.toggle("is-open") ?? false;
  mobileBackdrop?.classList.toggle("is-visible", isOpen);
  mobileMenuToggle?.setAttribute("aria-expanded", String(isOpen));
});
mobileBackdrop?.addEventListener("click", closeMobileMenu);
document.querySelectorAll(".nav-link").forEach((link) => link.addEventListener("click", closeMobileMenu));

// Fetch only non-secret, server-configured settings; never invent broker/account data.
async function loadApplicationSettings() {
  try {
    const response = await viewModels.system.request("/api/v1/system/settings", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error("Settings endpoint unavailable");
    const config = await response.json();
    const money = (value) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(value);
    const put = (id, value) => {
      const element = document.getElementById(id);
      if (element) element.textContent = value;
    };
    put("setting-initial-capital", money(config.initial_capital_inr));
    put("setting-max-capital", money(config.max_capital_inr));
    put("setting-risk-range", money(config.min_risk_per_trade_inr) + " – " + money(config.max_risk_per_trade_inr));
    put("setting-daily-loss", money(config.daily_loss_limit_inr));
    put("setting-max-positions", String(config.max_simultaneous_positions));
    put("setting-trading-mode", String(config.trading_mode).toUpperCase());
    put("settings-theme-mode", document.documentElement.dataset.theme === "dark" ? "Dark" : "Light");
    put("setting-market-data", "Awaiting verified broker feed");
  } catch {
    // Keep clearly identified safe defaults visible when running static preview.
  }
}
loadApplicationSettings();


const chart = initializePriceChart(document.getElementById("price-chart"));
const chartSymbolSelect = document.getElementById("chart-symbol");
const loadChartButton = document.getElementById("load-chart");
const chartEmptyState = document.getElementById("chart-empty-state");
const syncInstrumentsButton = document.getElementById("sync-instruments");
syncInstrumentsButton?.addEventListener("click", async () => {
  syncInstrumentsButton.disabled = true;
  syncInstrumentsButton.textContent = "Syncing…";
  try {
    const response = await viewModels.market.request("/api/v1/market/instruments/sync", { method: "POST" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Instrument master sync failed");
    await loadChartInstruments();
    await loadPaperSymbols();
    await loadBacktestSymbols();
    window.alert(`Angel One instrument master sync completed. NSE equity instruments updated: ${result.nse_equities_upserted}. Data timestamp: ${result.as_of}`);
  } catch (error) {
    window.alert(error.message || "Instrument sync failed. Confirm backend and internet access.");
  } finally {
    syncInstrumentsButton.disabled = false;
    syncInstrumentsButton.textContent = "Sync NSE instruments";
  }
});


async function loadChartInstruments() {
  if (!chartSymbolSelect) return;
  try {
    const response = await viewModels.market.request("/api/v1/market/instruments?limit=200");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Stored market instruments unavailable");
    chartSymbolSelect.replaceChildren(new Option("Select NSE equity", ""));
    (data.items || []).forEach((item) => {
      chartSymbolSelect.add(new Option(item.symbol, item.token));
    });
    // Historical test symbols are available before Angel One is connected.
    if (data.items?.length) {
      chartSymbolSelect.value = data.items[0].token;
      await loadSelectedChart();
    } else if (chartEmptyState) {
      chartEmptyState.hidden = false;
      chartEmptyState.textContent = "No instruments are available in the database yet.";
    }
  } catch (error) {
    if (chartEmptyState) {
      chartEmptyState.hidden = false;
      chartEmptyState.textContent = error.message || "Stored market instruments unavailable.";
    }
  }
}
async function loadSelectedChart() {
  if (!chart || !chartSymbolSelect?.value) return;
  const end = new Date();
  const start = new Date(end.getTime() - 35 * 24 * 60 * 60 * 1000);
  const params = new URLSearchParams({ exchange: "NSE", token: chartSymbolSelect.value, interval: "FIVE_MINUTE", start: start.toISOString(), end: end.toISOString() });
  try {
    const response = await viewModels.market.request("/api/v1/market/candles/indicators?" + params.toString());
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Chart candles unavailable");
    chart.setData(data.items || []);
    renderDetectedPatternResults(data.items || [], (data.data_type || "STORED CANDLES") + " · " + (data.providers || []).join(", ") + " · " + (data.count || 0) + " candles");
    const sourceLabel = document.getElementById("stored-data-status");
    if (sourceLabel) sourceLabel.textContent = data.count + " stored candles · Source: " + (data.providers || []).join(", ") + " · " + (data.data_type || "SOURCE LABELLED");
    if (data.items?.length) {
      chart.chart.timeScale().fitContent();
      if (chartEmptyState) chartEmptyState.hidden = true;
    } else if (chartEmptyState) {
      chartEmptyState.hidden = false;
      chartEmptyState.textContent = "No stored historical candles for this instrument and period.";
    }
  } catch (error) {
    if (chartEmptyState) { chartEmptyState.hidden = false; chartEmptyState.textContent = error.message; }
  }
}
loadChartInstruments();
loadChartButton?.addEventListener("click", loadSelectedChart);


// Paper-trading workflow: the risk API approves quantity before a simulated order.
const paperForm = document.getElementById("paper-order-form");
const paperSymbol = document.getElementById("paper-symbol");
const paperMessage = document.getElementById("paper-order-message");
const positionsList = document.getElementById("positions-list");
const journalList = document.getElementById("journal-list");

async function loadPaperSymbols() {
  if (!paperSymbol) return;
  try {
    const response = await viewModels.market.request("/api/v1/market/instruments?limit=2000");
    const data = await response.json();
    paperSymbol.replaceChildren(new Option("Select NSE equity", ""));
    (data.items || []).forEach((item) => paperSymbol.add(new Option(item.symbol, item.token)));
  } catch { /* instrument master not synchronized yet */ }
}
async function refreshPositions() {
  if (!positionsList) return;
  try {
    const response = await viewModels.trading.request("/api/v1/trading/positions");
    const data = await response.json();
    positionsList.replaceChildren();
    const open = (data.items || []).filter((item) => item.status === "OPEN");
    const countNode = document.getElementById("open-positions-count");
    if (countNode) countNode.textContent = String(open.length);
    if (!open.length) {
      positionsList.textContent = "No open paper positions.";
      return;
    }
    open.forEach((position) => {
      const card = document.createElement("div");
      card.className = "record-item";
      const title = document.createElement("strong");
      title.textContent = position.symbol + " · " + position.side + " · Qty " + position.quantity;
      const meta = document.createElement("span");
      meta.textContent = "Entry ₹" + Number(position.average_price).toFixed(2);
      const exit = document.createElement("input");
      exit.type = "number"; exit.min = "0.05"; exit.step = "0.05"; exit.placeholder = "Exit price";
      const close = document.createElement("button");
      close.type = "button"; close.className = "secondary-connect"; close.textContent = "Close paper position";
      close.addEventListener("click", async () => {
        if (!exit.value) { window.alert("Enter a simulated exit price first."); return; }
        const result = await viewModels.trading.request("/api/v1/trading/paper/positions/" + position.id + "/close", {
          method: "POST", headers: {"Content-Type":"application/json"},
          body: JSON.stringify({exit_price: exit.value, notes: "Closed from ShareMarket dashboard"}),
        });
        const body = await result.json();
        if (!result.ok) { window.alert(body.detail || "Could not close position."); return; }
        window.alert("Paper position closed. Net P&L after estimated charges: ₹" + body.net_pnl);
        await refreshPositions(); await refreshJournal();
      });
      card.append(title, meta, exit, close);
      positionsList.append(card);
    });
  } catch { positionsList.textContent = "Backend unavailable; positions cannot be loaded."; }
}
async function refreshJournal() {
  if (!journalList) return;
  try {
    const response = await viewModels.trading.request("/api/v1/trading/journal");
    const data = await response.json();
    journalList.replaceChildren();
    if (!data.items?.length) { journalList.textContent = "No closed paper trades yet."; return; }
    const today = new Date().toLocaleDateString("en-CA", {timeZone:"Asia/Kolkata"});
    const todayPnl = data.items.filter((trade) => trade.exit_time && new Date(trade.exit_time).toLocaleDateString("en-CA", {timeZone:"Asia/Kolkata"}) === today).reduce((sum, trade) => sum + Number(trade.net_pnl || 0), 0);
    const pnlNode = document.getElementById("day-pnl-value");
    if (pnlNode) pnlNode.textContent = (todayPnl >= 0 ? "+" : "−") + "₹" + Math.abs(todayPnl).toFixed(2);
    data.items.forEach((trade) => {
      const item = document.createElement("div");
      item.className = "record-item";
      const title = document.createElement("strong");
      title.textContent = trade.symbol + " · " + trade.side + " · Qty " + trade.quantity;
      const meta = document.createElement("span");
      meta.textContent = "Net P&L ₹" + Number(trade.net_pnl || 0).toFixed(2) + " · Estimated charges ₹" + Number(trade.charges || 0).toFixed(2);
      item.append(title, meta); journalList.append(item);
    });
  } catch { journalList.textContent = "Backend unavailable; journal cannot be loaded."; }
}
paperForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!paperSymbol?.value) { window.alert("Select a stock. Sync the NSE instrument master first."); return; }
  const selected = paperSymbol.selectedOptions[0];
  const payload = {
    direction: document.getElementById("paper-side").value,
    entry: document.getElementById("paper-price").value,
    stop_loss: document.getElementById("paper-stop").value,
    target: document.getElementById("paper-target").value,
    requested_risk: document.getElementById("paper-risk").value,
  };
  paperMessage.textContent = "Checking capital, quantity, reward/risk and estimated charges…";
  try {
    const planResponse = await viewModels.trading.request("/api/v1/trading/plan", {
      method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload),
    });
    const plan = await planResponse.json();
    if (!planResponse.ok) throw new Error(plan.detail || "Risk validation failed");
    const approved = window.confirm(
      `PAPER TRADE ONLY
${selected.text} ${payload.direction}
Quantity: ${plan.quantity}
Capital: ₹${plan.capital_required}
Maximum estimated loss: ₹${plan.maximum_estimated_loss}
Reward/Risk: ${Number(plan.reward_risk).toFixed(2)}

Place simulated paper trade?`
    );
    if (!approved) { paperMessage.textContent = "Paper order cancelled."; return; }
    const orderResponse = await viewModels.trading.request("/api/v1/trading/paper/orders", {
      method: "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify({
        symbol: selected.text, symbol_token: paperSymbol.value, side: payload.direction,
        quantity: plan.quantity, reference_price: payload.entry, stop_loss: payload.stop_loss,
        target: payload.target, requested_risk: payload.requested_risk,
        idempotency_key: crypto.randomUUID(),
      }),
    });
    const order = await orderResponse.json();
    if (!orderResponse.ok) throw new Error(order.detail || "Paper order failed");
    paperMessage.textContent = "Paper position opened. No live Angel One order was sent.";
    await refreshPositions();
  } catch (error) {
    paperMessage.textContent = error.message;
  }
});
loadPaperSymbols(); refreshPositions(); refreshJournal();


const fetchHistoryButton = document.getElementById("fetch-history");
fetchHistoryButton?.addEventListener("click", async () => {
  if (!chartSymbolSelect?.value) { window.alert("Select an NSE stock first."); return; }
  fetchHistoryButton.disabled = true;
  fetchHistoryButton.textContent = "Fetching…";
  const to = new Date();
  const from = new Date(to.getTime() - 5 * 24 * 60 * 60 * 1000);
  try {
    const response = await viewModels.broker.request("/api/v1/broker/angelone/market-data/candles", {
      method: "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify({
        exchange: "NSE", symboltoken: chartSymbolSelect.value, interval: "FIVE_MINUTE",
        fromdate: from.toISOString(), todate: to.toISOString(),
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Angel One historical request failed");
    await loadSelectedChart();
    window.alert(`Historical candle request completed. Stored rows: ${result.stored_candles ?? 0}. Source: Angel One SmartAPI.`);
  } catch (error) {
    window.alert(error.message || "Historical data could not be fetched.");
  } finally {
    fetchHistoryButton.disabled = false;
    fetchHistoryButton.textContent = "Fetch 5D Angel One history";
  }
});


const backtestSymbol = document.getElementById("backtest-symbol");
const backtestButton = document.getElementById("run-backtest");
const backtestResults = document.getElementById("backtest-results");
async function loadBacktestSymbols() {
  if (!backtestSymbol) return;
  try {
    const response = await viewModels.market.request("/api/v1/market/instruments?limit=2000");
    const data = await response.json();
    (data.items || []).forEach((item) => backtestSymbol.add(new Option(item.symbol, item.token)));
  } catch { /* instrument master unavailable */ }
}
backtestButton?.addEventListener("click", async () => {
  if (!backtestSymbol?.value) { window.alert("Select a stock first."); return; }
  const start = document.getElementById("backtest-start").value;
  const end = document.getElementById("backtest-end").value;
  if (!start || !end) { window.alert("Select the backtest date range."); return; }
  const params = new URLSearchParams({token:backtestSymbol.value,start:start+"T00:00:00",end:end+"T23:59:59"});
  backtestButton.disabled = true; backtestButton.textContent = "RUNNING…";
  try {
    const response = await viewModels.backtest.request("/api/v1/backtest/run-stored?" + params.toString(), {method:"POST"});
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Backtest failed");
    backtestResults.textContent = "";
    const summary = document.createElement("div"); summary.className = "record-item";
    const title = document.createElement("strong"); title.textContent = "Net P&L: ₹" + Number(result.net_pnl).toFixed(2);
    const detail = document.createElement("span"); detail.textContent = result.closed_trade_count + " closed trades · Win rate " + Number(result.win_rate_percent).toFixed(1) + "% · Profit factor " + result.profit_factor + " · Max DD " + Number(result.maximum_drawdown_percent).toFixed(2) + "% · Charges/slippage ₹" + Number(result.estimated_charges_and_slippage).toFixed(2) + " · " + result.candles_used + " candles · " + result.source;
    summary.append(title, detail); backtestResults.append(summary);
    (result.trades || []).forEach((trade) => {
      const item = document.createElement("div"); item.className = "record-item";
      const name = document.createElement("strong"); name.textContent = trade.side + " · Qty " + trade.quantity;
      const pnl = document.createElement("span"); pnl.textContent = "Net ₹" + Number(trade.net_pnl).toFixed(2) + " · Charges ₹" + Number(trade.charges).toFixed(2);
      item.append(name, pnl); backtestResults.append(item);
    });
  } catch (error) { backtestResults.textContent = error.message; }
  finally { backtestButton.disabled = false; backtestButton.textContent = "RUN BACKTEST"; }
});
loadBacktestSymbols();


const ordersList = document.getElementById("orders-list");
async function refreshOrders() {
  if (!ordersList) return;
  try {
    const response = await viewModels.trading.request("/api/v1/trading/orders");
    const data = await response.json();
    ordersList.replaceChildren();
    if (!data.items?.length) { ordersList.textContent = "No orders recorded yet."; return; }
    data.items.slice(0, 10).forEach((order) => {
      const item = document.createElement("div"); item.className = "record-item";
      const title = document.createElement("strong");
      title.textContent = order.symbol + " · " + order.side + " · " + order.status;
      const meta = document.createElement("span");
      meta.textContent = "Qty " + order.quantity + " · " + order.mode + " · " + new Date(order.created_at).toLocaleString("en-IN");
      item.append(title, meta); ordersList.append(item);
    });
  } catch { ordersList.textContent = "Backend unavailable; order history cannot be loaded."; }
}
refreshOrders();
const originalRefreshPositions = refreshPositions;
refreshPositions = async function() {
  await originalRefreshPositions();
  await refreshOrders();
};




function renderPatternLibrary() {
 const list=document.getElementById("pattern-library-list");
 const search=document.getElementById("pattern-library-search");
 const filter=document.getElementById("pattern-library-filter");
 if(!list)return;
 const query=(search?.value||"").trim().toLowerCase();
 const mode=filter?.value||"ALL";
 const matches=PATTERN_CATALOG.filter(item=>{
  const text=[item.name,item.type,item.context,item.detail,item.confirm,item.bias].join(" ").toLowerCase();
  const categoryMatch=mode==="ALL"||item.bias===mode||item.type.toLowerCase().includes(mode.toLowerCase());
  return categoryMatch&&text.includes(query);
 });
 list.replaceChildren();
 const count=document.getElementById("pattern-library-count");
 if(count)count.textContent=matches.length+" / "+PATTERN_CATALOG.length+" patterns";
 if(!matches.length){const empty=document.createElement("p");empty.className="compact-empty";empty.textContent="No matching pattern. Try another name or filter.";list.append(empty);return;}
 for(const item of matches){
  const card=document.createElement("article");card.className="pattern-reference-card";
  const head=document.createElement("div");head.className="pattern-reference-heading";
  const name=document.createElement("strong");name.textContent=item.name;
  const bias=document.createElement("span");bias.className="pattern-bias "+item.bias.toLowerCase();bias.textContent=item.bias;
  head.append(name,bias);
  const meta=document.createElement("small");meta.textContent=item.type+" · "+item.candles+" candle"+(item.candles===1?"":"s")+" · "+item.strength;
  const context=document.createElement("p");context.textContent="Context: "+item.context;
  const detail=document.createElement("p");detail.textContent=item.detail;
  const confirm=document.createElement("p");confirm.className="pattern-confirm";confirm.textContent="Confirmation: "+item.confirm;
  card.append(head,meta,context,detail,confirm);list.append(card);
 }
}
document.getElementById("pattern-library-search")?.addEventListener("input",renderPatternLibrary);
document.getElementById("pattern-library-filter")?.addEventListener("change",renderPatternLibrary);
renderPatternLibrary();

// Clearly labelled local fixtures let the UI be exercised without broker credentials.
import { detectCandlestickPatterns, PATTERN_CATALOG } from "./services/candlestick-patterns.js";

function renderDetectedPatternResults(candles, sourceDescription) {
 const patternList=document.getElementById("pattern-list");
 const source=document.getElementById("pattern-source");
 if(!patternList)return;
 const patterns=detectCandlestickPatterns(candles||[]);
 patternList.replaceChildren();
 if(!patterns.length){
  const empty=document.createElement("p");empty.className="compact-empty";
  empty.textContent="No recognised formations in the loaded candles. This does not mean the market has no setup.";
  patternList.append(empty);
 } else {
  patterns.slice().reverse().slice(0,80).forEach(pattern=>{
   const row=document.createElement("article");row.className="pattern-row";
   const heading=document.createElement("div");heading.className="pattern-row-heading";
   const name=document.createElement("strong");name.textContent=pattern.name;
   const bias=document.createElement("span");bias.className="pattern-bias "+pattern.bias.toLowerCase();bias.textContent=pattern.bias;
   heading.append(name,bias);
   const detail=document.createElement("p");detail.textContent=pattern.detail;
   const candle=candles[pattern.index];
   const stamp=pattern.time?new Date(typeof pattern.time==="number"?pattern.time*1000:pattern.time).toLocaleString("en-IN"):"Candle "+(pattern.index+1);
   const meta=document.createElement("small");meta.textContent=stamp+" · "+pattern.confidence+(candle?.volume!=null?" · Volume "+Number(candle.volume).toLocaleString("en-IN"):"");
   row.append(heading,detail,meta);patternList.append(row);
  });
 }
 if(source)source.textContent=sourceDescription||"SOURCE NOT SPECIFIED";
 return patterns;
}

async function loadDemoMarketPanels() {
  const patternList=document.getElementById("pattern-list");
  const depthRows=document.getElementById("depth-rows");
  try {
    const [candleResponse,depthResponse]=await Promise.all([
      viewModels.staticData.request("/static/data/demo-candles.json"),viewModels.staticData.request("/static/data/demo-market-depth.json")
    ]);
    if(!candleResponse.ok||!depthResponse.ok) throw new Error("Demo fixture files could not be loaded.");
    const demo=await candleResponse.json(), depth=await depthResponse.json();
    const patterns=renderDetectedPatternResults(demo.candles,demo.source+" · NOT MARKET HISTORY");
    if(chart){chart.setData(demo.candles);chart.setMarkers(patterns); }
    if(chartEmptyState){chartEmptyState.hidden=true;}
    const bids=depth.bids||[],asks=depth.asks||[];
    const bidTotal=bids.reduce((sum,x)=>sum+Number(x.quantity),0),askTotal=asks.reduce((sum,x)=>sum+Number(x.quantity),0);
    const put=(id,value)=>{const el=document.getElementById(id);if(el)el.textContent=value;};
    put("depth-bid-total",bidTotal.toLocaleString("en-IN"));put("depth-ask-total",askTotal.toLocaleString("en-IN"));
    put("depth-ratio",askTotal? (bidTotal/askTotal).toFixed(2)+"x":"—");
    if(depthRows){
      depthRows.replaceChildren();
      for(let i=0;i<Math.max(bids.length,asks.length);i++){
        const b=bids[i]||{},a=asks[i]||{},line=document.createElement("div");line.className="depth-row";
        [b.quantity,b.orders,b.price,a.price,a.orders,a.quantity].forEach((value,index)=>{
          const cell=document.createElement("span");cell.textContent=value==null?"—":Number(value).toLocaleString("en-IN",{maximumFractionDigits:2});
          if(index===2)cell.classList.add("bid-price");if(index===3)cell.classList.add("ask-price");line.append(cell);
        });depthRows.append(line);
      }
    }
    put("depth-stamp",depth.source+" · "+depth.timestamp+" · DEMO ONLY");
  } catch(error) {
    if(patternList)patternList.textContent=error.message;
    if(depthRows)depthRows.textContent=error.message;
  }
}
loadDemoMarketPanels();


const liveDepthButton=document.getElementById("refresh-live-depth");
liveDepthButton?.addEventListener("click",async()=>{
  const token=chartSymbolSelect?.value;
  if(!token){window.alert("Select an NSE equity in Chart Workspace first.");return;}
  liveDepthButton.disabled=true;liveDepthButton.textContent="Loading…";
  try{
    const response=await viewModels.market.request("/api/v1/market/depth?token="+encodeURIComponent(token));
    const data=await response.json();if(!response.ok)throw new Error(data.detail||"Live market depth unavailable.");
    const bids=data.bids||[],asks=data.asks||[],rows=document.getElementById("depth-rows");
    const put=(id,value)=>{const el=document.getElementById(id);if(el)el.textContent=value;};
    put("depth-bid-total",Number(data.total_buy_quantity||0).toLocaleString("en-IN"));
    put("depth-ask-total",Number(data.total_sell_quantity||0).toLocaleString("en-IN"));
    put("depth-ratio",Number(data.total_sell_quantity)>0?(Number(data.total_buy_quantity)/Number(data.total_sell_quantity)).toFixed(2)+"x":"—");
    if(rows){rows.replaceChildren();for(let i=0;i<Math.max(bids.length,asks.length);i++){const b=bids[i]||{},a=asks[i]||{},line=document.createElement("div");line.className="depth-row";[b.quantity,b.orders,b.price,a.price,a.orders,a.quantity].forEach((v,n)=>{const cell=document.createElement("span");cell.textContent=v==null?"—":Number(v).toLocaleString("en-IN",{maximumFractionDigits:2});if(n===2)cell.classList.add("bid-price");if(n===3)cell.classList.add("ask-price");line.append(cell);});rows.append(line);}}
    put("depth-stamp",data.provider+" · "+(data.timestamp||"timestamp unavailable")+" · "+data.status);
  }catch(error){window.alert(error.message);}
  finally{liveDepthButton.disabled=false;liveDepthButton.textContent="Refresh live depth";}
});


async function refreshStoredDataStatus() {
  const target = document.getElementById("stored-data-status");
  if (!target) return;
  try {
    const response = await viewModels.market.request("/api/v1/market/data/status");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Stored data status unavailable");
    if (!data.datasets?.length) {
      target.textContent = "Database is ready, but historical candles have not been loaded. Restart the backend after deploying the committed CSV data.";
      return;
    }
    target.textContent = data.active_instruments + " instruments · " + Number(data.total_candles || 0).toLocaleString("en-IN") + " candles · " + data.datasets.map(item => item.provider + " " + item.interval + ": " + Number(item.candle_count).toLocaleString("en-IN") + " candles").join(" | ");
    const marketStatus = document.getElementById("market-data-status");
    if (marketStatus) {
      marketStatus.innerHTML = "<i></i> HISTORICAL DATA LOADED · NOT LIVE";
      marketStatus.title = data.datasets.map(item => item.provider + " · " + item.data_type).join(" | ") + ". Historical records are not live quotes.";
    }
  } catch (error) { target.textContent = error.message; }
}
refreshStoredDataStatus();

 
// Separate page views inspired by Angel One's module-based navigation.
const workspaceTitles = {
  dashboard:"Trading Dashboard", "indices-analysis":"NIFTY 50 & SENSEX", scanner:"Market Scanner", charts:"Charts & Analysis",
  "market-depth":"Market Depth", "option-chain":"NIFTY Option Chain", profile:"My Profile & Funds", patterns:"Candlestick Patterns", orders:"Orders",
  positions:"Positions", journal:"Trade Journal", backtesting:"Backtesting",
  risk:"Risk Management", broker:"Broker Connection", settings:"Settings", logs:"Logs"
};
const workspaceArticlePages = {
  "live-market-panel":"dashboard", "indices-analysis":"indices-analysis", "option-chain":"option-chain", profile:"profile", scanner:"scanner", "chart-workspace":"charts", "market-depth":"market-depth",
  "candlestick-patterns":"patterns", positions:"positions", journal:"journal",
  backtesting:"backtesting", risk:"risk", broker:"broker", settings:"settings", logs:"logs"
};
function renderWorkspacePage() {
  const requested=(location.hash||"#dashboard").slice(1);
  const page=workspaceTitles[requested]?requested:"dashboard";
  const main=document.querySelector(".main-area");
  if(!main)return;

  // Panels may be articles inside content grids OR standalone section.panel views.
  main.querySelectorAll(".panel[id]").forEach((panel)=>{
    const target=workspaceArticlePages[panel.id];
    panel.hidden=target!==page && !(panel.id==="positions" && page==="orders");
  });

  // Orders and Positions share the same data panel but have independent views.
  const positionPanel=document.getElementById("positions");
  if(positionPanel){
    const form=positionPanel.querySelector("#paper-order-form");
    const positions=positionPanel.querySelector("#positions-list");
    const heading=positionPanel.querySelector(".record-heading");
    const orders=positionPanel.querySelector("#orders-list");
    if(form)form.hidden=page!=="orders";
    if(positions)positions.hidden=page!=="positions";
    if(heading)heading.hidden=page!=="orders";
    if(orders)orders.hidden=page!=="orders";
    const title=positionPanel.querySelector(".panel-heading h3");
    const desc=positionPanel.querySelector(".panel-heading p:not(.eyebrow)");
    if(title)title.textContent=page==="orders"?"Orders":"Open Positions";
    if(desc)desc.textContent=page==="orders"?"Paper order entry and order history. Live orders remain locked.":"Monitor and close paper positions. Live positions are not enabled.";
  }

  main.querySelectorAll(":scope > section, :scope > .content-grid").forEach((container)=>{
    if(["notice-bar","overview-heading","metric-grid"].some((name)=>container.classList.contains(name))){
      container.hidden=page!=="dashboard";return;
    }
    if(container.classList.contains("panel")){
      container.hidden=workspaceArticlePages[container.id]!==page;
      return;
    }
    const panels=[...container.querySelectorAll(".panel[id]")];
    if(panels.length)container.hidden=panels.every((panel)=>panel.hidden);
    else if(container.tagName==="SECTION")container.hidden=true;
  });

  const heading=main.querySelector(".topbar h1");
  const crumb=main.querySelector(".breadcrumb");
  if(heading)heading.textContent=workspaceTitles[page];
  if(crumb)crumb.innerHTML="WORKSPACE <span>/</span> "+workspaceTitles[page].toUpperCase();
  document.querySelectorAll(".nav-link").forEach((link)=>link.classList.toggle("active",link.getAttribute("href")==="#"+page));
  if(page==="charts" && chart?.chart)requestAnimationFrame(()=>chart.chart.timeScale().fitContent());
}

function formatAccountMoney(value) {
  if(value===null||value===undefined||value==="")return "—";
  const number = Number(value);
  return Number.isFinite(number) ? "₹" + number.toLocaleString("en-IN", {minimumFractionDigits:2, maximumFractionDigits:2}) : "—";
}
function setAccountText(id, value) {
  const node=document.getElementById(id);
  if(node)node.textContent=(value===null||value===undefined||value==="")?"—":String(value);
}
function renderBrokerRows(id, rows, fields, emptyText) {
  const body=document.getElementById(id);
  if(!body)return;
  body.replaceChildren();
  if(!Array.isArray(rows)||!rows.length){
    const tr=document.createElement("tr"),td=document.createElement("td");
    td.colSpan=fields.length;td.textContent=emptyText;tr.append(td);body.append(tr);return;
  }
  rows.slice(0,100).forEach(row=>{
    const tr=document.createElement("tr");
    fields.forEach(field=>{
      const td=document.createElement("td");
      const value=row[field.key];
      td.textContent=field.money?formatAccountMoney(value):(value===null||value===undefined||value===""?"—":String(value));
      tr.append(td);
    });
    body.append(tr);
  });
}
async function loadAccountProfile() {
  const status=document.getElementById("account-profile-status");
  if(!status)return;
  if(!client.accessKey && !(await requestApplicationAccess()))return;
  status.textContent="Fetching verified Angel One account data…";
  try{
    const response=await viewModels.broker.request("/api/v1/broker/angelone/account",{headers:{Accept:"application/json"}});
    const data=await response.json();
    if(!response.ok)throw new Error(data.detail||"Could not load Angel One account profile.");
    const profile=data.profile||{},funds=data.funds||{};
    setAccountText("account-holder-name",profile.name);
    setAccountText("account-client-code",profile.client_code);
    setAccountText("account-demat-number",data.demat_account?.number||"Not supplied by SmartAPI");
    setAccountText("account-broker-name",profile.broker||"Angel One");
    setAccountText("account-exchanges",profile.exchanges);
    setAccountText("account-products",profile.products);
    setAccountText("account-available-cash",formatAccountMoney(funds.availablecash));
    setAccountText("account-net-funds",formatAccountMoney(funds.net));
    setAccountText("account-utilised-debits",formatAccountMoney(funds.utiliseddebits));
    setAccountText("account-option-premium",formatAccountMoney(funds.utilisedoptionpremium));
    setAccountText("account-realised-m2m",formatAccountMoney(funds.m2mrealized));
    setAccountText("account-unrealised-m2m",formatAccountMoney(funds.m2munrealized));
    renderBrokerRows("broker-positions-table",data.positions,[
      {key:"tradingsymbol"},{key:"producttype"},{key:"netqty"},{key:"netavgprice",money:true},{key:"ltp",money:true},{key:"pnl",money:true}
    ],"No broker positions reported.");
    renderBrokerRows("broker-holdings-table",data.holdings,[
      {key:"tradingsymbol"},{key:"quantity"},{key:"averageprice",money:true},{key:"ltp",money:true},{key:"profitandloss",money:true}
    ],"No demat holdings reported.");
    renderBrokerRows("broker-trades-table",data.trades,[
      {key:"tradingsymbol"},{key:"transactiontype"},{key:"fillsize"},{key:"fillprice",money:true},{key:"filltime"},{key:"orderid"}
    ],"No executed trades reported.");
    const warnings=Object.entries(data.errors||{}).map(([key,value])=>key+": "+value);
    status.textContent="Broker snapshot received "+(data.received_at?new Date(data.received_at).toLocaleString("en-IN"):"")+
      (warnings.length?" · Some sections unavailable: "+warnings.join(" | "):" · All requested sections loaded.");
  }catch(error){status.textContent=error.message||"Account data unavailable.";}
}
document.getElementById("refresh-account-profile")?.addEventListener("click",loadAccountProfile);

function formatOptionNumber(value, decimals=2) {
  const n=Number(value);
  return value===null||value===undefined||value===""||!Number.isFinite(n)?"—":n.toLocaleString("en-IN",{minimumFractionDigits:decimals,maximumFractionDigits:decimals});
}
function renderOptionLeg(leg) {
  if(!leg)return Array(10).fill("—");
  return [
    leg.moneyness||"—",formatOptionNumber(leg.ltp),formatOptionNumber(leg.oi,0),
    leg.oi_change_since_last_refresh===null?"—":formatOptionNumber(leg.oi_change_since_last_refresh,0),
    formatOptionNumber(leg.volume,0),formatOptionNumber(leg.iv),
    formatOptionNumber(leg.delta,4),formatOptionNumber(leg.gamma,4),
    formatOptionNumber(leg.theta,4),formatOptionNumber(leg.vega,4)
  ];
}
async function loadNiftyOptionChain() {
  const message=document.getElementById("option-chain-message");
  const badge=document.getElementById("option-chain-status");
  if(!message)return;
  if(!client.accessKey && !(await requestApplicationAccess()))return;
  message.textContent="Fetching NIFTY spot, option quotes, OI and Greeks from Angel One…";
  if(badge)badge.textContent="LOADING";
  const expiry=document.getElementById("option-chain-expiry")?.value||"";
  const strikes=document.getElementById("option-chain-strikes")?.value||"10";
  try{
    const query=new URLSearchParams({strikes_each_side:strikes});
    if(expiry)query.set("expiry",expiry);
    const response=await viewModels.broker.request("/api/v1/broker/angelone/option-chain?"+query.toString(),{headers:{Accept:"application/json"}});
    const data=await response.json();
    if(!response.ok)throw new Error(data.detail||"Option chain could not be loaded.");
    const expirySelect=document.getElementById("option-chain-expiry");
    if(expirySelect){
      const current=data.expiry;
      expirySelect.replaceChildren();
      (data.available_expiries||[]).forEach(value=>{
        const option=document.createElement("option");option.value=value;option.textContent=value;
        option.selected=value===current;expirySelect.append(option);
      });
    }
    setAccountText("option-chain-spot",formatOptionNumber(data.spot));
    setAccountText("option-chain-atm",formatOptionNumber(data.atm_strike,0));
    setAccountText("option-chain-selected-expiry",data.expiry);
    setAccountText("option-chain-timestamp",data.quote_feed_time||data.spot_feed_time||(data.received_at?new Date(data.received_at).toLocaleTimeString("en-IN"):"—"));
    const tbody=document.getElementById("option-chain-rows");
    tbody.replaceChildren();
    (data.items||[]).forEach(item=>{
      const tr=document.createElement("tr");
      const call=renderOptionLeg(item.call),put=renderOptionLeg(item.put);
      [...call,String(item.strike),...put].forEach((value,index)=>{
        const td=document.createElement("td");td.textContent=value;
        if(index===10){td.className="option-strike";if(item.strike===data.atm_strike)td.classList.add("atm");}
        if(index===1||index===12)td.classList.add("option-ltp");
        if(index===0||index===11){
          td.classList.add("moneyness-label");
          if(value!=="—")td.classList.add("moneyness-"+String(value).toLowerCase());
        }
        tr.append(td);
      });
      tbody.append(tr);
    });
    if(badge)badge.textContent=data.data_status;
    const coverage=data.quote_coverage?(" · Quotes "+data.quote_coverage.received+"/"+data.quote_coverage.requested):"";
    message.textContent=(data.greeks_status==="LIVE_API"?data.oi_change_note:"Option quotes received; broker Greeks unavailable for this expiry. Missing values are not estimated.")+coverage+
      " · Timestamp above is the exchange feed time when supplied; after market close it may be the last traded snapshot.";
  }catch(error){
    if(badge)badge.textContent="UNAVAILABLE";
    message.textContent=error.message||"Option chain unavailable.";
  }
}
document.getElementById("refresh-option-chain")?.addEventListener("click",loadNiftyOptionChain);
document.getElementById("option-chain-expiry")?.addEventListener("change",loadNiftyOptionChain);
document.getElementById("option-chain-strikes")?.addEventListener("change",loadNiftyOptionChain);
document.getElementById("sync-nifty-options")?.addEventListener("click",async()=>{
  const message=document.getElementById("option-chain-message");
  const button=document.getElementById("sync-nifty-options");
  if(!client.accessKey && !(await requestApplicationAccess()))return;
  button.disabled=true;button.textContent="Syncing contracts…";
  try{
    const response=await viewModels.market.request("/api/v1/market/instruments/sync-options",{method:"POST"});
    const data=await response.json();
    if(!response.ok)throw new Error(data.detail||"NIFTY contract sync failed.");
    message.textContent=data.nifty_option_contracts_upserted+" NIFTY option contracts synced from Angel One. Loading chain…";
    await loadNiftyOptionChain();
  }catch(error){message.textContent=error.message||"NIFTY option contract sync failed.";}
  finally{button.disabled=false;button.textContent="Sync NIFTY contracts";}
});

window.addEventListener("hashchange",()=>{
  renderWorkspacePage();
  const page=(location.hash||"").slice(1);
  if(page==="profile")loadAccountProfile();
  if(page==="option-chain")loadNiftyOptionChain();
});
renderWorkspacePage();
if(location.hash==="#profile")loadAccountProfile();
if(location.hash==="#option-chain")loadNiftyOptionChain();

let activeLogCategory = "request";
function renderApiLogs(items) {
  const list = document.getElementById("api-logs-list");
  if (!list) return;
  list.replaceChildren();
  if (!items?.length) {
    const empty = document.createElement("p");
    empty.className = "compact-empty";
    empty.textContent = "No records found for this category.";
    list.append(empty);
    return;
  }
  for (const item of items) {
    const article = document.createElement("article");
    article.className = "api-log-entry";
    const heading = document.createElement("div");
    heading.className = "api-log-entry-heading";
    const operation = document.createElement("strong");
    operation.textContent = item.operation || "API event";
    const timestamp = document.createElement("time");
    timestamp.textContent = item.timestamp ? new Date(item.timestamp).toLocaleString("en-IN") : "Unknown time";
    heading.append(operation, timestamp);
    const detail = document.createElement("pre");
    detail.textContent = JSON.stringify(item, null, 2);
    article.append(heading, detail);
    list.append(article);
  }
}
async function loadApiLogs(category = activeLogCategory) {
  const status = document.getElementById("api-logs-status");
  const refresh = document.getElementById("refresh-api-logs");
  activeLogCategory = category;
  if (!client.accessKey) {
    const unlocked = await requestApplicationAccess();
    if (!unlocked) return;
  }
  if (status) status.textContent = "Loading " + category + " logs…";
  if (refresh) refresh.disabled = true;
  try {
    const response = await viewModels.system.request("/api/v1/system/logs?category=" + encodeURIComponent(category) + "&limit=100");
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "Could not load API logs.");
    renderApiLogs(data.items || []);
    if (status) status.textContent = (data.count || 0) + " " + category + " records · newest first · sensitive values redacted.";
  } catch (error) {
    if (status) status.textContent = error.message || "API logs unavailable.";
    renderApiLogs([]);
  } finally {
    if (refresh) refresh.disabled = false;
  }
}
document.querySelectorAll("[data-log-category]").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll("[data-log-category]").forEach((tab) => {
      const selected = tab === button;
      tab.classList.toggle("active", selected);
      tab.setAttribute("aria-selected", String(selected));
    });
    loadApiLogs(button.dataset.logCategory);
  });
});
document.getElementById("refresh-api-logs")?.addEventListener("click", () => loadApiLogs());
async function loadLogRetention() {
  const select = document.getElementById("log-retention-days");
  const status = document.getElementById("log-retention-status");
  if (!select || !status) return;
  if (!client.accessKey && !(await requestApplicationAccess())) return;
  try {
    const response = await viewModels.system.request("/api/v1/system/log-retention");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Could not load retention setting.");
    select.value = String(data.days);
    status.textContent = "Currently retaining logs for " + data.days + " day(s). Older records are automatically deleted.";
  } catch (error) {
    status.textContent = error.message || "Retention setting unavailable.";
  }
}
document.getElementById("save-log-retention")?.addEventListener("click", async () => {
  const select = document.getElementById("log-retention-days");
  const button = document.getElementById("save-log-retention");
  const status = document.getElementById("log-retention-status");
  if (!select || !button || !status) return;
  if (!client.accessKey && !(await requestApplicationAccess())) return;
  button.disabled = true;
  button.textContent = "Saving…";
  try {
    const response = await viewModels.system.request("/api/v1/system/log-retention", {
      method: "PUT", headers: {"Content-Type":"application/json"},
      body: JSON.stringify({days:Number(select.value)})
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "Could not save retention setting.");
    status.textContent = data.message || "Retention setting saved.";
    await loadApiLogs(activeLogCategory);
  } catch (error) {
    status.textContent = error.message || "Retention setting could not be saved.";
  } finally {
    button.disabled = false;
    button.textContent = "Save retention";
  }
});


window.addEventListener("hashchange", () => {
  if (location.hash === "#logs") { loadApiLogs(activeLogCategory); loadLogRetention(); }
});
if (location.hash === "#logs") { loadApiLogs(activeLogCategory); loadLogRetention(); }


// Dedicated NIFTY 50 and SENSEX research workflow.
const indexMessage=document.getElementById("index-data-message");
const indexTimeframe=document.getElementById("index-timeframe");
const indexCharts={};
function ensureIndexChart(key){
 if(!indexCharts[key]){
  const container=document.getElementById(key+"-index-chart");
  if(container)indexCharts[key]=initializePriceChart(container);
 }
 return indexCharts[key];
}
async function refreshIndexCharts(){
 const interval=indexTimeframe?.value||"FIVE_MINUTE";
 const results=await Promise.all(["nifty50","sensex"].map(async key=>{
  const response=await viewModels.market.request("/api/v1/market/indices/"+key+"/candles?interval="+encodeURIComponent(interval)+"&limit=300");
  const data=await response.json();if(!response.ok)throw new Error(key.toUpperCase()+": "+(data.detail||"Chart data unavailable"));
  const chart=ensureIndexChart(key);if(chart&&data.items?.length)chart.setData(data.items);
  return {key,count:data.count||0};
 }));
 return results;
}
function formatIndexNumber(value){return value==null?"—":Number(value).toLocaleString("en-IN",{minimumFractionDigits:2,maximumFractionDigits:2});}
async function refreshIndexQuotes(){
 if(!angelSessionConnected){if(indexMessage)indexMessage.textContent="Connect Angel One first. No demo prices are presented as live.";return;}
 const status=document.getElementById("indices-connection-status");
 try{
  const response=await viewModels.market.request("/api/v1/market/indices");
  const data=await response.json();if(!response.ok)throw new Error(data.detail||"Index quote request failed.");
  if(status)status.textContent="ANGEL ONE CONNECTED";
  for(const item of data.items||[]){
   const key=item.key,quote=item.quote;
   const price=document.getElementById(key+"-ltp"),change=document.getElementById(key+"-change");
   if(price)price.textContent=quote?("₹"+formatIndexNumber(quote.ltp)):"—";
   if(change)change.textContent=quote?("Open "+formatIndexNumber(quote.open)+" · High "+formatIndexNumber(quote.high)+" · Low "+formatIndexNumber(quote.low)+" · Prev close "+formatIndexNumber(quote.close)):item.status;
  }
  if(indexMessage)indexMessage.textContent="Live quote snapshot received "+(data.received_at?new Date(data.received_at).toLocaleString("en-IN"):"")+" · Provider: "+data.provider+".";
 }catch(error){if(indexMessage)indexMessage.textContent=error.message||"Index quotes unavailable.";if(status)status.textContent="QUOTE ERROR";}
}
async function fetchIndexHistory(){
 if(!angelSessionConnected){if(indexMessage)indexMessage.textContent="Connect Angel One before fetching history.";return;}
 const button=document.getElementById("fetch-index-history");if(button){button.disabled=true;button.textContent="Fetching…";}
 try{
  const interval=indexTimeframe?.value||"FIVE_MINUTE";
  const results=await Promise.all(["nifty50","sensex"].map(async key=>{
   const response=await viewModels.market.request("/api/v1/market/indices/"+key+"/history",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({interval,days:5})});
   const data=await response.json();if(!response.ok)throw new Error(key.toUpperCase()+": "+(data.detail||"History fetch failed"));return data;
  }));
  const chartCounts=await refreshIndexCharts();
  if(indexMessage)indexMessage.textContent=results.map(x=>x.index+": "+x.received_candles+" candles received, "+x.stored_candles+" stored.").join(" · ")+" · Charts loaded: "+chartCounts.map(x=>x.key.toUpperCase()+" "+x.count).join(", ");
 }catch(error){if(indexMessage)indexMessage.textContent=error.message||"Index history fetch failed.";}
 finally{if(button){button.disabled=false;button.textContent="Fetch 5 days history";}}
}
function renderIndexAnalysis(key,data){
 const target=document.getElementById(key+"-analysis"),badge=document.getElementById(key+"-bias");
 if(badge)badge.textContent=data.direction||data.status||"WAIT";
 if(!target)return;
 target.replaceChildren();
 const add=(label,value)=>{const p=document.createElement("p");p.textContent=label+": "+value;target.append(p);};
 add("Status",data.status||"UNKNOWN");add("Direction",data.direction||"WAIT");add("Score",data.score??0);
 if(data.last_price!=null)add("Last candle close","₹"+formatIndexNumber(data.last_price));
 if(data.indicators){add("EMA 9 / 20 / 50",[data.indicators.ema_9,data.indicators.ema_20,data.indicators.ema_50].map(formatIndexNumber).join(" / "));add("RSI 14",formatIndexNumber(data.indicators.rsi_14));add("MACD / Signal",formatIndexNumber(data.indicators.macd)+" / "+formatIndexNumber(data.indicators.macd_signal));add("ATR 14",formatIndexNumber(data.indicators.atr_14));}
 if(data.levels){add("Support","₹"+formatIndexNumber(data.levels.support));add("Resistance","₹"+formatIndexNumber(data.levels.resistance));}
 if(data.observation)add("Interpretation",data.observation);
 if(data.last_candle_at)add("Last candle",new Date(data.last_candle_at).toLocaleString("en-IN")+" · "+data.data_freshness);
 (data.reasons||[]).forEach(x=>add("Evidence",x));(data.risks||[]).forEach(x=>add("Risk",x));
 if(data.volume_note)add("Volume",data.volume_note);
}
async function analyseIndices(){
 const button=document.getElementById("analyse-indices");if(button){button.disabled=true;button.textContent="Analysing…";}
 try{
  const interval=indexTimeframe?.value||"FIVE_MINUTE";
  const results=await Promise.all(["nifty50","sensex"].map(async key=>{
   const response=await viewModels.market.request("/api/v1/market/indices/"+key+"/analysis?interval="+encodeURIComponent(interval));
   const data=await response.json();if(!response.ok)throw new Error(key.toUpperCase()+": "+(data.detail||"Analysis failed"));return {key,data};
  }));
  results.forEach(({key,data})=>renderIndexAnalysis(key,data));
  if(indexMessage)indexMessage.textContent="Analysis completed. Check each index's data freshness before using its directional bias.";
 }catch(error){if(indexMessage)indexMessage.textContent=error.message||"Index analysis failed.";}
 finally{if(button){button.disabled=false;button.textContent="Analyse both indices";}}
}
document.getElementById("refresh-index-quotes")?.addEventListener("click",refreshIndexQuotes);
document.getElementById("fetch-index-history")?.addEventListener("click",fetchIndexHistory);
document.getElementById("analyse-indices")?.addEventListener("click",analyseIndices);

window.addEventListener("hashchange",()=>{if(location.hash==="#indices-analysis"){refreshIndexQuotes();refreshIndexCharts().catch(e=>{if(indexMessage)indexMessage.textContent=e.message;});}});
