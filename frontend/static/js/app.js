import { initializePriceChart } from "./services/chart.js";\n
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

scanButton?.addEventListener("click", () => {
  window.alert(
    "Market scanner is not active yet. It requires verified Angel One market data, instrument tokens, technical indicators and risk validation. No sample or artificial BUY/SELL signals will be shown."
  );
});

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
