from backend.app.services.ranking import score_candidate

def scan_candidates(candidates: list[dict], limit_per_side: int = 3) -> dict:
    if limit_per_side < 1 or limit_per_side > 3:
        raise ValueError("The scanner may return between one and three candidates per side.")
    buys, sells = [], []
    for candidate in candidates:
        signal = score_candidate(candidate.get("indicators", candidate))
        if signal is None:
            continue
        result = {
            **{k: candidate.get(k) for k in ("symbol", "symbol_token", "exchange", "timestamp", "close")},\n            "trade_plan": candidate.get("trade_plan"),\n            "reasons": candidate.get("reasons", []),\n            "risks": candidate.get("risks", []),
            "direction": signal.direction,
            "score": signal.score,
            "reasons": list(signal.reasons),
            "risks": list(signal.risks),
        }
        (buys if signal.direction == "BUY" else sells).append(result)
    key = lambda item: (-item["score"], item.get("symbol") or "")
    buys.sort(key=key)
    sells.sort(key=key)
    return {"buy": buys[:limit_per_side], "sell": sells[:limit_per_side], "total": min(len(buys), limit_per_side) + min(len(sells), limit_per_side), "forced_signals": False}
