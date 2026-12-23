import json, os, pickle, time
import numpy as np
import pandas as pd
from fetcher import fetch_batches
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

MY_FLAT_BASE_PATH = os.path.join("public", "multi_year_flat_base.json")
CACHE_5Y_PATH = "ohlcv_5y_cache.pkl"
ROUND_TRIP_COST = 0.0045

def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return pd.to_numeric(df[name], errors="coerce").to_numpy(dtype=float)
    return None

def _load_or_fetch_5y(processed_2y: dict) -> dict:
    raw5 = {}
    if os.path.exists(CACHE_5Y_PATH):
        try:
            raw5 = pickle.load(open(CACHE_5Y_PATH, "rb"))
        except Exception:
            raw5 = {}
    need_fetch = (not os.path.exists(CACHE_5Y_PATH)) or ((time.time() - os.path.getmtime(CACHE_5Y_PATH)) > 86400)
    if need_fetch:
        tks = [s for s in processed_2y.keys() if not s.startswith("^")] + ["^NSEI"]
        for i in range(0, len(tks), 60):
            batch = tks[i : i + 60]
            try:
                df_b = yf.download(batch, period="5y", interval="1d", group_by="ticker", auto_adjust=True, threads=4, progress=False)
                for tk in batch:
                    try:
                        sub = df_b[tk].dropna(how="all") if isinstance(df_b.columns, pd.MultiIndex) else df_b.dropna(how="all")
                        if sub is not None and len(sub) >= 450:
                            raw5[tk] = sub
                    except Exception:
                        pass
            except Exception:
                pass
        if raw5:
            try:
                pickle.dump(raw5, open(CACHE_5Y_PATH, "wb"))
            except Exception:
                pass
    for s, d in processed_2y.items():
        if s not in raw5 and d is not None and len(d) >= 450:
            raw5[s] = d
    return raw5

def _to_weekly(df: pd.DataFrame) -> pd.DataFrame:
    cols = {c.lower(): c for c in df.columns}
    if not all(k in cols for k in ("open", "high", "low", "close", "volume")):
        return pd.DataFrame()
    sub = df[[cols["open"], cols["high"], cols["low"], cols["close"], cols["volume"]]].copy()
    sub.columns = ["Open", "High", "Low", "Close", "Volume"]
    if True:
        sub.index = pd.to_datetime(sub.index, errors="coerce", utc=True).tz_localize(None)
    sub = sub[sub.index.notna()]
    return sub.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}).dropna()

def _detect_my_flat_base_at_bar(wdf: pd.DataFrame, t: int, fund_rec: dict | None, allow_developing: bool = False, nifty_w: pd.DataFrame | None = None) -> dict | None:
    if t < 90 or len(wdf) <= t:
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
        if len(nsub) >= 40:
            nc = nsub["Close"].to_numpy(dtype=float)
            if float(nc[-1]) <= float(np.nanmean(nc[-20:])):
                return None
    if False:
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
    early_end = t - 90
    if early_end <= w0:
        return None
    early_hi = float(np.max(h[w0:early_end]))
    early_idx = w0 + int(np.argmax(h[w0:early_end]))
    span_w = t - early_idx
    if span_w < 90 or abs(early_hi - hi_5y) / hi_5y > 0.05:
        return None
    base_lo = float(np.min(l[early_idx:t]))
    depth = (early_hi - base_lo) / early_hi
    if depth < 0.12 or depth > 0.425:
        return None
    seg_f = span_w // 3
    if seg_f >= 16:
        fl1, fl2, fl3 = float(np.min(l[early_idx:early_idx+seg_f])), float(np.min(l[early_idx+seg_f:early_idx+2*seg_f])), float(np.min(l[early_idx+2*seg_f:t]))
        stair_rise = (fl3 - fl1) / early_hi
        if fl2 > fl1 * 1.02 and fl3 > fl2 * 1.02 and stair_rise >= 0.14:
            return None
    lo12 = float(np.min(l[t - 12 : t]))
    if lo12 < base_lo + 0.20 * (early_hi - base_lo):
        return None
    peak_bars = np.where(h[early_idx:t] >= early_hi * 0.965)[0]; clusters = 0; last_p = -999
    for pb in peak_bars:
        if (int(pb) - last_p) >= 16: clusters += 1; last_p = int(pb)
    peaks_near = clusters if float(np.mean(c[early_idx:t] >= (base_lo + 0.50 * (early_hi - base_lo)))) >= 0.45 else 0
    if peaks_near < 2:
        return None

    rvol_w = round(float(v[t] / avg_v10), 2)
    gap_to_ceil = ((lc - early_hi) / early_hi) * 100.0
    min_rv = 0.40 if t == len(wdf) - 1 else 1.15
    if lc > early_hi and c[t - 1] <= early_hi and lc > lo and rvol_w >= min_rv and ((lc - early_hi) / atr10w) <= 1.2:
        stage = "CONFIRMED"
        sub_stage = "MULTI-YEAR BREAKOUT"
        entry_px = round(lc, 2)
    elif allow_developing and lc <= early_hi and -9.0 <= gap_to_ceil <= 0.0:
        stage = "DEVELOPING"
        sub_stage = "MACRO PIVOT COIL"
        entry_px = round(early_hi * 1.001, 2)
    else:
        return None

    stop_px = round(max(lo12 - 0.5 * atr10w, entry_px - 2.0 * atr10w), 2)
    risk = entry_px - stop_px
    if risk <= 0 or (risk / entry_px) <= 0.015 or (risk / entry_px) > 0.18:
        return None
    tp1 = round(entry_px * 1.08, 2)
    tp2 = round(max(entry_px * 1.20, early_hi + 0.50 * (early_hi - base_lo)), 2)
    risk_pct = round((risk / entry_px) * 100.0, 2)
    reward_pct = round(((tp2 - entry_px) / entry_px) * 100.0, 2)
    net_rr = round((reward_pct - 0.45) / (risk_pct + 0.45), 2)
    if net_rr < 1.40:
        return None

    pts_span = min(25.0, (span_w / 156.0) * 25.0)
    pts_coil = min(25.0, max(10.0, ((lo12 - base_lo) / max(1e-6, early_hi - base_lo)) * 32.0))
    pts_fund = min(25.0, max(18.0 if f_pass else 10.0, (roe * 0.6 + roce * 0.5)))
    pts_brk = 25.0 if (stage == "CONFIRMED" and rvol_w >= 1.35) else (20.0 if stage == "CONFIRMED" else 16.0)
    score = int(round(min(100.0, pts_span + pts_coil + pts_fund + pts_brk)))
    if score < 65:
        return None

    return {
        "pattern": "Multi-Year Flat Base",
        "stage": stage,
        "sub_stage": sub_stage,
        "signal_score": score,
        "quality_score": score,
        "base_weeks": int(span_w),
        "base_years": round(span_w / 52.0, 1),
        "box_days": int(span_w * 5),
        "base_depth_pct": round(depth * 100.0, 1),
        "box_height_pct": round(depth * 100.0, 1),
        "ceiling_touches": clusters,
        "box_top": round(early_hi, 2),
        "box_floor": round(base_lo, 2),
        "close": round(lc, 2),
        "entry": entry_px,
        "mid_stop": stop_px,
        "tp1": tp1,
        "tp2": tp2,
        "target": tp2,
        "gap_to_top_pct": round(gap_to_ceil, 2),
        "risk_pct": risk_pct,
        "reward_pct": reward_pct,
        "rr_ratio": net_rr,
        "vol_ratio": rvol_w,
        "roe": round(roe, 1),
        "roce": round(roce, 1),
        "mcap_cr": round(mcap_cr, 0),
        "box_start_date": str(wdf.index[early_idx])[:10],
        "box_end_date": str(wdf.index[t])[:10],
    }

