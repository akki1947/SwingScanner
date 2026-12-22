import json, os, pickle, time
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR
from multi_year_flat_base import _load_or_fetch_5y, _to_weekly, ROUND_TRIP_COST

MY_ASC_BASE_PATH = os.path.join("public", "multi_year_asc_base.json")

def _detect_my_asc_base_at_bar(wdf: pd.DataFrame, t: int, fund_rec: dict | None, allow_developing: bool = False, nifty_w: pd.DataFrame | None = None) -> dict | None:
    if t < 68 or len(wdf) <= t:
        return None
    o = wdf["Open"].to_numpy(dtype=float)
    h = wdf["High"].to_numpy(dtype=float)
    l = wdf["Low"].to_numpy(dtype=float)
    c = wdf["Close"].to_numpy(dtype=float)
    v = wdf["Volume"].to_numpy(dtype=float)
    lc, lo, lh, ll = float(c[t]), float(o[t]), float(h[t]), float(l[t])
    if lc < MIN_PRICE_INR:
        return None
    avg_v10 = float(np.nanmean(v[max(0, t - 10) : t]))
    if avg_v10 <= 0 or (lc * (avg_v10 / 5.0)) < MIN_TURNOVER_INR:
        return None
    sma20w = float(np.nanmean(c[t - 19 : t + 1]))
    sma40w = float(np.nanmean(c[t - 39 : t + 1]))
    if not (lc > sma20w and sma20w > sma40w):
        return None
    if nifty_w is not None and not nifty_w.empty:
        dt_cur = wdf.index[t]
        nsub = nifty_w.loc[:dt_cur]
        if len(nsub) >= 20:
            nc = nsub["Close"].to_numpy(dtype=float)
            if float(nc[-1]) <= float(np.nanmean(nc[-20:])):
                return None
    prev_c = np.roll(c[: t + 1], 1); prev_c[0] = c[0]
    tr = np.maximum(h[: t + 1] - l[: t + 1], np.maximum(np.abs(h[: t + 1] - prev_c), np.abs(l[: t + 1] - prev_c)))
    atr10w = float(np.nanmean(tr[-10:]))
    if atr10w <= 0:
        return None

    roe = float(fund_rec.get("roe") or 0.0) if isinstance(fund_rec, dict) else 0.0
    roce = float(fund_rec.get("roce") or 0.0) if isinstance(fund_rec, dict) else 0.0
    mcap_cr = float(fund_rec.get("mcap_cr") or 0.0) if isinstance(fund_rec, dict) else 0.0
    f_pass = bool(fund_rec.get("pass", False)) if isinstance(fund_rec, dict) else False
    if isinstance(fund_rec, dict) and fund_rec:
        if mcap_cr > 0 and mcap_cr < 1000.0:
            return None
        if roe < 12.0 and roce < 14.0 and not f_pass:
            return None

    w0 = max(0, t - 260)
    hi_5y = float(np.max(h[w0 : t + 1]))
    if lc < hi_5y * 0.94:
        return None
    early_end = t - 65
    if early_end <= w0:
        return None
    early_hi = float(np.max(h[w0:early_end]))
    early_idx = w0 + int(np.argmax(h[w0:early_end]))
    span_w = t - early_idx
    if span_w < 65 or abs(early_hi - hi_5y) / hi_5y > 0.05:
        return None
    if float(np.max(c[early_idx + 1 : t])) > early_hi * 1.045:
        return None

    seg_len = span_w // 3
    if seg_len < 14:
        return None
    l1 = float(np.min(l[early_idx : early_idx + seg_len]))
    l2 = float(np.min(l[early_idx + seg_len : early_idx + 2 * seg_len]))
    l3 = float(np.min(l[early_idx + 2 * seg_len : t]))
    depth = (early_hi - l1) / early_hi
    if depth < 0.14 or depth > 0.48:
        return None
    if not (l2 > l1 * 1.02 and l3 > l2 * 1.02 and l3 >= early_hi * 0.80):
        return None
    stair_pct = ((l3 - l1) / early_hi) * 100.0

    rvol_w = round(float(v[t] / avg_v10), 2)
    gap_to_ceil = ((lc - early_hi) / early_hi) * 100.0
    min_rv = 0.40 if t == len(wdf) - 1 else 1.10
    if lc > early_hi and c[t - 1] <= early_hi and lc > lo and rvol_w >= min_rv and ((lc - early_hi) / atr10w) <= 1.2:
        stage = "CONFIRMED"
        sub_stage = "ASCENDING BASE BREAKOUT"
        entry_px = round(lc, 2)
    elif allow_developing and lc >= early_hi * 0.945 and lc <= early_hi and rvol_w >= 0.40:
        stage = "DEVELOPING"
        sub_stage = "HIGHER-LOW APEX COIL"
        entry_px = round(early_hi * 1.001, 2)
    else:
        return None

    stop_px = round(max(l3 * 0.985, entry_px * 0.86), 2)
    risk = entry_px - stop_px
    if risk <= 0 or (risk / entry_px) > 0.18:
        return None
    tp1_px = round(entry_px * 1.08, 2)
    tp2_px = round(max(entry_px * 1.20, early_hi + 0.50 * (early_hi - l1)), 2)
    net_rr = round((((tp2_px - entry_px) / entry_px) - ROUND_TRIP_COST) / ((risk / entry_px) + ROUND_TRIP_COST), 2)
    if net_rr < 1.35:
        return None

    pts_span = min(25.0, (span_w / 140.0) * 25.0)
    pts_stair = min(25.0, (stair_pct / 18.0) * 25.0)
    pts_fund = min(25.0, max(18.0 if f_pass else 10.0, (roe * 0.6 + roce * 0.5)))
    pts_trig = min(25.0, 14.0 + min(11.0, rvol_w * 5.0))
    score = int(round(min(99.0, pts_span + pts_stair + pts_fund + pts_trig)))
    if score < 65:
        return None

    return {
        "stage": stage,
        "sub_stage": sub_stage,
        "signal_score": score,
        "quality_score": score,
        "base_weeks": int(span_w),
        "base_years": round(span_w / 52.0, 1),
        "box_days": int(span_w * 5),
        "base_depth_pct": round(depth * 100.0, 1),
        "box_height_pct": round(depth * 100.0, 1),
        "staircase_pct": round(stair_pct, 1),
        "low_1": round(l1, 2),
        "low_2": round(l2, 2),
        "low_3": round(l3, 2),
        "box_top": round(early_hi, 2),
        "box_bottom": round(l3, 2),
        "close": round(lc, 2),
        "entry": entry_px,
        "mid_stop": stop_px,
        "tp1": tp1_px,
        "tp2": tp2_px,
        "target": tp2_px,
        "rr_ratio": net_rr,
        "rvol": rvol_w,
        "gap_to_ceil_pct": round(gap_to_ceil, 2),
        "roe": round(roe, 1),
        "roce": round(roce, 1),
        "mcap_cr": round(mcap_cr, 0),
        "box_start_date": str(wdf.index[early_idx])[:10],
        "box_end_date": str(wdf.index[t])[:10],
    }

def backtest_my_asc_base(weekly_map: dict[str, pd.DataFrame], fund_map: dict, nifty_w: pd.DataFrame | None = None) -> dict:
    rets = []
    for sym, wdf in weekly_map.items():
        if sym.startswith("^") or len(wdf) < 82:
            continue
        fd = fund_map.get(sym, {}) if isinstance(fund_map, dict) else {}
        o = wdf["Open"].to_numpy(dtype=float)
        h = wdf["High"].to_numpy(dtype=float)
        l = wdf["Low"].to_numpy(dtype=float)
        c = wdf["Close"].to_numpy(dtype=float)
        last_exit = -1
        for t in range(68, len(c) - 13):
            if t <= last_exit:
                continue
            det = _detect_my_asc_base_at_bar(wdf, t, fd, allow_developing=False, nifty_w=nifty_w)
            if not det:
                continue
            en = float(o[t + 1])
            ceil_px = float(det["box_top"])
            if en < ceil_px * 0.995 or (en - ceil_px) / ceil_px > 0.018:
                continue
            stp, tgt = float(det["mid_stop"]), float(det["tp2"])
            ej = min(t + 12, len(c) - 1)
            ex, ex_j, cur_stp, bh_flag, part_px = float(c[ej]), ej, stp, False, en * 1.08
            for j in range(t + 1, ej + 1):
                if l[j] <= cur_stp:
                    ex, ex_j = float(min(o[j], cur_stp)), j
                    break
                if not bh_flag and h[j] >= part_px:
                    bh_flag = True
                    cur_stp = max(cur_stp, en * 1.01)
                if h[j] >= tgt:
                    ex, ex_j = (float(max(o[j], tgt)) if o[j] >= tgt else tgt), j
                    break
            gross = (0.5 * ((part_px - en) / en) + 0.5 * ((ex - en) / en)) if bh_flag else ((ex - en) / en)
            rets.append((gross - ROUND_TRIP_COST) * 100.0)
            last_exit = ex_j
    if not rets:
        return {"trades": 0, "win_rate": 0.0, "avg_return_pct": 0.0, "profit_factor": 0.0, "cost_pct": 0.45}
    arr = np.array(rets, dtype=float)
    wins = arr[arr > 0]
    losses = arr[arr < 0]
    pf = round(float(np.sum(wins) / abs(np.sum(losses))), 2) if len(losses) > 0 else 99.0
    return {
        "trades": int(len(arr)),
        "win_rate": round(float(np.mean(arr > 0) * 100.0), 1),
        "avg_return_pct": round(float(np.mean(arr)), 2),
        "profit_factor": pf,
        "cost_pct": 0.45,
    }

def build_my_asc_base_report(raw_map: dict[str, pd.DataFrame], fund_map: dict, sector_map: dict[str, str], updated_ist: str, session_mode: str) -> dict:
    raw5 = _load_or_fetch_5y(raw_map)
    weekly_map = {sym: _to_weekly(df) for sym, df in raw5.items() if df is not None and len(df) >= 400}
    weekly_map = {sym: w for sym, w in weekly_map.items() if len(w) >= 70}
    nifty_w = weekly_map.get("^NSEI")
    study = backtest_my_asc_base(weekly_map, fund_map, nifty_w=nifty_w)

    rs_raw = {}
    for sym, w in weekly_map.items():
        if not sym.startswith("^") and len(w) >= 53:
            c = w["Close"].to_numpy(dtype=float)
            if c[-53] > 0:
                rs_raw[sym] = (c[-1] / c[-53]) - 1.0
    rs_ranks = (pd.Series(rs_raw).rank(pct=True) * 98.0 + 1.0).round().astype(int).to_dict() if rs_raw else {}

    setups = []
    for sym, wdf in weekly_map.items():
        if sym.startswith("^"):
            continue
        fd = fund_map.get(sym, {}) if isinstance(fund_map, dict) else {}
        det = _detect_my_asc_base_at_bar(wdf, len(wdf) - 1, fd, allow_developing=True, nifty_w=nifty_w)
        if not det:
            continue
        clean = sym.replace(".NS", "").replace(".BO", "")
        det["ticker"] = clean
        det["exchange"] = "BSE" if sym.endswith(".BO") else "NSE"
        det["sector"] = sector_map.get(sym, "OTHER")
        det["rs_rank"] = int(rs_ranks.get(sym, 80))
        det["pattern"] = "Multi-Year Ascending Base"
        setups.append(det)

    setups.sort(key=lambda x: (0 if x["stage"] == "CONFIRMED" else 1, -x["signal_score"], -x["base_weeks"]))
    conf = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    dev = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Strategic Scan",
        "subcategory": "Multi-Year Ascending Base",
        "summary": {
            "total": len(setups),
            "confirmed": conf,
            "developing": dev,
            "near_breakout": dev,
            "fresh_breakout": conf,
        },
        "study": study,
        "setups": setups,
    }
    os.makedirs("public", exist_ok=True)
    with open(MY_ASC_BASE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
