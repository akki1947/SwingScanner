import re
import json
import os
import pickle
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd

LEDGER_PATH = os.path.join("public", "pattern_ledger.json")
ROUND_TRIP_COST = 0.0045
MAX_HOLD_BARS = 25
SHORT_PATTERNS = {"Descending Triangle", "Multiple Top", "Descending Channel"}

FEEDS = (
    ("Darvas Box", os.path.join("public", "darvas_box.json")),
    ("Flat Base", os.path.join("public", "flat_base.json")),
    ("Ascending Triangle", os.path.join("public", "ascending_triangle.json")),
    ("Multiple Bottom", os.path.join("public", "multiple_bottom.json")),
    ("Multiple Top", os.path.join("public", "multiple_top.json")),
    ("Ascending Channel", os.path.join("public", "ascending_channel.json")),
    ("Descending Channel", os.path.join("public", "descending_channel.json")),
    ("Horizontal Channel", os.path.join("public", "horizontal_channel.json")),
    ("Symmetrical Triangle", os.path.join("public", "symmetrical_triangle.json")),
    ("Descending Triangle", os.path.join("public", "descending_triangle.json")),
)

def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return df[name].astype(float).values
    return None

def _load_existing() -> list[dict]:
    if not os.path.exists(LEDGER_PATH):
        return list()
    try:
        data = json.loads(open(LEDGER_PATH, encoding="utf-8").read())
        return data.get("trades", list()) if isinstance(data, dict) else list()
    except Exception:
        return list()

def _resolve_trade(row: dict, cache: dict[str, pd.DataFrame]) -> dict:
    row.setdefault("follow_through", "PENDING")
    if row.get("status") != "OPEN":
        return row
    sym = row["ticker"] + (".BO" if row.get("exchange") == "BSE" else ".NS")
    df = cache.get(sym)
    if df is None or df.empty:
        return row
    o = _col(df, ("open", "Open"))
    h = _col(df, ("high", "High"))
    l = _col(df, ("low", "Low"))
    c = _col(df, ("close", "Close"))
    if o is None or h is None or l is None or c is None:
        return row

    entry = float(row["entry"])
    stop = float(row["stop"])
    target = float(row["target"])
    is_short = (row.get("pattern") in SHORT_PATTERNS) or (stop > entry)

    dates = [str(idx)[:10] for idx in df.index]
    sig_date = row["signal_date"]
    after = [i for i, d in enumerate(dates) if d > sig_date]
    if not after:
        last_c = float(c[-1])
        row["last_close"] = round(last_c, 2)
        row["bars_held"] = 0
        raw_ret = ((entry - last_c) / entry) if is_short else ((last_c - entry) / entry)
        row["unrealized_pct"] = round((raw_ret - ROUND_TRIP_COST) * 100.0, 2)
        return row

    window = after[:MAX_HOLD_BARS]
    row["bars_held"] = len(window)
    row["last_close"] = round(float(c[window[-1]]), 2)
    ft_bars = window[:3]
    if len(ft_bars) < 2:
        row["follow_through"] = "PENDING"
    elif is_short:
        row["follow_through"] = "HOLDING" if float(c[ft_bars[-1]]) <= entry * 1.005 else "SLIPPED_BACK"
    else:
        row["follow_through"] = "HOLDING" if float(c[ft_bars[-1]]) >= entry * 0.995 else "SLIPPED_BACK"

    for j in window:
        if (h[j] >= stop) if is_short else (l[j] <= stop):
            exit_px = float(max(o[j], stop)) if is_short else float(min(o[j], stop))
            net = (((entry - exit_px) / entry) if is_short else ((exit_px - entry) / entry)) - ROUND_TRIP_COST
            row.update({
                "status": "CLOSED",
                "outcome": "STOP",
                "exit_date": dates[j],
                "exit_price": round(exit_px, 2),
                "net_return_pct": round(net * 100.0, 2),
            })
            return row
        if (l[j] <= target) if is_short else (h[j] >= target):
            exit_px = (float(min(o[j], target)) if o[j] <= target else target) if is_short else (float(max(o[j], target)) if o[j] >= target else target)
            net = (((entry - exit_px) / entry) if is_short else ((exit_px - entry) / entry)) - ROUND_TRIP_COST
            row.update({
                "status": "CLOSED",
                "outcome": "TARGET",
                "exit_date": dates[j],
                "exit_price": round(exit_px, 2),
                "net_return_pct": round(net * 100.0, 2),
            })
            return row

    if len(after) >= MAX_HOLD_BARS:
        last_j = window[-1]
        exit_px = float(c[last_j])
        net = (((entry - exit_px) / entry) if is_short else ((exit_px - entry) / entry)) - ROUND_TRIP_COST
        row.update({
            "status": "CLOSED",
            "outcome": "TIME_EXIT",
            "exit_date": dates[last_j],
            "exit_price": round(exit_px, 2),
            "net_return_pct": round(net * 100.0, 2),
        })
        return row

    last_w = float(c[window[-1]])
    raw_ret = ((entry - last_w) / entry) if is_short else ((last_w - entry) / entry)
    row["unrealized_pct"] = round((raw_ret - ROUND_TRIP_COST) * 100.0, 2)
    return row

