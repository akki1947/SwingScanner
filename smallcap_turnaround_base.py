import json, os, pickle, time
import numpy as np
import pandas as pd
from multi_year_flat_base import _load_or_fetch_5y, _to_weekly, ROUND_TRIP_COST
from universe import _fetch_csv_rows

SMALLCAP_TB_PATH = os.path.join("public", "smallcap_turnaround_base.json")
MIN_SC_PRICE = 50.0
MIN_SC_TURNOVER = 1e6
MIN_SC_MCAP = 100.0
MAX_SC_MCAP = 4000.0

def _get_n500_set() -> set[str]:
    rows = _fetch_csv_rows("N500_A") or _fetch_csv_rows("N500_B")
    return {f"{r['Symbol'].strip()}.NS" for r in rows if r.get("Symbol") and (r.get("Series") or "EQ").strip() == "EQ"}

N500_SET = _get_n500_set()

def _detect_smallcap_tb_at_bar(wdf: pd.DataFrame, t: int, fund_rec: dict | None, allow_developing: bool = False, nifty_w: pd.DataFrame | None = None) -> dict | None:
    if t < 56 or len(wdf) <= t:
        return None
    o = wdf["Open"].to_numpy(dtype=float)
    h = wdf["High"].to_numpy(dtype=float)
    l = wdf["Low"].to_numpy(dtype=float)
    c = wdf["Close"].to_numpy(dtype=float)
    v = wdf["Volume"].to_numpy(dtype=float)
    lc, lo = float(c[t]), float(o[t])
    if lc < MIN_SC_PRICE:
        return None
    avg_v20 = float(np.nanmean(v[max(0, t - 20) : t]))
    if avg_v20 <= 0 or (lc * (avg_v20 / 5.0)) < MIN_SC_TURNOVER:
        return None
    sma20w = float(np.nanmean(c[t - 19 : t + 1]))
    sma40w = float(np.nanmean(c[t - 39 : t + 1]))
    if not (lc > sma20w and sma20w >= sma40w * 0.97):
        return None
    # Flat compressed moving averages prior to awakening (Stage-1 -> Stage-2)
    if abs(sma20w - sma40w) / max(sma40w, 1e-6) > 0.14:
        return None
    if nifty_w is not None and not nifty_w.empty:
        nsub = nifty_w.loc[:wdf.index[t]]
        if len(nsub) >= 20:
            nc = nsub["Close"].to_numpy(dtype=float)
            if float(nc[-1]) <= float(np.nanmean(nc[-20:])):
                return None

    prev_c = np.roll(c[: t + 1], 1); prev_c[0] = c[0]
    tr = np.maximum(h[: t + 1] - l[: t + 1], np.maximum(np.abs(h[: t + 1] - prev_c), np.abs(l[: t + 1] - prev_c)))
    atr10w = float(np.nanmean(tr[-10:]))
    if atr10w <= 0:
        return None

    raw_mcap = float(fund_rec.get("mcap_cr") or 0.0) if isinstance(fund_rec, dict) else 0.0
    mcap_cr = round(raw_mcap * (lc / max(float(c[-1]), 1e-6)), 1) if raw_mcap > 0 else 0.0
    roe = float(fund_rec.get("roe") or 0.0) if isinstance(fund_rec, dict) else 0.0
    roce = float(fund_rec.get("roce") or 0.0) if isinstance(fund_rec, dict) else 0.0
    if mcap_cr < MIN_SC_MCAP or mcap_cr >= MAX_SC_MCAP:
        return None
    if (roe > 0 or roce > 0) and roce < 12.0 and roe < 10.0:
        return None
    hi_5y = float(np.max(h[max(0, t - 260) : t + 1]))
    if lc < hi_5y * 0.75:
        return None

    # Multi-year dormant sideways box (52 to 208 weeks = 1.0 to 4.0 years)
    best_box = None
    for span_w in (156, 130, 104, 78, 52):
        if t < span_w + 4:
            continue
        w0 = t - span_w
        box_hi = float(np.max(h[w0:t]))
        box_lo = float(np.min(l[w0:t]))
        if box_lo <= 0:
            continue
        range_pct = (box_hi - box_lo) / box_lo
        if range_pct < 0.15 or range_pct > 1.25:
            continue
        # Ensure no prior sustained close > 3% above box ceiling
        if float(np.max(c[w0:t])) > box_hi * 1.01:
            continue
        best_box = (span_w, w0, box_hi, box_lo, range_pct)
        break

    if not best_box:
        return None
    span_w, w0, box_hi, box_lo, range_pct = best_box

    rvol_w = round(float(v[t] / avg_v20), 2)
    bar_pos = (lc - float(l[t])) / max(float(h[t]) - float(l[t]), 1e-6)
    min_rv = 1.25 if t == len(wdf) - 1 else 2.20
    max_rv = 25.0 if t == len(wdf) - 1 else 10.50
    if lc > box_hi and c[t - 1] <= box_hi and lc > lo and bar_pos >= 0.65 and rvol_w >= min_rv and rvol_w <= max_rv and ((lc - box_hi) / atr10w) <= (4.2 if rvol_w >= 7.0 else (2.4 if rvol_w >= 3.0 else 1.6)):
        stage = "CONFIRMED"
        sub_stage = "DORMANT BASE AWAKENING"
        entry_px = round(lc, 2)
    elif allow_developing and lc >= box_hi * 0.94 and lc <= box_hi and rvol_w >= 1.15:
        stage = "DEVELOPING"
        sub_stage = "DORMANT CEILING TEST"
        entry_px = round(box_hi * 1.001, 2)
    else:
        return None

    stop_px = round(max(box_lo, sma40w - 0.5 * atr10w, entry_px * 0.84), 2)
    risk = entry_px - stop_px
    if risk <= 0 or (risk / entry_px) > 0.18:
        return None
    tp1_px = round(entry_px * 1.15, 2)
    tp2_px = round(max(entry_px * 1.35, box_hi + (box_hi - box_lo)), 2)
    net_rr = round((((tp2_px - entry_px) / entry_px) - ROUND_TRIP_COST) / ((risk / entry_px) + ROUND_TRIP_COST), 2)
    if net_rr < 1.80:
        return None

    pts_span = min(30.0, (span_w / 130.0) * 30.0)
    pts_vol = min(35.0, 10.0 + min(25.0, rvol_w * 6.0))
    pts_sqz = min(20.0, (1.0 - min(1.0, abs(sma20w - sma40w) / max(sma40w, 1e-6) / 0.14)) * 20.0)
    pts_rr = min(15.0, net_rr * 5.0)
    score = int(round(min(99.0, pts_span + pts_vol + pts_sqz + pts_rr)))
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
        "base_depth_pct": round(((box_hi - box_lo) / box_hi) * 100.0, 1),
        "box_height_pct": round(((box_hi - box_lo) / box_hi) * 100.0, 1),
        "box_top": round(box_hi, 2),
        "box_bottom": round(box_lo, 2),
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
        "box_start_date": str(wdf.index[w0])[:10],
        "box_end_date": str(wdf.index[t])[:10],
    }

