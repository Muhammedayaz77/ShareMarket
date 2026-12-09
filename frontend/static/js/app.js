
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

// GitHub Pages serves static files only. Keep the UI honest until a FastAPI
// backend URL is configured and deployed; never fabricate broker/data status.
if (backendStatus) backendStatus.textContent = "Backend not deployed";
if (brokerStatus) brokerStatus.textContent = "Not connected";

connectButtons.forEach((button) => {
  button.addEventListener("click", () => {
    window.alert(
      "Angel One connection is not available on GitHub Pages. The FastAPI backend must be deployed first. Your API credentials must remain on the backend and must never be entered on this website."
    );
  });
});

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
