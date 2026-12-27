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



def _scan_authentic_box(o, h, l, c, v, ema20, ema50, atr14, v20, t: int, rs_rank: float, nifty_c, min_w: int = 35, max_w: int = 85, max_dp: float = 13.5, tgt_mult: float = 1.15) -> dict | None:
    if t < 205 or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0:
        return None
    lc, lo, lh, ll = float(c[t]), float(o[t]), float(h[t]), float(l[t])
    atr = float(atr14[t])
    cs = pd.Series(c[: t + 1])
    ema8_v = float(cs.ewm(span=8, adjust=False).mean().iloc[-1])
    ema21_v = float(cs.ewm(span=21, adjust=False).mean().iloc[-1])
    sma200_s = cs.rolling(200).mean()
    sma200_now = float(sma200_s.iloc[-1])
    sma200_prev = float(sma200_s.iloc[-11]) if len(sma200_s) >= 211 else sma200_now
    if np.isnan(sma200_now) or np.isnan(sma200_prev):
        return None
    if not (lc > ema8_v and ema8_v > ema21_v and ema21_v > ema50[t] and ema50[t] > sma200_now and sma200_now >= sma200_prev):
        return None
    if ((ema21_v - ema50[t]) / max(ema50[t], 1e-6)) > 0.07:
        return None
    if nifty_c is not None and len(nifty_c) > t and t >= 63 and c[t - 63] > 0 and nifty_c[t - 63] > 0:
        if float(nifty_c[t]) < float(np.nanmean(nifty_c[t - 49 : t + 1])) * 0.995:
            return None
        if ((lc / c[t - 63]) - 1.0) <= ((float(nifty_c[t]) / float(nifty_c[t - 63])) - 1.0) + 0.1:
            return None
    vol_ratio = float(v[t] / v20[t])
    cpos = (lc - ll) / max(lh - ll, 1e-6)

    best = None
    for win in range(min_w, min(max_w, t - 40) + 1, 2):
        st_i = t - win
        sh, sl, sc, sv = h[st_i:t], l[st_i:t], c[st_i:t], v[st_i:t]
        pk_rel = int(np.argmax(sh))
        if pk_rel > int(win * 0.45):
            continue
        btop, bflr = float(sh[pk_rel]), float(np.min(sl))
        depth = btop - bflr
        dpct = (depth / btop) * 100.0
        if dpct < 6.0 or dpct > max_dp or float(np.max(sc)) > btop * 1.002:
            continue
        if _separated_touches(sh, btop * 0.992, 7) < 2:
            continue
        half = win // 2
        if float(np.min(sl[half:])) <= bflr * 1.002:
            continue
        last10_ratio = float(np.mean(sv[-10:])) / max(float(np.mean(sv)), 1e-6)
        if last10_ratio > 0.82:
            continue
        if ((float(np.max(sh[-10:])) - float(np.min(sl[-10:]))) / btop) * 100.0 > 6.5:
            continue
        diffs = np.diff(sc); vt = sv[1:]; rt = diffs / np.maximum(1e-6, sc[:-1])
        dvp = float(np.nansum(vt * rt)) / max(1e-6, float(np.nansum(vt * np.abs(rt))))
        gp = ((lc - btop) / btop) * 100.0
        if 0.50 <= gp <= 4.0 and (lc - btop) <= 1.8 * atr and vol_ratio >= 1.6 and cpos >= 0.65 and lc > lo:
            stage, entry = "CONFIRMED", round(lc, 2)
        elif -3.0 <= gp < 0.50 and lc >= bflr + 0.50 * depth:
            stage, entry = "DEVELOPING", round(btop * 1.001, 2)
        else:
            continue
        stp = round(max(bflr + 0.25 * depth, btop - 2.3 * atr), 2)
        tgt = round(btop + tgt_mult * depth, 2)
        risk_pct = ((entry - stp) / entry) * 100.0
        reward_pct = ((tgt - entry) / entry) * 100.0
        net_rr = (reward_pct - 0.45) / (risk_pct + 0.45) if risk_pct > 0.5 else 0.0
        if risk_pct <= 0.5 or net_rr < 1.05:
            continue
        best = {
            "stage": stage,
            "box_days": int(win),
            "close": round(lc, 2),
            "box_top": round(btop, 2),
            "box_floor": round(bflr, 2),
            "mid_stop": stp,
            "entry": entry,
            "target": tgt,
            "box_height_pct": round(dpct, 2),
            "gap_to_top_pct": round(gp, 2),
            "risk_pct": round(risk_pct, 2),
            "reward_pct": round(reward_pct, 2),
            "rr_ratio": round(net_rr, 2),
            "vol_ratio": round(vol_ratio, 2),
            "gap_open_pct": round(((lo - float(c[t - 1])) / max(float(c[t - 1]), 1e-6)) * 100.0, 2),
            "quality_score": _quality_score(stage, dpct, last10_ratio, vol_ratio, cpos, rs_rank, dvp),
            "start_idx": st_i,
        }
        break
    return best

