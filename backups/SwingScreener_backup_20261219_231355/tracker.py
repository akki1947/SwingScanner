import json
import os
import pandas as pd
from config import HORIZONS

LEDGER_PATH = os.path.join("public", "ledger.json")

def _load_ledger() -> dict:
    if os.path.exists(LEDGER_PATH):
        try:
            with open(LEDGER_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data.get("entries"), list):
                return data
        except Exception:
            pass
    return {"updated_ist": "", "summary": {}, "entries": []}

def _compute_summary(entries: list[dict]) -> dict:
    out = {"ALL": {}, "SWING": {}, "MONTHLY": {}, "POSITIONAL": {}}
    for key in out:
        subset = entries if key == "ALL" else [e for e in entries if e.get("horizon") == key]
        closed = [e for e in subset if e.get("status") != "OPEN"]
        wins = [e for e in closed if e.get("return_pct", 0) > 0]
        rets = [e.get("return_pct", 0.0) for e in subset]
        closed_rets = [e.get("return_pct", 0.0) for e in closed]
        out[key] = {
            "total": len(subset),
            "open": len(subset) - len(closed),
            "closed": len(closed),
            "win_rate": round((len(wins) / len(closed)) * 100, 1) if closed else 0.0,
            "avg_closed_ret": round(sum(closed_rets) / len(closed_rets), 2) if closed_rets else 0.0,
            "avg_live_ret": round(sum(rets) / len(rets), 2) if rets else 0.0,
        }
    return out

def update_ledger(payload: dict, raw_map: dict[str, pd.DataFrame]) -> dict:
    """Appends new unique signals by date/horizon and updates OHLC performance of existing entries."""
    ledger = _load_ledger()
    entries: list[dict] = ledger["entries"]
    scan_date = payload.get("updated_ist", "").split(",")[0].strip()

    # Index existing open or recently logged entries by (ticker, horizon) to avoid duplicate daily logging
    active_keys = {(e["ticker"], e["horizon"]) for e in entries if e.get("status") == "OPEN"}

    # 1. Evaluate all OPEN entries against latest OHLC bars in raw_map
    for e in entries:
        if e.get("status") != "OPEN":
            continue
        sym = f"{e['ticker']}.NS" if e.get("exchange", "NSE") == "NSE" else f"{e['ticker']}.BO"
        df = raw_map.get(sym)
        if df is None or df.empty:
            continue

        entry_day = pd.to_datetime(e["signal_date"], format="%d %b %Y").normalize()
        bar_days = (df.index.tz_convert("Asia/Kolkata") if df.index.tz is not None else df.index).tz_localize(None).normalize()
        post = df[bar_days > entry_day]
        if post.empty:
            last_c = float(df["Close"].iloc[-1])
            e["latest_price"] = round(last_c, 2)
            e["return_pct"] = round(((last_c - e["entry"]) / e["entry"]) * 100, 2)
            e["days_held"] = 0
            e["mfe_pct"] = 0.0
            e["mae_pct"] = 0.0
            continue

        max_hold = HORIZONS.get(e["horizon"], {}).get("max_hold", 10)
        entry_p = float(e["entry"])
        stop_p = float(e["stop"])
        tgt_p = float(e["target"])
        peak_h = entry_p
        trough_l = entry_p
        days_elapsed = 0

        for idx_ts, row in post.iterrows():
            days_elapsed += 1
            hi = float(row["High"])
            lo = float(row["Low"])
            cl = float(row["Close"])
            peak_h = max(peak_h, hi)
            trough_l = min(trough_l, lo)

            if lo <= stop_p:
                e["status"] = "STOP HIT"
                e["exit_date"] = idx_ts.strftime("%d %b %Y")
                e["latest_price"] = round(stop_p, 2)
                e["return_pct"] = round(((stop_p - entry_p) / entry_p) * 100 - 0.45, 2)
                break
            if hi >= tgt_p:
                e["status"] = "TARGET HIT"
                e["exit_date"] = idx_ts.strftime("%d %b %Y")
                e["latest_price"] = round(tgt_p, 2)
                e["return_pct"] = round(((tgt_p - entry_p) / entry_p) * 100 - 0.45, 2)
                break
            if days_elapsed >= max_hold:
                e["status"] = "TIME EXIT"
                e["exit_date"] = idx_ts.strftime("%d %b %Y")
                e["latest_price"] = round(cl, 2)
                e["return_pct"] = round(((cl - entry_p) / entry_p) * 100 - 0.45, 2)
                break

            e["latest_price"] = round(cl, 2)
            e["return_pct"] = round(((cl - entry_p) / entry_p) * 100, 2)

        e["days_held"] = days_elapsed
        e["mfe_pct"] = round(((peak_h - entry_p) / entry_p) * 100, 2)
        e["mae_pct"] = round(((trough_l - entry_p) / entry_p) * 100, 2)

    # 2. Register newly qualified signals from today's scan
    for h_key, sig_list in payload.get("signals", {}).items():
        for s in sig_list:
            key = (s["ticker"], h_key)
            if key in active_keys:
                continue
            sym = f"{s['ticker']}.NS" if s.get("exchange", "NSE") == "NSE" else f"{s['ticker']}.BO"
            df = raw_map.get(sym)
            last_ts = df.index[-1].isoformat() if (df is not None and not df.empty) else pd.Timestamp.now(tz="Asia/Kolkata").isoformat()

            entries.insert(0, {
                "id": f"{s['ticker']}_{h_key}_{scan_date.replace(' ', '')}",
                "signal_date": scan_date,
                "entry_ts": last_ts,
                "ticker": s["ticker"],
                "exchange": s.get("exchange", "NSE"),
                "sector": s.get("sector", "OTHER"),
                "horizon": h_key,
                "setup": s["setup"],
                "score": s["score"],
                "entry": s["close"],
                "stop": s["stop"],
                "target": s["target"],
                "latest_price": s["close"],
                "return_pct": 0.0,
                "mfe_pct": 0.0,
                "mae_pct": 0.0,
                "days_held": 0,
                "status": "OPEN",
                "exit_date": "",
            })
            active_keys.add(key)

    ledger["updated_ist"] = payload.get("updated_ist", "")
    ledger["entries"] = entries[:500]  # Retain latest 500 tracked signals
    ledger["summary"] = _compute_summary(ledger["entries"])

    os.makedirs("public", exist_ok=True)
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=2)

    return ledger
