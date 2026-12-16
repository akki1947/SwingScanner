import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

FLAT_BASE_PATH = os.path.join("public", "flat_base.json")
ROUND_TRIP_COST = 0.0045
DISPLAY_SECTORS = {
    "KALYANKJIL": "CONSUMER",
    "NYKAA": "CONSUMER",
    "INDHOTEL": "HOSPITALITY",
    "HDFCLIFE": "INSURANCE",
    "LICI": "INSURANCE",
    "COROMANDEL": "CHEMICALS",
    "PIDILITIND": "CHEMICALS",
    "HDFCAMC": "FINANCE",
    "360ONE": "FINANCE",
    "BSE": "EXCHANGE",
}

MIN_BASE_DAYS = 25
MAX_BASE_DAYS = 65
MAX_DEPTH_PCT = 15.0

def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return df[name].astype(float).values
    return None

def find_latest_flat_base(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < 140:
        return None
    o = _col(df, ("open", "Open"))
    h = _col(df, ("high", "High"))
    l = _col(df, ("low", "Low"))
    c = _col(df, ("close", "Close"))
    if o is None or h is None or l is None or c is None:
        return None
    vcol = next((k for k in ("volume", "Volume", "vol", "vol_ratio") if k in df.columns), None)
    v = df[vcol].astype(float).values if vcol else np.ones(len(c), dtype=float)

    t = len(c) - 1
    lc, lh, ll = float(c[t]), float(h[t]), float(l[t])
    if lc < MIN_PRICE_INR:
        return None
    if vcol in ("volume", "Volume", "vol"):
        if float(np.mean(c[-20:] * v[-20:])) < MIN_TURNOVER_INR:
            return None

    cs = pd.Series(c)
    ema20 = cs.ewm(span=20, adjust=False).mean().values
    ema50 = cs.ewm(span=50, adjust=False).mean().values
    if not (lc > ema20[t] and lc > ema50[t] and ema50[t] > ema50[t - 5]):
        return None
    if ((c[t] / c[t - 63]) - 1.0) <= 0.0:
        return None

    six_m_hi = float(np.max(h[max(0, t - 251) : t + 1]))
    avg_v20 = float(np.mean(v[t - 20 : t]))
    vol_ratio = float(v[t] / avg_v20) if avg_v20 > 0 else 1.0
    candle_pos = (lc - ll) / max(lh - ll, 1e-6)

    best = None
    for win in range(MIN_BASE_DAYS, min(MAX_BASE_DAYS, t - 2) + 1):
        seg_h = h[t - win : t]
        seg_l = l[t - win : t]
        base_top = float(np.max(seg_h))
        base_floor = float(np.min(seg_l))
        if base_top <= 0 or base_floor <= 0 or base_top < 0.92 * six_m_hi:
            continue
        depth = base_top - base_floor
        depth_pct = (depth / base_top) * 100.0
        if depth_pct < 4.0 or depth_pct > MAX_DEPTH_PCT:
            continue
        if int(np.sum(seg_h >= base_top * 0.99)) < 2:
            continue
        last10_ratio = float(np.mean(v[t - 10 : t])) / max(float(np.mean(v[t - win : t])), 1e-6)
        if last10_ratio > 1.00:
            continue

        gap_pct = ((lc - base_top) / base_top) * 100.0
        if 1.5 <= gap_pct <= 3.0 and vol_ratio >= 1.5 and candle_pos >= 0.65 and last10_ratio <= 0.85:
            stage, entry = "CONFIRMED", round(lc, 2)
        elif (lh > base_top or h[t - 1] > base_top) and (lc < base_top or candle_pos < 0.50):
            stage, entry = "REJECTED", round(base_top * 1.001, 2)
        elif -3.0 <= gap_pct < 1.5 and lc >= base_floor + 0.50 * depth:
            stage, entry = "DEVELOPING", round(base_top * 1.001, 2)
        else:
            continue

        stop = round(base_floor * 0.995, 2)
        target = round(base_top + depth, 2)
        risk_pct = ((entry - stop) / entry) * 100.0
        reward_pct = ((target - entry) / entry) * 100.0
        if risk_pct <= 0.5 or reward_pct < 5.0:
            continue

        best = {
            "stage": stage,
            "box_days": int(win),
            "close": round(lc, 2),
            "box_top": round(base_top, 2),
            "box_floor": round(base_floor, 2),
            "mid_stop": stop,
            "entry": entry,
            "target": target,
            "box_height_pct": round(depth_pct, 2),
            "gap_to_top_pct": round(gap_pct, 2),
            "risk_pct": round(risk_pct, 2),
            "reward_pct": round(reward_pct, 2),
            "rr_ratio": round(reward_pct / risk_pct, 2),
            "vol_ratio": round(vol_ratio, 2),
        }
    return best

def backtest_flat_base_history(processed: dict[str, pd.DataFrame], max_hold: int = 30) -> dict:
    rets = []
    win = 30
    for df in processed.values():
        if df is None or len(df) < 160:
            continue
        o = _col(df, ("open", "Open"))
        h = _col(df, ("high", "High"))
        l = _col(df, ("low", "Low"))
        c = _col(df, ("close", "Close"))
        if o is None or h is None or l is None or c is None:
            continue
        vcol = next((k for k in ("volume", "Volume", "vol", "vol_ratio") if k in df.columns), None)
        v = df[vcol].astype(float).values if vcol else np.ones(len(c), dtype=float)
        cs = pd.Series(c)
        ema20 = cs.ewm(span=20, adjust=False).mean().values
        ema50 = cs.ewm(span=50, adjust=False).mean().values
        v20 = pd.Series(v).shift(1).rolling(20).mean().values
        last_exit = -1
        for t in range(130, len(c) - 2):
            if t <= last_exit or np.isnan(v20[t]) or v20[t] <= 0:
                continue
            if not (c[t] > ema20[t] and c[t] > ema50[t] and ema50[t] > ema50[t - 5]):
                continue
            seg_h, seg_l = h[t - win : t], l[t - win : t]
            bt, bf = float(np.max(seg_h)), float(np.min(seg_l))
            if bt <= 0 or bf <= 0 or bt < 0.92 * float(np.max(h[max(0, t - 251) : t + 1])):
                continue
            dep = bt - bf
            dp = (dep / bt) * 100.0
            if dp < 4.0 or dp > MAX_DEPTH_PCT or int(np.sum(seg_h >= bt * 0.99)) < 2:
                continue
            if float(np.mean(v[t - 10 : t])) > 0.85 * float(np.mean(v[t - win : t])):
                continue
            gp = ((c[t] - bt) / bt) * 100.0
            cp = (c[t] - l[t]) / max(h[t] - l[t], 1e-6)
            if not (1.5 <= gp <= 3.0 and (v[t] / v20[t]) >= 1.5 and cp >= 0.65):
                continue
            en = float(o[t + 1])
            if en <= 0 or (en - c[t]) / c[t] > 0.025:
                continue
            stp, tgt = bf * 0.995, bt + dep
            ej = min(t + 1 + max_hold, len(c) - 1)
            ex, ex_j = float(c[ej]), ej
            for j in range(t + 1, ej + 1):
                if l[j] <= stp:
                    ex, ex_j = float(min(o[j], stp)), j
                    break
                if h[j] >= tgt:
                    ex, ex_j = (float(max(o[j], tgt)) if o[j] >= tgt else float(tgt)), j
                    break
            rets.append(((ex - en) / en) - ROUND_TRIP_COST)
            last_exit = ex_j
    if not rets:
        return {"trades": 0, "win_rate": 0.0, "avg_return_pct": 0.0, "cost_pct": 0.45}
    arr = np.array(rets, dtype=float)
    return {
        "trades": int(len(arr)),
        "win_rate": round(float(np.mean(arr > 0) * 100.0), 1),
        "avg_return_pct": round(float(np.mean(arr) * 100.0), 2),
        "cost_pct": 0.45,
    }

def build_flat_base_report(
    processed: dict[str, pd.DataFrame],
    fundamentals: dict[str, dict],
    sector_map: dict[str, str],
    updated_ist: str,
    session_mode: str,
) -> dict:
    r63 = {
        s: float(d["ret63"].iloc[-1])
        for s, d in processed.items()
        if d is not None and not d.empty and "ret63" in d.columns
    }
    ranks = pd.Series(r63).rank(pct=True) * 100.0 if r63 else pd.Series(dtype=float)
    order = {"CONFIRMED": 0, "DEVELOPING": 1, "REJECTED": 2}
    rows = []
    for sym, df in processed.items():
        fd = fundamentals.get(sym, {"pass": True, "roe": 0.0})
        if not fd.get("pass", True):
            continue
        setup = find_latest_flat_base(df)
        if setup:
            rows.append({
                "ticker": sym.replace(".NS", "").replace(".BO", ""),
                "exchange": "BSE" if sym.endswith(".BO") else "NSE",
                "sector": DISPLAY_SECTORS.get(sym.replace(".NS", "").replace(".BO", ""), sector_map.get(sym, "OTHER")),
                "rs_rank": int(round(float(ranks.get(sym, 50.0)))),
                "roe": round(float(fd.get("roe", 0.0)), 1),
                **setup,
            })
    rows.sort(key=lambda r: (order.get(r["stage"], 9), abs(r["gap_to_top_pct"]), -r["rs_rank"]))
    conf = sum(1 for r in rows if r["stage"] == "CONFIRMED")
    dev = sum(1 for r in rows if r["stage"] == "DEVELOPING")
    rej = sum(1 for r in rows if r["stage"] == "REJECTED")
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Chart Patterns",
        "subcategory": "Flat Base",
        "summary": {
            "total": len(rows),
            "confirmed": conf,
            "developing": dev,
            "rejected": rej,
            "near_breakout": dev,
            "fresh_breakout": conf,
        },
        "study": backtest_flat_base_history(processed),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(FLAT_BASE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
