import json, os, pickle, time
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR
from multi_year_flat_base import _load_or_fetch_5y, _to_weekly, ROUND_TRIP_COST

DECADE_CUP_PATH = os.path.join("public", "decade_cup_handle.json")

def _detect_decade_cup_at_bar(wdf: pd.DataFrame, t: int, fund_rec: dict | None, allow_developing: bool = False, nifty_w: pd.DataFrame | None = None) -> dict | None:
    if t < 84 or len(wdf) <= t:
        return None
    o = wdf["Open"].to_numpy(dtype=float)
    h = wdf["High"].to_numpy(dtype=float)
    l = wdf["Low"].to_numpy(dtype=float)
    c = wdf["Close"].to_numpy(dtype=float)
    v = wdf["Volume"].to_numpy(dtype=float)
    lc, lo = float(c[t]), float(o[t])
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
        nsub = nifty_w.loc[:wdf.index[t]]
        if len(nsub) >= 20:
            nc = nsub["Close"].to_numpy(dtype=float)
            if len(nc) >= 40 and not (float(nc[-1]) > float(np.nanmean(nc[-20:])) and float(np.nanmean(nc[-20:])) > float(np.nanmean(nc[-40:]))):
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
        pass

    w0 = max(0, t - 260)
    hi_5y = float(np.max(h[w0 : t + 1]))
    if lc < hi_5y * 0.93:
        return None

    # Handle window: 4 to 24 weeks prior to t
    h_start_min = max(w0 + 70, t - 24)
    h_start_max = t - 4
    if h_start_max <= h_start_min:
        return None
    right_slice = h[h_start_min : h_start_max + 1]
    right_hi = float(np.max(right_slice))
    right_idx = h_start_min + int(np.argmax(right_slice))
    handle_w = t - right_idx
    if handle_w < 4 or handle_w > 24:
        return None

    # Left lip peak: 70 to 260 weeks prior to right_idx
    left_end = right_idx - 68
    if left_end <= w0:
        return None
    left_slice = h[w0:left_end]
    left_hi = float(np.max(left_slice))
    left_idx = w0 + int(np.argmax(left_slice))
    cup_w = right_idx - left_idx
    total_w = t - left_idx
    if total_w < 68 or cup_w < 54 or abs(left_hi - hi_5y) / hi_5y > 0.06:
        return None
    if abs(right_hi - left_hi) / left_hi > 0.08:
        return None
    if float(np.max(c[left_idx + 1 : right_idx])) > max(left_hi, right_hi) * 1.03:
        return None

    # Rounded U-shaped cup check
    cup_l = l[left_idx + 1 : right_idx]
    cup_c = c[left_idx + 1 : right_idx]
    if len(cup_l) < 50:
        return None
    cup_low = float(np.min(cup_l))
    trough_rel = (int(np.argmin(cup_l)) + 1) / float(cup_w)
    if trough_rel < 0.20 or trough_rel > 0.80:
        return None
    cup_depth = (left_hi - cup_low) / left_hi
    if cup_depth < 0.18 or cup_depth > 0.52:
        return None
    mid_lvl = cup_low + 0.50 * (left_hi - cup_low)
    u_round_pct = float(np.mean(cup_c >= mid_lvl)) * 100.0
    if u_round_pct < 35.0:
        return None

    # Handle contraction in upper third + quiet volume
    handle_low = float(np.min(l[right_idx:t]))
    handle_depth = (right_hi - handle_low) / right_hi
    if handle_depth < 0.070 or handle_depth > 0.128:
        return None
    if handle_low < left_hi - 0.35 * (left_hi - cup_low):
        return None
    vol_cup = float(np.nanmean(v[left_idx:right_idx]))
    vol_hdl = float(np.nanmean(v[right_idx:t]))
    vol_dry_ratio = round(vol_hdl / max(vol_cup, 1.0), 2)
    if vol_dry_ratio > 1.05:
        return None

    pivot = round(max(right_hi, float(np.max(h[right_idx:t]))), 2)
    rvol_w = round(float(v[t] / avg_v10), 2)
    min_rv = 0.40 if t == len(wdf) - 1 else 1.10
    if lc > pivot and c[t - 1] <= pivot and lc > lo and rvol_w >= min_rv and ((lc - pivot) / atr10w) <= 1.2:
        stage = "CONFIRMED"
        sub_stage = "CUP & HANDLE BREAKOUT"
        entry_px = round(lc, 2)
    elif allow_developing and lc >= pivot * 0.945 and lc <= pivot and rvol_w >= 0.40:
        stage = "DEVELOPING"
        sub_stage = "HANDLE APEX COIL"
        entry_px = round(pivot * 1.001, 2)
    else:
        return None

    stop_px = round(max(handle_low - 0.4 * atr10w, entry_px * 0.87), 2)
    risk = entry_px - stop_px
    if risk <= 0 or (risk / entry_px) > 0.16:
        return None
    tp1_px = round(entry_px * 1.08, 2)
    tp2_px = round(max(entry_px * 1.20, pivot + 0.55 * (left_hi - cup_low)), 2)
    net_rr = round((((tp2_px - entry_px) / entry_px) - ROUND_TRIP_COST) / ((risk / entry_px) + ROUND_TRIP_COST), 2)
    if net_rr < 1.40:
        return None

    pts_span = min(25.0, (total_w / 156.0) * 25.0)
    pts_round = min(25.0, (u_round_pct / 65.0) * 25.0)
    pts_fund = min(25.0, max(18.0 if f_pass else 10.0, (roe * 0.6 + roce * 0.5)))
    pts_trig = min(25.0, 14.0 + min(11.0, rvol_w * 5.0))
    score = int(round(min(99.0, pts_span + pts_round + pts_fund + pts_trig)))
    if score < 65:
        return None

    return {
        "stage": stage,
        "sub_stage": sub_stage,
        "signal_score": score,
        "quality_score": score,
        "base_weeks": int(total_w),
        "base_years": round(total_w / 52.0, 1),
        "cup_weeks": int(cup_w),
        "handle_weeks": int(handle_w),
        "box_days": int(total_w * 5),
        "cup_depth_pct": round(cup_depth * 100.0, 1),
        "handle_depth_pct": round(handle_depth * 100.0, 1),
        "box_height_pct": round(cup_depth * 100.0, 1),
        "vol_dry_ratio": vol_dry_ratio,
        "cup_low": round(cup_low, 2),
        "handle_low": round(handle_low, 2),
        "box_top": pivot,
        "box_bottom": round(handle_low, 2),
        "close": round(lc, 2),
        "entry": entry_px,
        "mid_stop": stop_px,
        "tp1": tp1_px,
        "tp2": tp2_px,
        "target": tp2_px,
        "rr_ratio": net_rr,
        "rvol": rvol_w,
        "roe": round(roe, 1),
        "roce": round(roce, 1),
        "mcap_cr": round(mcap_cr, 0),
        "box_start_date": str(wdf.index[left_idx])[:10],
        "box_end_date": str(wdf.index[t])[:10],
    }

