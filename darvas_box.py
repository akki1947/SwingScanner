import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

DARVAS_PATH = os.path.join("public", "darvas_box.json")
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

MIN_BOX_DAYS = 15
MAX_BOX_DAYS = 60
WICK_TOL = 0.0030
STOP_FRAC = 0.50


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

def find_latest_darvas_box(df: pd.DataFrame) -> dict | None:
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

    win_start = max(0, t - MAX_BOX_DAYS)
    win_end = t - 3
    if win_end <= win_start:
        return None
    top_idx = win_start + int(np.argmax(h[win_start:win_end]))
    box_days = t - top_idx
    if box_days < MIN_BOX_DAYS or box_days > MAX_BOX_DAYS:
        return None

    box_top = float(h[top_idx])
    if box_top < 0.92 * float(np.max(h[max(0, t - 251) : t + 1])):
        return None
    inner_h = h[top_idx + 1 : t]
    inner_c = c[top_idx:t]
    if len(inner_h) < 3 or float(np.max(inner_h)) > box_top * (1.0 + WICK_TOL):
        return None
    if float(np.max(inner_c)) > box_top * 1.001:
        return None

    box_floor = float(np.min(l[top_idx:t]))
    height = box_top - box_floor
    if box_floor <= 0 or height <= 0:
        return None

    prev_c = np.roll(c, 1)
    prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev_c), np.abs(l - prev_c)))
    atr14 = float(np.mean(tr[t - 13 : t + 1]))
    if atr14 <= 0 or not (1.5 <= height / atr14 <= 8.5):
        return None
    if _separated_touches(h[top_idx:t], box_top * 0.99, 3) < 2:
        return None
    mid_i = top_idx + max(1, (t - top_idx) // 2)
    if float(np.min(l[top_idx:mid_i])) > box_floor + 0.30 * height:
        return None
    if float(np.min(l[mid_i:t])) > box_floor + 0.30 * height:
        return None
    if float(np.mean(v[t - 10 : t])) > 0.85 * float(np.mean(v[top_idx:t])):
        return None

    avg_v20 = float(np.mean(v[t - 20 : t]))
    vol_ratio = float(v[t] / avg_v20) if avg_v20 > 0 else 1.0
    candle_pos = (lc - ll) / max(lh - ll, 1e-6)
    gap_pct = ((lc - box_top) / box_top) * 100.0

    last10_ratio = float(np.mean(v[t - 10 : t])) / max(float(np.mean(v[top_idx:t])), 1e-6)
    if 1.5 <= gap_pct <= 3.0 and vol_ratio >= 1.5 and candle_pos >= 0.65 and last10_ratio <= 0.85:
        stage, entry = ("CONFIRMED", round(lc, 2)) if ema20[t] > ema50[t] else ("DEVELOPING", round(box_top * 1.001, 2))
    elif 3.0 < gap_pct <= 6.0 and vol_ratio >= 1.5 and candle_pos >= 0.65 and last10_ratio <= 0.85:
        stage, entry = 'EXTENDED', round(lc, 2)
    elif (lh > box_top or h[t - 1] > box_top) and (lc < box_top or candle_pos < 0.50):
        stage, entry = "REJECTED", round(box_top * 1.001, 2)
    elif -3.5 <= gap_pct < 1.5 and lc >= box_floor + 0.50 * height:
        stage, entry = "DEVELOPING", round(box_top * 1.001, 2)
    else:
        return None

    mid_stop = round(box_floor + STOP_FRAC * height, 2)
    target = round(box_top + height, 2)
    risk_pct = ((entry - mid_stop) / entry) * 100.0
    reward_pct = ((target - entry) / entry) * 100.0
    if risk_pct <= 0.5 or reward_pct < 5.0:
        return None

    return {
        "stage": stage,
        "box_days": int(box_days),
        "close": round(lc, 2),
        "box_top": round(box_top, 2),
        "box_floor": round(box_floor, 2),
        "mid_stop": mid_stop,
        "entry": entry,
        "target": target,
        "box_height_pct": round((height / box_floor) * 100.0, 2),
        "gap_to_top_pct": round(gap_pct, 2),
        "risk_pct": round(risk_pct, 2),
        "reward_pct": round(reward_pct, 2),
        "rr_ratio": round(reward_pct / risk_pct, 2),
        "vol_ratio": round(vol_ratio, 2),
        "gap_open_pct": round(((float(o[t]) - float(c[t - 1])) / max(float(c[t - 1]), 1e-6)) * 100.0, 2) if "o" in locals() else 0.0,
        "quality_score": _quality_score(stage, round((height / box_floor) * 100.0, 2) if "height" in locals() else depth_pct, last10_ratio, vol_ratio, candle_pos),
        "box_start_date": str(df.index[top_idx])[:10],
        "box_end_date": str(df.index[t])[:10],
    }

def backtest_darvas_history(processed: dict[str, pd.DataFrame], max_hold: int = 25) -> dict:
    rets = []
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
        prev_c = np.roll(c, 1)
        prev_c[0] = c[0]
        tr = np.maximum(h - l, np.maximum(np.abs(h - prev_c), np.abs(l - prev_c)))
        atr14 = pd.Series(tr).rolling(14).mean().values
        v20 = pd.Series(v).shift(1).rolling(20).mean().values
        last_exit = -1
        for t in range(130, len(c) - 2):
            if t <= last_exit or np.isnan(atr14[t]) or np.isnan(v20[t]) or v20[t] <= 0:
                continue
            if not (c[t] > ema20[t] and c[t] > ema50[t] and ema50[t] > ema50[t - 5]):
                continue
            ws, we = max(0, t - MAX_BOX_DAYS), t - 3
            if we <= ws:
                continue
            ti = ws + int(np.argmax(h[ws:we]))
            bd = t - ti
            if bd < MIN_BOX_DAYS or bd > MAX_BOX_DAYS:
                continue
            bt = float(h[ti])
            if bt < 0.92 * float(np.max(h[max(0, t - 251) : t + 1])):
                continue
            ih, ic = h[ti + 1 : t], c[ti:t]
            if len(ih) < 3 or float(np.max(ih)) > bt * (1.0 + WICK_TOL) or float(np.max(ic)) > bt * 1.001:
                continue
            bf = float(np.min(l[ti:t]))
            ht = bt - bf
            if bf <= 0 or ht <= 0 or not (1.5 <= ht / atr14[t] <= 8.5):
                continue
            if _separated_touches(h[ti:t], bt * 0.99, 3) < 2:
                continue
            mi = ti + max(1, (t - ti) // 2)
            if float(np.min(l[ti:mi])) > bf + 0.30 * ht or float(np.min(l[mi:t])) > bf + 0.30 * ht:
                continue
            if float(np.mean(v[t - 10 : t])) > 0.85 * float(np.mean(v[ti:t])):
                continue
            gp = ((c[t] - bt) / bt) * 100.0
            cp = (c[t] - l[t]) / max(h[t] - l[t], 1e-6)
            if not (1.5 <= gp <= 3.0 and (v[t] / v20[t]) >= 1.5 and cp >= 0.65):
                continue
            en = float(o[t + 1])
            if en <= 0 or (en - c[t]) / c[t] > 0.025:
                continue
            stp, tgt = bf + STOP_FRAC * ht, bt + ht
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

def build_darvas_report(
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
        setup = find_latest_darvas_box(df)
        if setup:
            rows.append({
                "ticker": sym.replace(".NS", "").replace(".BO", ""),
                "exchange": "BSE" if sym.endswith(".BO") else "NSE",
                "sector": DISPLAY_SECTORS.get(sym.replace(".NS", "").replace(".BO", ""), sector_map.get(sym, "OTHER")),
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
        "subcategory": "Darvas Box",
        "summary": {
            "total": len(rows),
            "confirmed": conf,
            "developing": dev,
            "rejected": rej,
            "near_breakout": dev,
            "fresh_breakout": conf,
        },
        "study": backtest_darvas_history(processed),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(DARVAS_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