def backtest_smallcap_tb(weekly_map: dict[str, pd.DataFrame], fund_map: dict, nifty_w: pd.DataFrame | None = None) -> dict:
    trades = []
    for sym, wdf in sorted(weekly_map.items()):
        if sym.startswith("^") or len(wdf) < 60:
            continue
        fd = fund_map.get(sym, {}) if isinstance(fund_map, dict) else {}
        o = wdf["Open"].to_numpy(dtype=float)
        h = wdf["High"].to_numpy(dtype=float)
        l = wdf["Low"].to_numpy(dtype=float)
        c = wdf["Close"].to_numpy(dtype=float)
        last_exit = -1
        for t in range(56, len(c) - 17):
            if t <= last_exit:
                continue
            det = _detect_smallcap_tb_at_bar(wdf, t, fd, allow_developing=False, nifty_w=nifty_w)
            if not det:
                continue
            en = float(o[t + 1])
            ceil_px = float(det["box_top"])
            if en < ceil_px * 0.995 or (en - float(c[t])) / float(c[t]) > 0.030:
                continue
            stp, tgt = float(det["mid_stop"]), float(det["tp2"])
            ej = min(t + 16, len(c) - 1)
            ex, ex_j, cur_stp, bh_flag, part_px = float(c[ej]), ej, stp, False, en * 1.15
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
            trades.append({"date": str(wdf.index[t])[:10], "ticker": sym.replace(".NS", ""), "years": det["base_years"], "weeks": det["base_weeks"], "rvol": det["rvol"], "mcap_cr": det["mcap_cr"], "entry": round(en, 2), "net": net})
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

def build_smallcap_tb_report(raw_map: dict[str, pd.DataFrame], fund_map: dict, sector_map: dict[str, str], updated_ist: str, session_mode: str) -> dict:
    raw5 = _load_or_fetch_5y(raw_map)
    weekly_map = {sym: _to_weekly(df) for sym, df in raw5.items() if df is not None and len(df) >= 350}
    weekly_map = {sym: w for sym, w in weekly_map.items() if len(w) >= 58}
    nifty_w = weekly_map.get("^NSEI")
    study = backtest_smallcap_tb(weekly_map, fund_map, nifty_w=nifty_w)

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
        det = _detect_smallcap_tb_at_bar(wdf, len(wdf) - 1, fd, allow_developing=True, nifty_w=nifty_w)
        if not det:
            continue
        clean = sym.replace(".NS", "").replace(".BO", "")
        det["ticker"] = clean
        det["exchange"] = "BSE" if sym.endswith(".BO") else "NSE"
        det["sector"] = sector_map.get(sym, "OTHER")
        det["rs_rank"] = int(rs_ranks.get(sym, 80))
        det["pattern"] = "Small-Cap Turnaround Base"
        setups.append(det)

    setups.sort(key=lambda x: (0 if x["stage"] == "CONFIRMED" else 1, -x["signal_score"], -x["base_weeks"]))
    conf = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    dev = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Strategic Scan",
        "subcategory": "Small-Cap Turnaround Base",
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
    with open(SMALLCAP_TB_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload