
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
