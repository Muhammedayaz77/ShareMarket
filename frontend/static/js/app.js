import { initializePriceChart } from "./services/chart.js";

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
  if (marketDataStatus) marketDataStatus.lastChild.textContent = connected ? " BROKER SESSION READY · FEED NOT STARTED" : " MARKET DATA NOT CONNECTED";
  if (marketFeedStatus) marketFeedStatus.textContent = feed || "Not started";
  if (websocketStatus) websocketStatus.textContent = websocket || "Disconnected";
}

async function refreshBrokerStatus() {
  try {
    const response = await fetch("/api/v1/broker/angelone/status", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error("Backend unavailable");
    const status = await response.json();
    setBrokerUi({
      backend: status.configured ? "Backend online · credentials configured" : "Backend online · credentials missing",
      connected: Boolean(status.connected),
      feed: status.connected ? "Session ready; feed pending" : "Unavailable",
      websocket: status.streaming ? "Streaming" : "Disconnected",
    });
  } catch {
    setBrokerUi({ backend: "Backend not available on this website", connected: false, feed: "Unavailable", websocket: "Disconnected" });
  }
}

async function connectToAngelOne(button) {
  if (button) {
    button.disabled = true;
    button.textContent = "Connecting…";
  }
  try {
    const response = await fetch("/api/v1/broker/angelone/connect", {
      method: "POST",
      headers: { Accept: "application/json" },
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok || !result.connected) {
      const message = response.status === 404 || response.status === 405
        ? "FastAPI backend is not running here. Start the local FastAPI app or deploy the backend first."
        : "Angel One login failed. Check your backend .env settings, TOTP clock and server logs.";
      throw new Error(message);
    }
    await refreshBrokerStatus();
    window.alert("Angel One login and profile verification succeeded. Live market feed is not started yet; instrument tokens and subscriptions are the next step.");
  } catch (error) {
    window.alert(error.message || "Could not connect to the FastAPI backend.");
    await refreshBrokerStatus();
  } finally {
    if (button) {
      button.disabled = false;
      button.innerHTML = button.id === "connect-broker" ? 'Connect Angel One <b>↗</b>' : 'Connect trading account <span>→</span>';
    }
  }
}

connectButtons.forEach((button) => {
  button.addEventListener("click", () => connectToAngelOne(button));
});
refreshBrokerStatus();

async function runMarketScan() {
  if (!scanButton) return;
  scanButton.disabled = true;
  scanButton.textContent = "Scanning…";
  try {
    const response = await fetch("/api/v1/market/scan", { method: "POST" });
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
          const plan = item.trade_plan || {};\n          const money = (value) => value == null ? "—" : "₹" + Number(value).toFixed(2);\n          const values = [item.symbol || "—", money(item.close), item.direction, money(plan.entry), money(plan.stop_loss), money(plan.target_1) + " / " + money(plan.target_2), String(item.score) + "/100"];
          values.forEach((value, index) => {
            const td = document.createElement("td");
            td.textContent = value;
            if (index === 2) td.className = item.direction === "BUY" ? "signal-buy" : "signal-sell";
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

// Support same-page navigation and mark the selected workspace section.
document.querySelectorAll(".nav-link").forEach((link) => {
  link.addEventListener("click", () => {
    document.querySelectorAll(".nav-link").forEach((item) => {
      item.classList.toggle("active", item === link);
    });
  });
});


// Keep the mobile sidebar reachable without hiding navigation destinations.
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
  mobileMenuToggle.setAttribute("aria-expanded", String(isOpen));
});
mobileBackdrop?.addEventListener("click", closeMobileMenu);

// Update navigation state on direct links, browser back/forward and clicks.
function syncActiveNavigation() {
  const target = window.location.hash || "#dashboard";
  document.querySelectorAll(".nav-link").forEach((link) => {
    link.classList.toggle("active", link.getAttribute("href") === target);
  });
}
window.addEventListener("hashchange", syncActiveNavigation);
document.querySelectorAll(".nav-link").forEach((link) => {
  link.addEventListener("click", closeMobileMenu);
});
syncActiveNavigation();

// Fetch only non-secret, server-configured settings; never invent broker/account data.
async function loadApplicationSettings() {
  try {
    const response = await fetch("/api/v1/system/settings", { headers: { Accept: "application/json" } });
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
    const response = await fetch("/api/v1/market/instruments/sync", { method: "POST" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Instrument master sync failed");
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
    const response = await fetch("/api/v1/market/instruments?limit=200");
    const data = await response.json();
    (data.items || []).forEach((item) => {
      const option = document.createElement("option");
      option.value = item.token;
      option.textContent = item.symbol;
      chartSymbolSelect.append(option);
    });
  } catch { /* No local instrument master yet. */ }
}
async function loadSelectedChart() {
  if (!chart || !chartSymbolSelect?.value) return;
  const end = new Date();
  const start = new Date(end.getTime() - 7 * 24 * 60 * 60 * 1000);
  const params = new URLSearchParams({ exchange: "NSE", token: chartSymbolSelect.value, interval: "FIVE_MINUTE", start: start.toISOString(), end: end.toISOString() });
  try {
    const response = await fetch("/api/v1/market/candles?" + params.toString());
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Chart candles unavailable");
    chart.series.setData(data.items || []);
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
