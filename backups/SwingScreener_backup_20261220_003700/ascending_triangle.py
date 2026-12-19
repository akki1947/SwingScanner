import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

TRI_PATH = os.path.join("public", "ascending_triangle.json")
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
MIN_DAYS = 15
MAX_DAYS = 60
WICK_TOL = 0.0030


def _separated_touches(seg_h, level: float, min_gap: int = 3) -> int:
    hits = 0
    last = -min_gap
    for idx, val in enumerate(seg_h):
        if val >= level and (idx - last) >= min_gap:
            hits += 1
            last = idx
    return hits

def _fund_state(fundamentals: dict, sym: str) -> str:
    rec = fundamentals.get(sym)
    if not isinstance(rec, dict) or 'pass' not in rec or rec['pass'] is None:
        return 'UNKNOWN'
    return 'PASS' if rec['pass'] is True else 'FAIL'


def _quality_score(stage: str, depth_pct: float, last10_ratio: float, vol_ratio: float, candle_pos: float, rs_rank: float = 50.0) -> int:
    tight = max(0.0, min(1.0, (16.0 - depth_pct) / 12.0)) * 30.0
    contr = max(0.0, min(1.0, (1.05 - last10_ratio) / 0.50)) * 20.0
    rs_pts = max(0.0, min(1.0, rs_rank / 100.0)) * 25.0
    brk = (max(0.0, min(1.0, (vol_ratio - 0.8) / 1.7)) * 0.55 + max(0.0, min(1.0, candle_pos)) * 0.45) * 25.0
    if stage == 'DEVELOPING':
        score = tight * 1.15 + contr * 1.20 + rs_pts + brk * 0.45
    else:
        score = tight * 0.85 + contr * 0.80 + rs_pts + brk * 1.30
    return int(round(max(0.0, min(100.0, score))))

def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return df[name].astype(float).values
    return None

def _detect_at_bar(
    o: np.ndarray,
    h: np.ndarray,
    l: np.ndarray,
    c: np.ndarray,
    v: np.ndarray,
    ema20: np.ndarray,
    ema50: np.ndarray,
    atr14: np.ndarray,
    v20: np.ndarray,
    t: int,
) -> dict | None:
    if t < 252 or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0:
        return None
    lc, lh, ll = float(c[t]), float(h[t]), float(l[t])
    if not (lc > ema20[t] and lc > ema50[t] and ema50[t] > ema50[t - 5]):
        return None
    if ((c[t] / c[t - 63]) - 1.0) <= 0.0:
        return None

    ws, we = max(0, t - MAX_DAYS), t - 3
    if we <= ws:
        return None
    ti = ws + int(np.argmax(h[ws:we]))
    span = t - ti
    if span < MIN_DAYS or span > MAX_DAYS:
        return None

    res = float(h[ti])
    if res <= 0 or res < 0.92 * float(np.max(h[max(0, t - 251) : t + 1])):
        return None
    inner_h, inner_c = h[ti + 1 : t], c[ti:t]
    if len(inner_h) < 3 or float(np.max(inner_h)) > res * (1.0 + WICK_TOL):
        return None
    if float(np.max(inner_c)) > res * 1.001:
        return None
    if _separated_touches(h[ti:t], res * 0.99, 3) < 2:
        return None

    s1 = ti + span // 3
    s2 = ti + (2 * span) // 3
    if s1 <= ti or s2 <= s1 or t <= s2:
        return None
    seg1, seg2, seg3 = l[ti:s1], l[s1:s2], l[s2:t]
    low1, low2, low3 = float(np.min(seg1)), float(np.min(seg2)), float(np.min(seg3))
    idx1 = ti + int(np.argmin(seg1))
    idx3 = s2 + int(np.argmin(seg3))
    height = res - low1
    if low1 <= 0 or height <= 0 or not (1.5 <= height / float(atr14[t]) <= 8.5):
        return None
    if not (low2 > low1 and low3 >= low2 * 0.995):
        return None
    rise = low3 - low1
    if rise < 0.25 * height or rise > 0.85 * height:
        return None
    range_start = res - low1
    range_end = res - low3
    if range_end > 0.75 * range_start:
        return None
    if idx3 > idx1:
        slope = (low3 - low1) / float(idx3 - idx1)
        for k in range(idx1, t):
            line_px = low1 + slope * (k - idx1)
            if c[k] < line_px * 0.995:
                return None

    last10_ratio = float(np.mean(v[t - 10 : t])) / max(float(np.mean(v[ti:t])), 1e-6)
    if last10_ratio > 1.00:
        return None

    vol_ratio = float(v[t] / v20[t])
    candle_pos = (lc - ll) / max(lh - ll, 1e-6)
    gap_pct = ((lc - res) / res) * 100.0

    if 0.5 <= gap_pct <= 3.0 and vol_ratio >= 1.5 and candle_pos >= 0.65 and last10_ratio <= 0.85:
        stage = "CONFIRMED"
        entry = round(lc, 2)
        band = "EARLY" if gap_pct <= 1.5 else "THRUST"
    elif 3.0 < gap_pct <= 6.0 and vol_ratio >= 1.5 and candle_pos >= 0.65 and last10_ratio <= 0.85:
        stage, entry = 'EXTENDED', round(lc, 2)
    elif (lh > res or h[t - 1] > res) and (lc < res or candle_pos < 0.50):
        stage = "REJECTED"
        entry = round(res * 1.001, 2)
        band = "WATCH"
    elif -3.5 <= gap_pct < 0.5 and lc >= low3:
        stage = "DEVELOPING"
        entry = round(res * 1.001, 2)
        band = "COIL"
    else:
        return None

    stop = round(low3 * 0.995, 2)
    target = round(res + height, 2)
    risk_pct = ((entry - stop) / entry) * 100.0
    reward_pct = ((target - entry) / entry) * 100.0
    if risk_pct <= 0.5 or reward_pct < 5.0:
        return None

    return {
        "stage": stage,
        "entry_band": band,
        "box_days": int(span),
        "close": round(lc, 2),
        "box_top": round(res, 2),
        "box_floor": round(low1, 2),
        "rising_low": round(low3, 2),
        "mid_stop": stop,
        "entry": entry,
        "target": target,
        "box_height_pct": round((height / low1) * 100.0, 2),
        "gap_to_top_pct": round(gap_pct, 2),
        "risk_pct": round(risk_pct, 2),
        "reward_pct": round(reward_pct, 2),
        "rr_ratio": round(reward_pct / risk_pct, 2),
        "vol_ratio": round(vol_ratio, 2),
        "gap_open_pct": round(((float(o[t]) - float(c[t - 1])) / max(float(c[t - 1]), 1e-6)) * 100.0, 2) if "o" in locals() else 0.0,
        "quality_score": _quality_score(stage, round((height / low1) * 100.0, 2) if "height" in locals() else depth_pct, last10_ratio, vol_ratio, candle_pos),
        "top_idx": ti,
    }