def backtest_my_flat_base(weekly_map: dict, fundamentals: dict) -> dict:
    rets = []
    for sym, wdf in weekly_map.items():
        if sym.startswith("^") or len(wdf) < 115:
            continue
        fd = fundamentals.get(sym, {}) if isinstance(fundamentals, dict) else {}
        o = wdf["Open"].to_numpy(dtype=float)
        h = wdf["High"].to_numpy(dtype=float)
        l = wdf["Low"].to_numpy(dtype=float)
        c = wdf["Close"].to_numpy(dtype=float)
        last_exit = -1
        for t in range(95, len(c) - 14):
            if t <= last_exit:
                continue
            det = _detect_my_flat_base_at_bar(wdf, t, fd, allow_developing=False, nifty_w=weekly_map.get('^NSEI'))
            if not det:
                continue
            en = float(o[t + 1])
            ceil_px = float(det["box_top"])
            if en < ceil_px * 0.995 or (en - ceil_px) / ceil_px > 0.025:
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
    pf = round(float(np.sum(arr[arr > 0]) / abs(np.sum(arr[arr < 0]))), 2) if np.any(arr < 0) else 99.0
    return {"trades": int(len(arr)), "win_rate": round(float(np.mean(arr > 0) * 100.0), 1), "avg_return_pct": round(float(np.mean(arr)), 2), "profit_factor": pf, "cost_pct": 0.45}

def build_my_flat_base_report(processed, fundamentals, sector_map, updated_ist, session_mode) -> dict:
    raw5 = _load_or_fetch_5y(processed)
    weekly_map = {s: _to_weekly(d) for s, d in raw5.items() if d is not None and len(d) >= 450}
    r63 = {}
    for s, d in processed.items():
        if not s.startswith("^") and d is not None and len(d) >= 65:
            cc = _col(d, ("close", "Close"))
            if cc is not None and cc[-64] > 0:
                r63[s] = (cc[-1] - cc[-64]) / cc[-64]
    ranks = pd.Series(r63).rank(pct=True) * 100.0 if r63 else pd.Series(dtype=float)
    rows = []
    for sym, wdf in weekly_map.items():
        if sym.startswith("^") or len(wdf) < 96:
            continue
        fd = fundamentals.get(sym, {}) if isinstance(fundamentals, dict) else {}
        det = _detect_my_flat_base_at_bar(wdf, len(wdf) - 1, fd, allow_developing=True, nifty_w=weekly_map.get('^NSEI'))
        if not det:
            continue
        clean = sym.replace(".NS", "").replace(".BO", "")
        rows.append({
            "ticker": clean,
            "exchange": "BSE" if sym.endswith(".BO") else "NSE",
            "sector": sector_map.get(sym, sector_map.get(clean, "OTHER")),
            "rs_rank": int(round(float(ranks.get(sym, 50.0)))),
            **det,
        })
    rows.sort(key=lambda r: (0 if r["stage"] == "CONFIRMED" else 1, -r["signal_score"], -r["base_weeks"]))
    conf = sum(1 for r in rows if r["stage"] == "CONFIRMED")
    dev = sum(1 for r in rows if r["stage"] == "DEVELOPING")
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Strategic Scan",
        "subcategory": "Multi-Year Flat Base",
        "summary": {"total": len(rows), "confirmed": conf, "developing": dev, "near_breakout": dev, "fresh_breakout": conf},
        "study": backtest_my_flat_base(weekly_map, fundamentals),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(MY_FLAT_BASE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
