export function initializePriceChart(container) {
  if (!container || !window.LightweightCharts) return null;
  const chart = window.LightweightCharts.createChart(container, {
    width: container.clientWidth,
    height: 220,
    layout: { background: { color: getComputedStyle(document.body).backgroundColor }, textColor: getComputedStyle(document.body).color },
    grid: { vertLines: { color: "rgba(120,140,130,.12)" }, horzLines: { color: "rgba(120,140,130,.12)" } },
    rightPriceScale: { borderColor: "rgba(120,140,130,.25)" },
    timeScale: { borderColor: "rgba(120,140,130,.25)", timeVisible: true },
  });
  const series = chart.addSeries(window.LightweightCharts.CandlestickSeries, {
    upColor: "#218451", downColor: "#D65C63", borderUpColor: "#218451",
    borderDownColor: "#D65C63", wickUpColor: "#218451", wickDownColor: "#D65C63",
  });
  const observer = new ResizeObserver(() => chart.applyOptions({ width: container.clientWidth }));
  observer.observe(container);
  return { chart, series, destroy: () => { observer.disconnect(); chart.remove(); } };
}