def _prep(df: pd.DataFrame):
    o, h, l, c = _col(df, ("open", "Open")), _col(df, ("high", "High")), _col(df, ("low", "Low")), _col(df, ("close", "Close"))
    if o is None or h is None or l is None or c is None:
        return None
    vcol = next((k for k in ("volume", "Volume", "vol", "vol_ratio") if k in df.columns), None)
    v = df[vcol].astype(float).values if vcol else np.ones(len(c), dtype=float)
    cs = pd.Series(c)
    ema20 = cs.ewm(span=20, adjust=False).mean().values
    ema50 = cs.ewm(span=50, adjust=False).mean().values
    prev_c = np.roll(c, 1)
    prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev_c), np.abs(l - prev_c)))
    atr14 = pd.Series(tr).rolling(14).mean().values
    v20 = pd.Series(v).shift(1).rolling(20).mean().values
    return o, h, l, c, v, vcol, ema20, ema50, atr14, v20

def find_latest_ascending_triangle(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < 260:
        return None
    prepped = _prep(df)
    if prepped is None:
        return None
    o, h, l, c, v, vcol, ema20, ema50, atr14, v20 = prepped
    t = len(c) - 1
    if float(c[t]) < MIN_PRICE_INR:
        return None
    if vcol in ("volume", "Volume", "vol") and float(np.mean(c[-20:] * v[-20:])) < MIN_TURNOVER_INR:
        return None
    det = _detect_at_bar(o, h, l, c, v, ema20, ema50, atr14, v20, t)
    if not det:
        return None
    ti = det.pop("top_idx")
    det["box_start_date"] = str(df.index[ti])[:10]
    det["box_end_date"] = str(df.index[t])[:10]
    return det

def backtest_ascending_triangle_history(processed: dict[str, pd.DataFrame], max_hold: int = 25) -> dict:
    rets = []
    for df in processed.values():
        if df is None or len(df) < 265:
            continue
        prepped = _prep(df)
        if prepped is None:
            continue
        o, h, l, c, v, _, ema20, ema50, atr14, v20 = prepped
        last_exit = -1
        for t in range(252, len(c) - 2):
            if t <= last_exit:
                continue
            det = _detect_at_bar(o, h, l, c, v, ema20, ema50, atr14, v20, t)
            if not det or det["stage"] != "CONFIRMED":
                continue
            en = float(o[t + 1])
            if en <= 0 or (en - c[t]) / c[t] > 0.025:
                continue
            stp, tgt = float(det["mid_stop"]), float(det["target"])
            ej = min(t + 1 + max_hold, len(c) - 1)
            ex, ex_j = float(c[ej]), ej
            for j in range(t + 1, ej + 1):
                if l[j] <= stp:
                    ex, ex_j = float(min(o[j], stp)), j
                    break
                if h[j] >= tgt:
                    ex, ex_j = (float(max(o[j], tgt)) if o[j] >= tgt else tgt), j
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

def build_ascending_triangle_report(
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
    order = {"CONFIRMED": 0, "EXTENDED": 1, "DEVELOPING": 2, "REJECTED": 3}
    rows = []
    for sym, df in processed.items():
        if _fund_state(fundamentals, sym) != "PASS":
            continue
        fd = fundamentals[sym]
        setup = find_latest_ascending_triangle(df)
        if setup:
            clean = sym.replace(".NS", "").replace(".BO", "")
            rows.append({
                "ticker": clean,
                "exchange": "BSE" if sym.endswith(".BO") else "NSE",
                "sector": DISPLAY_SECTORS.get(clean, sector_map.get(sym, "OTHER")),
                "rs_rank": int(round(float(ranks.get(sym, 50.0)))),
                "roe": round(float(fd.get("roe", 0.0)), 1),
                **setup,
            })
    rows.sort(key=lambda r: (order.get(r["stage"], 9), -r.get("quality_score", 0), abs(r["gap_to_top_pct"]), -r["rs_rank"]))
    conf = sum(1 for r in rows if r["stage"] == "CONFIRMED")
    dev = sum(1 for r in rows if r["stage"] == "DEVELOPING")
    rej = sum(1 for r in rows if r["stage"] == "REJECTED")
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Chart Patterns",
        "subcategory": "Ascending Triangle",
        "summary": {
            "total": len(rows),
            "confirmed": conf,
            "developing": dev,
            "rejected": rej,
            "near_breakout": dev,
            "fresh_breakout": conf,
        },
        "study": backtest_ascending_triangle_history(processed),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(TRI_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
