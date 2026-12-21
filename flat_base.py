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
    if not isinstance(rec, dict) or "pass" not in rec or rec["pass"] is None:
        return "UNKNOWN"
    return "PASS" if rec["pass"] is True else "FAIL"

def _quality_score(stage: str, depth_pct: float, last10_ratio: float, vol_ratio: float, candle_pos: float, rs_rank: float = 50.0, dvp: float = 0.0) -> int:
    tight = max(0.0, min(1.0, (16.0 - depth_pct) / 12.0)) * 28.0
    contr = max(0.0, min(1.0, (1.05 - last10_ratio) / 0.50)) * 18.0
    rs_pts = max(0.0, min(1.0, rs_rank / 100.0)) * 24.0
    dvp_pts = max(0.0, min(1.0, (dvp + 0.10) / 0.50)) * 10.0
    brk = (max(0.0, min(1.0, (vol_ratio - 0.8) / 1.7)) * 0.55 + max(0.0, min(1.0, candle_pos)) * 0.45) * 20.0
    if stage == "DEVELOPING":
        score = tight * 1.15 + contr * 1.15 + rs_pts + dvp_pts + brk * 0.45
    else:
        score = tight * 0.85 + contr * 0.80 + rs_pts + dvp_pts + brk * 1.25
    return int(round(max(0.0, min(100.0, score))))

def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return df[name].astype(float).values
    return None

def _prep(df: pd.DataFrame):
    o = _col(df, ("open", "Open"))
    h = _col(df, ("high", "High"))
    l = _col(df, ("low", "Low"))
    c = _col(df, ("close", "Close"))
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

def _detect_flat_base_at_bar(o, h, l, c, v, ema20, ema50, atr14, v20, t: int, rs_rank: float = 50.0, nifty_c=None) -> dict | None:
    if t < 140 or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0:
        return None
    lc, lh, ll = float(c[t]), float(h[t]), float(l[t])
    if not (lc > ema20[t] and lc > ema50[t] and ema50[t] > ema50[t - 5]):
        return None
    if ((c[t] / c[t - 63]) - 1.0) <= 0.0:
        return None
    if nifty_c is not None and len(nifty_c) > t and t >= 63 and c[t - 63] > 0 and nifty_c[t - 63] > 0:
        if ((lc / c[t - 63]) - 1.0) <= ((float(nifty_c[t]) / float(nifty_c[t - 63])) - 1.0):
            return None
    hi252 = float(np.max(h[max(0, t - 251) : t + 1]))
    vol_ratio = float(v[t] / v20[t])
    candle_pos = (lc - ll) / max(lh - ll, 1e-6)
    atr = float(atr14[t])
    best_key = None
    best_out = None
    for win in range(MIN_BASE_DAYS, min(MAX_BASE_DAYS, t - 2) + 1):
        start = t - win
        if start < 65:
            continue
        seg_h, seg_l, seg_c, seg_v = h[start:t], l[start:t], c[start:t], v[start:t]
        base_top = float(np.max(seg_h))
        base_floor = float(np.min(seg_l))
        if base_top <= 0 or base_floor <= 0 or base_top < 0.92 * hi252:
            continue
        depth = base_top - base_floor
        depth_pct = (depth / base_top) * 100.0
        if depth_pct < 4.0 or depth_pct > MAX_DEPTH_PCT or (depth / atr) > 6.5:
            continue
        if _separated_touches(seg_h, base_top * 0.99, 3) < 2:
            continue
        prior_lo = float(np.min(l[max(0, start - 63) : start + 1]))
        if ((base_top - prior_lo) / max(prior_lo, 1e-6)) * 100.0 < 15.0:
            continue
        if float(np.mean(seg_c >= base_floor + 0.50 * depth)) < 0.60:
            continue
        last10_ratio = float(np.mean(v[t - 10 : t])) / max(float(np.mean(seg_v)), 1e-6)
        if last10_ratio > 0.88:
            continue
        diffs = np.diff(seg_c)
        vt = seg_v[1:]
        rt = diffs / np.maximum(1e-6, seg_c[:-1])
        dvp = float(np.nansum(vt * rt)) / max(1e-6, float(np.nansum(vt * np.abs(rt))))
        if dvp < 0.0:
            continue
        gap_pct = ((lc - base_top) / base_top) * 100.0
        if 0.75 <= gap_pct <= 4.0 and (lc - base_top) / atr <= 1.8 and vol_ratio >= 1.50 and candle_pos >= 0.65 and lc > float(o[t]):
            stage, entry = ("CONFIRMED", round(lc, 2)) if ema20[t] > ema50[t] else ("DEVELOPING", round(base_top * 1.001, 2))
        elif 4.5 < gap_pct <= 7.0 and vol_ratio >= 1.35 and candle_pos >= 0.60:
            stage, entry = "EXTENDED", round(lc, 2)
        elif (lh > base_top or h[t - 1] > base_top) and (lc < base_top or candle_pos < 0.50):
            stage, entry = "REJECTED", round(base_top * 1.001, 2)
        elif -3.0 <= gap_pct < 0.75 and lc >= base_floor + 0.50 * depth:
            stage, entry = "DEVELOPING", round(base_top * 1.001, 2)
        else:
            continue
        stop = round(max(base_floor * 0.995, base_top - 1.6 * atr), 2)
        target = round(base_top + 0.85 * depth, 2)
        risk_pct = ((entry - stop) / entry) * 100.0
        reward_pct = ((target - entry) / entry) * 100.0
        net_rr = (reward_pct - 0.45) / (risk_pct + 0.45) if risk_pct > 0.5 else 0.0
        if risk_pct <= 0.5 or net_rr < 1.40:
            continue
        key = (depth_pct, win)
        if best_key is None or key < best_key:
            best_key = key
            best_out = {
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
                "rr_ratio": round(net_rr, 2),
                "vol_ratio": round(vol_ratio, 2),
                "gap_open_pct": round(((float(o[t]) - float(c[t - 1])) / max(float(c[t - 1]), 1e-6)) * 100.0, 2),
                "quality_score": _quality_score(stage, depth_pct, last10_ratio, vol_ratio, candle_pos, rs_rank, dvp),
                "start_idx": start,
            }
    return best_out

