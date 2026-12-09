export function initializePriceChart(container) {
  if (!container || !window.LightweightCharts) return null;
  const chart = window.LightweightCharts.createChart(container, {
    width: container.clientWidth,
    height: 260,
    layout: { background: { color: getComputedStyle(document.body).backgroundColor }, textColor: getComputedStyle(document.body).color },
    grid: { vertLines: { color: "rgba(120,140,130,.12)" }, horzLines: { color: "rgba(120,140,130,.12)" } },
    rightPriceScale: { borderColor: "rgba(120,140,130,.25)" },
    timeScale: { borderColor: "rgba(120,140,130,.25)", timeVisible: true },
  });
  const candles = chart.addSeries(window.LightweightCharts.CandlestickSeries, {
    upColor: "#218451", downColor: "#D65C63", borderUpColor: "#218451",
    borderDownColor: "#D65C63", wickUpColor: "#218451", wickDownColor: "#D65C63",
  });
  const volumes = chart.addSeries(window.LightweightCharts.HistogramSeries, {
    priceFormat: { type: "volume" }, priceScaleId: "volume",
    lastValueVisible: false, priceLineVisible: false,
  });
  chart.priceScale("volume").applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
  const addLine = (color, title) => chart.addSeries(window.LightweightCharts.LineSeries, {
    color, lineWidth: 1, title, priceLineVisible: false, lastValueVisible: false,
  });
  const lines = {
    ema_9: addLine("#D99A35", "EMA 9"),
    ema_20: addLine("#4386C6", "EMA 20"),
    ema_50: addLine("#9A72C8", "EMA 50"),
    vwap: addLine("#218451", "VWAP"),
  };
  const observer = new ResizeObserver(() => chart.applyOptions({ width: container.clientWidth }));
  observer.observe(container);
  return {
    chart, candles, lines,
    setMarkers(patterns) {
      if (!window.LightweightCharts.createSeriesMarkers) return;
      this.markerPlugin?.detach?.();
      this.markerPlugin = window.LightweightCharts.createSeriesMarkers(candles, patterns.map(pattern => ({
        time: pattern.time, position: pattern.bias === "BULLISH" ? "belowBar" : pattern.bias === "BEARISH" ? "aboveBar" : "inBar",
        color: pattern.bias === "BULLISH" ? "#218451" : pattern.bias === "BEARISH" ? "#C94F58" : "#A7772B",
        shape: pattern.bias === "BULLISH" ? "arrowUp" : pattern.bias === "BEARISH" ? "arrowDown" : "circle",
        text: pattern.name,
      })));
    },
    setData(items) {
      candles.setData(items.map(({time,open,high,low,close}) => ({time,open,high,low,close})));
      volumes.setData(items.filter(item => Number.isFinite(Number(item.volume))).map(item => ({
        time: item.time, value: Number(item.volume),
        color: item.close >= item.open ? "rgba(33,132,81,.45)" : "rgba(214,92,99,.45)",
      })));
      for (const key of Object.keys(lines)) {
        lines[key].setData(items.filter(item => item[key] != null).map(item => ({time:item.time,value:item[key]})));
      }
      chart.timeScale().fitContent();
    },
    destroy: () => { observer.disconnect(); chart.remove(); },
  };
}
