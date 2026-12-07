const statusLabel = document.querySelector("#system-status");

async function loadSystemStatus() {
  try {
    const response = await fetch("/api/v1/system/status", {
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error(`API returned ${response.status}`);

    const status = await response.json();
    statusLabel.textContent = status.auto_trading_enabled
      ? "Backend online · Auto trading setting requires safety review"
      : "Backend online · Auto trading OFF";
  } catch (error) {
    console.error("Unable to load system status:", error);
    statusLabel.textContent = "Backend unavailable · Start the FastAPI server";
  }
}

loadSystemStatus();
