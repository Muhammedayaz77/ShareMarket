import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const source = await readFile(new URL("../frontend/static/js/services/candlestick-patterns.js", import.meta.url), "utf8");
const encoded = Buffer.from(source, "utf8").toString("base64");
const { PATTERN_CATALOG, detectCandlestickPatterns, patternBias } = await import(`data:text/javascript;base64,${encoded}`);

test("pattern library contains a broad searchable catalogue with directional metadata", () => {
  assert.ok(PATTERN_CATALOG.length >= 60);
  assert.equal(new Set(PATTERN_CATALOG.map((item) => item.name)).size, PATTERN_CATALOG.length);
  assert.ok(PATTERN_CATALOG.some((item) => item.name === "Morning Star"));
  assert.ok(PATTERN_CATALOG.some((item) => item.name === "Rising Three Methods"));
  assert.ok(PATTERN_CATALOG.some((item) => item.name === "Abandoned Baby Bullish"));
  assert.ok(PATTERN_CATALOG.every((item) => ["BULLISH", "BEARISH", "NEUTRAL"].includes(item.bias)));
  assert.ok(PATTERN_CATALOG.every((item) => item.detail && item.confirm && item.context));
});

test("hammer geometry is classified using a preceding downtrend, not just the prior candle colour", () => {
  const candles = [
    {open:105,high:106,low:103,close:104},
    {open:104,high:105,low:101,close:102},
    {open:102,high:103,low:100,close:101},
    {open:101,high:101.55,low:98.5,close:101.5},
  ];
  const matches = detectCandlestickPatterns(candles);
  assert.ok(matches.some((item) => item.name === "Hammer" && item.index === 3));
  assert.equal(patternBias("Hammer"), "BULLISH");
});

test("invalid OHLC data is rejected instead of generating a false pattern", () => {
  assert.throws(() => detectCandlestickPatterns([{open:10,high:9,low:8,close:10}]), /invalid OHLC/);
});