def find_latest_flat_base(df: pd.DataFrame, rs_rank: float = 50.0, nifty_c=None) -> dict | None:
    if df is None or len(df) < 145:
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
    det = _detect_flat_base_at_bar(o, h, l, c, v, ema20, ema50, atr14, v20, t, rs_rank, nifty_c)
    if not det:
        return None
    si = det.pop("start_idx")
    det["box_start_date"] = str(df.index[si])[:10]
    det["box_end_date"] = str(df.index[t])[:10]
    return det

def backtest_flat_base_history(processed: dict[str, pd.DataFrame], max_hold: int = 25) -> dict:
    rets = []
    nifty_df = processed.get('^NSEI')
    nifty_c = _col(nifty_df, ('close', 'Close')) if nifty_df is not None else None
    for sym, df in processed.items():
        if sym.startswith("^"): continue
        if sym.startswith("^") or df is None or len(df) < 160:
            continue
        prepped = _prep(df)
        if prepped is None:
            continue
        o, h, l, c, v, vcol, ema20, ema50, atr14, v20 = prepped
        last_exit = -1
        for t in range(200, len(c) - max_hold - 1):
            if t <= last_exit or float(c[t]) < MIN_PRICE_INR:
                continue
            if vcol in ("volume", "Volume", "vol") and float(np.mean(c[t - 19 : t + 1] * v[t - 19 : t + 1])) < MIN_TURNOVER_INR:
                continue
            det = _detect_flat_base_at_bar(o, h, l, c, v, ema20, ema50, atr14, v20, t, 50.0, nifty_c)
            if not det or det["stage"] != "CONFIRMED":
                continue
            en = float(o[t + 1])
            if en < float(det["box_top"]) * 0.998 or (en - c[t]) / c[t] > 0.025:
                continue
            stp, tgt = float(det["mid_stop"]), float(det["target"])
            ej = min(t + 1 + max_hold, len(c) - 1)
            ex, ex_j, cur_stp, booked_half, part_px = float(c[ej]), ej, stp, False, en * 1.04
            for j in range(t + 1, ej + 1):
                if l[j] <= cur_stp:
                    ex, ex_j = float(min(o[j], cur_stp)), j
                    break
                if not booked_half and h[j] >= part_px:
                    booked_half = True
                    cur_stp = max(cur_stp, en * 1.006)
                if h[j] >= tgt:
                    ex, ex_j = (float(max(o[j], tgt)) if o[j] >= tgt else tgt), j
                    break
            gross = (0.5 * ((part_px - en) / en) + 0.5 * ((ex - en) / en)) if booked_half else ((ex - en) / en)
            rets.append(gross - ROUND_TRIP_COST)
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

def build_flat_base_report(processed, fundamentals, sector_map, updated_ist, session_mode) -> dict:
    nifty_df = processed.get('^NSEI')
    nifty_c = _col(nifty_df, ('close', 'Close')) if nifty_df is not None else None
    r63 = {}
    for s, d in processed.items():
        if not s.startswith("^") and d is not None and not d.empty:
            if "ret63" in d.columns:
                r63[s] = float(d["ret63"].iloc[-1])
            else:
                cc = _col(d, ("close", "Close"))
                if cc is not None and len(cc) >= 64 and cc[-64] > 0:
                    r63[s] = (cc[-1] - cc[-64]) / cc[-64]
    ranks = pd.Series(r63).rank(pct=True) * 100.0 if r63 else pd.Series(dtype=float)
    order = {"CONFIRMED": 0, "EXTENDED": 1, "DEVELOPING": 2, "REJECTED": 3}
    rows = []
    for sym, df in processed.items():
        if sym.startswith("^"): continue
        if _fund_state(fundamentals, sym) != "PASS":
            continue
        fd = fundamentals[sym]
        rs_rk = float(ranks.get(sym, 50.0))
        setup = find_latest_flat_base(df, rs_rk, nifty_c)
        if setup:
            clean = sym.replace(".NS", "").replace(".BO", "")
            rows.append({
                "ticker": clean,
                "exchange": "BSE" if sym.endswith(".BO") else "NSE",
                "sector": DISPLAY_SECTORS.get(clean, sector_map.get(sym, "OTHER")),
                "rs_rank": int(round(rs_rk)),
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
        "subcategory": "Flat Base",
        "summary": {"total": len(rows), "confirmed": conf, "developing": dev, "rejected": rej, "near_breakout": dev, "fresh_breakout": conf},
        "study": backtest_flat_base_history(processed),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(FLAT_BASE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