def _detect_flat_base_at_bar(o, h, l, c, v, ema20, ema50, atr14, v20, t: int, rs_rank: float = 50.0, nifty_c=None) -> dict | None:
    return _scan_authentic_box(o, h, l, c, v, ema20, ema50, atr14, v20, t, rs_rank, nifty_c, 35, 85, 13.5, 1.15)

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

def backtest_flat_base_history(processed: dict[str, pd.DataFrame], fundamentals: dict | None = None, max_hold: int = 30) -> dict:
    import pickle
    bt_map = processed
    if os.path.exists("ohlcv_5y_cache.pkl"):
        try:
            bt_map = pickle.load(open("ohlcv_5y_cache.pkl", "rb"))
        except Exception:
            bt_map = processed
    rets = []
    nifty_df = bt_map.get("^NSEI")
    nifty_c = _col(nifty_df, ("close", "Close")) if nifty_df is not None else None
    for sym, df in bt_map.items():
        if sym.startswith("^") or df is None or len(df) < 260:
            continue
        if isinstance(fundamentals, dict):
            finfo = fundamentals.get(sym, {})
            if _fund_state(fundamentals, sym) != "PASS" or float(finfo.get("mcap_cr", 0) or 0) < 3000.0:
                continue
            if float(finfo.get("roe", 0) or 0) < 12.0 and float(finfo.get("roce", 0) or 0) < 14.0:
                continue
        prepped = _prep(df)
        if prepped is None:
            continue
        o, h, l, c, v, vcol, ema20, ema50, atr14, v20 = prepped
        last_exit = -1
        for t in range(220, len(c) - max_hold - 1):
            if t <= last_exit or float(c[t]) < MIN_PRICE_INR:
                continue
            if vcol in ("volume", "Volume", "vol") and float(np.mean(c[t - 19 : t + 1] * v[t - 19 : t + 1])) < MIN_TURNOVER_INR:
                continue
            det = _detect_flat_base_at_bar(o, h, l, c, v, ema20, ema50, atr14, v20, t, 80.0, nifty_c)
            if not det or det["stage"] != "CONFIRMED":
                continue
            en = float(o[t + 1])
            if en < float(det["box_top"]) * 0.998 or (en - c[t]) / c[t] > 0.025:
                continue
            stp, tgt = float(det["mid_stop"]), float(det["target"])
            ej = min(t + 1 + max_hold, len(c) - 1)
            ex, ex_j, cur_stp, booked_half, part_px = float(c[ej]), ej, stp, False, en * 1.045
            for j in range(t + 1, ej + 1):
                if l[j] <= cur_stp:
                    ex, ex_j = float(min(o[j], cur_stp)), j
                    break
                if not booked_half and h[j] >= part_px:
                    booked_half = True
                    cur_stp = max(cur_stp, en * 1.006)
                if h[j] >= tgt:
                    ex, ex_j = (float(max(o[j], tgt)) if o[j] >= tgt else float(tgt)), j
                    break
            gross = (0.5 * ((part_px - en) / en) + 0.5 * ((ex - en) / en)) if booked_half else ((ex - en) / en)
            rets.append(gross - ROUND_TRIP_COST)
            last_exit = ex_j
    if not rets:
        return {"trades": 0, "win_rate": 0.0, "avg_return_pct": 0.0, "avg_net_pct": 0.0, "cost_pct": 0.45}
    arr = np.array(rets, dtype=float)
    avg_v = round(float(np.mean(arr) * 100.0), 2)
    return {
        "trades": int(len(arr)),
        "win_rate": round(float(np.mean(arr > 0) * 100.0), 1),
        "avg_return_pct": avg_v,
        "avg_net_pct": avg_v,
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
        "study": backtest_flat_base_history(processed, fundamentals=fundamentals),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(FLAT_BASE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
