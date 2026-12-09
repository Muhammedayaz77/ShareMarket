const backendStatus = document.querySelector("#backend-status");
const brokerStatus = document.querySelector("#broker-status");
const connectButtons = [
  document.querySelector("#connect-broker"),
  document.querySelector("#broker-connect-secondary"),
].filter(Boolean);
const scanButton = document.querySelector("#scan-market");
const sessionDate = document.querySelector("#session-date");

if (sessionDate) {
  sessionDate.textContent = new Intl.DateTimeFormat("en-IN", {
    weekday: "short", day: "2-digit", month: "short", year: "numeric",
    timeZone: "Asia/Kolkata",
  }).format(new Date());
}

async function loadSystemStatus() {
  if (!backendStatus) return;
  try {
    const response = await fetch("/api/v1/system/status", {
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error(`API returned ${response.status}`);
    const status = await response.json();
    backendStatus.textContent = "Backend connected";
    if (brokerStatus) {
      brokerStatus.textContent = status.broker_connected ? "Connected" : "Not connected";
    }
  } catch (error) {
    console.error("System status check failed:", error);
    backendStatus.textContent = "Backend unavailable";
  }
}

async function connectAngelOne(button) {
  if (button) {
    button.disabled = true;
    button.dataset.originalText = button.textContent;
    button.textContent = "Connecting…";
  }
  try {
    const response = await fetch("/api/v1/broker/angelone/connect", { method: "POST" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Angel One connection failed");
    if (brokerStatus) brokerStatus.textContent = "Connected";
    connectButtons.forEach((item) => {
      item.textContent = "Angel One connected";
    });
    await loadSystemStatus();
  } catch (error) {
    console.error("Angel One connection failed:", error);
    if (brokerStatus) brokerStatus.textContent = "Not connected";
    window.alert(error.message);
    if (button) button.textContent = button.dataset.originalText || "Connect Angel One";
  } finally {
    if (button) button.disabled = false;
  }
}

connectButtons.forEach((button) => {
  button.addEventListener("click", () => connectAngelOne(button));
});

scanButton?.addEventListener("click", () => {
  window.alert(
    "Market scanner is not implemented yet. It will be enabled only after verified Angel One market data, technical indicators, and risk validation are ready. No demo signals will be generated."
  );
});

document.querySelectorAll(".scanner-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".scanner-tab").forEach((item) => {
      item.classList.toggle("active", item === tab);
    });
  });
});

loadSystemStatus();