def _stats(rows: list[dict]) -> dict:
    closed = [r for r in rows if r.get("status") == "CLOSED"]
    rets = [float(r["net_return_pct"]) for r in closed]
    wins = sum(1 for x in rets if x > 0)
    return {
        "total": len(rows),
        "open": len(rows) - len(closed),
        "closed": len(closed),
        "win_rate": round((wins / len(closed)) * 100.0, 1) if closed else 0.0,
        "avg_return_pct": round(float(np.mean(rets)), 2) if closed else 0.0,
    }

def build_pattern_ledger(cache: dict[str, pd.DataFrame], updated_ist: str) -> dict:
    existing = _load_existing()
    by_id = {r["id"]: r for r in existing if "id" in r}

    for pattern_name, path in FEEDS:
        if not os.path.exists(path):
            continue
        feed = json.loads(open(path, encoding="utf-8").read())
        for s in feed.get("setups", list()):
            stage = s.get("stage", "")
            if stage not in ("CONFIRMED", "DEVELOPING"):
                continue
            raw_d = str(s.get("box_end_date") or "")[:10]
            sym_k = s["ticker"] + (".BO" if s.get("exchange") == "BSE" else ".NS")
            cdf = cache.get(sym_k)
            fallback_d = str(cdf.index[-1])[:10] if (cdf is not None and not cdf.empty) else datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
            sig_date = raw_d if re.match(r"^\d{4}-\d{2}-\d{2}$", raw_d) else fallback_d
            tkr = s["ticker"]
            rid = f"{pattern_name}|{tkr}|{sig_date}"
            if rid not in by_id:
                by_id[rid] = {
                    "id": rid,
                    "pattern": pattern_name,
                    "ticker": s["ticker"],
                    "exchange": s.get("exchange", "NSE"),
                    "sector": s.get("sector", "OTHER"),
                    "stage": stage,
                    "signal_date": sig_date,
                    "entry": float(s["entry"]),
                    "stop": float(s["mid_stop"]),
                    "target": float(s["target"]),
                    "status": "OPEN",
                    "outcome": "OPEN",
                    "bars_held": 0,
                    "follow_through": "PENDING",
                    "last_close": float(s["close"]),
                    "quality_score": s.get("quality_score"),
                    "gap_open_pct": s.get("gap_open_pct"),
                    "unrealized_pct": 0.0,
                }

    trades = [_resolve_trade(r, cache) for r in by_id.values()]
    trades.sort(key=lambda r: (0 if r["status"] == "OPEN" else 1, r["signal_date"], r["pattern"], r["ticker"]), reverse=False)
    by_pattern = {
        name: _stats([r for r in trades if r["pattern"] == name])
        for name, _ in FEEDS
    }
    payload = {
        "updated_ist": updated_ist,
        "cost_pct": 0.45,
        "max_hold_bars": MAX_HOLD_BARS,
        "summary": _stats(trades),
        "by_pattern": by_pattern,
        "trades": trades,
    }
    os.makedirs("public", exist_ok=True)
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload

def run_from_cache() -> dict:
    cache = pickle.load(open("ohlcv_cache.pkl", "rb")) if os.path.exists("ohlcv_cache.pkl") else {}
    now_ist = datetime.now(timezone(timedelta(hours=4))) + timedelta(hours=1, minutes=30)
    return build_pattern_ledger(cache, now_ist.strftime("%d %b %Y, %I:%M %p IST"))