def backtest_decade_cup(weekly_map: dict[str, pd.DataFrame], fund_map: dict, nifty_w: pd.DataFrame | None = None) -> dict:
    trades = []
    for sym, wdf in sorted(weekly_map.items()):
        if sym.startswith("^") or len(wdf) < 98:
            continue
        fd = fund_map.get(sym, {}) if isinstance(fund_map, dict) else {}
        o = wdf["Open"].to_numpy(dtype=float)
        h = wdf["High"].to_numpy(dtype=float)
        l = wdf["Low"].to_numpy(dtype=float)
        c = wdf["Close"].to_numpy(dtype=float)
        last_exit = -1
        for t in range(84, len(c) - 13):
            if t <= last_exit:
                continue
            det = _detect_decade_cup_at_bar(wdf, t, fd, allow_developing=False, nifty_w=nifty_w)
            if not det:
                continue
            en = float(o[t + 1])
            piv = float(det["box_top"])
            if en < piv * 0.995 or (en - piv) / piv > 0.020:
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
            net = round((gross - ROUND_TRIP_COST) * 100.0, 2)
            trades.append({"date": str(wdf.index[t])[:10], "ticker": sym.replace(".NS", ""), "years": det["base_years"], "weeks": det["base_weeks"], "cup_depth": det["cup_depth_pct"], "hdl_depth": det["handle_depth_pct"], "entry": round(en, 2), "net": net})
            last_exit = ex_j
    if not trades:
        return {"trades": 0, "win_rate": 0.0, "avg_return_pct": 0.0, "profit_factor": 0.0, "cost_pct": 0.45, "samples": []}
    arr = np.array([x["net"] for x in trades], dtype=float)
    wins = arr[arr > 0]
    losses = arr[arr < 0]
    pf = round(float(np.sum(wins) / abs(np.sum(losses))), 2) if len(losses) > 0 else 99.0
    return {
        "trades": int(len(arr)),
        "win_rate": round(float(np.mean(arr > 0) * 100.0), 1),
        "avg_return_pct": round(float(np.mean(arr)), 2),
        "profit_factor": pf,
        "cost_pct": 0.45,
        "samples": sorted(trades, key=lambda x: x["date"]),
    }

def build_decade_cup_report(raw_map: dict[str, pd.DataFrame], fund_map: dict, sector_map: dict[str, str], updated_ist: str, session_mode: str) -> dict:
    raw5 = _load_or_fetch_5y(raw_map)
    weekly_map = {sym: _to_weekly(df) for sym, df in raw5.items() if df is not None and len(df) >= 400}
    weekly_map = {sym: w for sym, w in weekly_map.items() if len(w) >= 86}
    nifty_w = weekly_map.get("^NSEI")
    study = backtest_decade_cup(weekly_map, fund_map, nifty_w=nifty_w)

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
        det = _detect_decade_cup_at_bar(wdf, len(wdf) - 1, fd, allow_developing=True, nifty_w=nifty_w)
        if not det:
            continue
        clean = sym.replace(".NS", "").replace(".BO", "")
        det["ticker"] = clean
        det["exchange"] = "BSE" if sym.endswith(".BO") else "NSE"
        det["sector"] = sector_map.get(sym, "OTHER")
        det["rs_rank"] = int(rs_ranks.get(sym, 80))
        det["pattern"] = "Decade Cup & Handle"
        setups.append(det)

    setups.sort(key=lambda x: (0 if x["stage"] == "CONFIRMED" else 1, -x["signal_score"], -x["base_weeks"]))
    conf = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    dev = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Strategic Scan",
        "subcategory": "Decade Cup & Handle",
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
    with open(DECADE_CUP_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
