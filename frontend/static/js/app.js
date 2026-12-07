const backendStatus = document.querySelector("#backend-status");
const brokerStatus = document.querySelector("#broker-status");
const connectButton = document.querySelector("#connect-broker");

async function loadSystemStatus() {
  try {
    const response = await fetch("/api/v1/system/status", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error(`API returned ${response.status}`);
    const status = await response.json();
    backendStatus.textContent = "Backend connected";
    brokerStatus.textContent = status.broker_connected ? "Connected" : "Not connected";
  } catch (error) {
    console.error("System status check failed:", error);
    backendStatus.textContent = "Backend unavailable";
  }
}

async function connectAngelOne() {
  connectButton.disabled = true;
  connectButton.textContent = "Connecting…";
  try {
    const response = await fetch("/api/v1/broker/angelone/connect", { method: "POST" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Angel One connection failed");
    brokerStatus.textContent = "Connected";
    connectButton.textContent = "Angel One connected";
  } catch (error) {
    brokerStatus.textContent = "Not connected";
    connectButton.textContent = "Connect Angel One ↗";
    window.alert(error.message);
  } finally {
    connectButton.disabled = false;
  }
}

connectButton?.addEventListener("click", connectAngelOne);
loadSystemStatus();
