import json, os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

VCP_PATH = os.path.join("public", "vcp.json")
ROUND_TRIP_COST = 0.0045
DISPLAY_SECTORS = {
    "KALYANKJIL": "CONSUMER", "NYKAA": "CONSUMER", "INDHOTEL": "HOSPITALITY",
    "HDFCLIFE": "INSURANCE", "LICI": "INSURANCE", "STARHEALTH": "INSURANCE",
    "COROMANDEL": "CHEMICALS", "PIDILITIND": "CHEMICALS", "HDFCAMC": "FINANCE",
    "360ONE": "FINANCE", "BSE": "EXCHANGE", "DIVISLAB": "PHARMA",
}

def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return df[name].astype(float).values
    return None

def _prep(df: pd.DataFrame):
    o, h, l, c = _col(df, ("open", "Open")), _col(df, ("high", "High")), _col(df, ("low", "Low")), _col(df, ("close", "Close"))
    if o is None or h is None or l is None or c is None:
        return None
    vcol = next((k for k in ("volume", "Volume", "vol") if k in df.columns), None)
    v = df[vcol].astype(float).values if vcol else np.ones(len(c), dtype=float)
    cs = pd.Series(c)
    ema20 = cs.ewm(span=20, adjust=False).mean().values
    ema50 = cs.ewm(span=50, adjust=False).mean().values
    ema200 = cs.ewm(span=200, adjust=False).mean().values
    prev_c = np.roll(c, 1); prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev_c), np.abs(l - prev_c)))
    atr14 = pd.Series(tr).rolling(14).mean().values
    atr_pct = (tr / np.maximum(1e-6, prev_c)) * 100.0
    v20 = pd.Series(v).shift(1).rolling(20).mean().values
    delta = np.diff(c, prepend=c[0])
    gain = pd.Series(np.where(delta > 0, delta, 0.0)).ewm(alpha=1/14, adjust=False).mean().values
    loss = pd.Series(np.where(delta < 0, -delta, 0.0)).ewm(alpha=1/14, adjust=False).mean().values
    rsi14 = 100.0 - (100.0 / (1.0 + gain / np.maximum(loss, 1e-6)))
    return o, h, l, c, v, ema20, ema50, ema200, atr14, atr_pct, v20, rsi14

def _detect_vcp_at_bar(prep, t: int, nifty_c=None, rs_rank: float = 75.0, allow_developing: bool = False, enforce_nifty: bool = True) -> dict | None:
    o, h, l, c, v, ema20, ema50, ema200, atr14, atr_pct, v20, rsi14 = prep
    if t < 252 or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0:
        return None
    lc, lo, lh, ll = float(c[t]), float(o[t]), float(h[t]), float(l[t])
    atr = float(atr14[t])
    if lc < MIN_PRICE_INR or (lc * v20[t]) < MIN_TURNOVER_INR or (atr / lc) > 0.031 or rs_rank < 65.0:
        return None
    if not (lc > ema20[t] and ema20[t] > ema50[t] and ema50[t] > ema200[t] and ((ema20[t] - ema50[t]) / max(ema50[t], 1e-6)) <= 0.075):
        return None
    if lc < 0.88 * float(np.max(h[t - 251 : t + 1])):
        return None
    if nifty_c is not None and len(nifty_c) > t and t >= 63:
        if enforce_nifty and float(nifty_c[t]) < float(np.nanmean(nifty_c[t - 49 : t + 1])) * 0.995:
            return None
        if c[t - 63] > 0 and nifty_c[t - 63] > 0:
            if ((lc / c[t - 63]) - 1.0) < ((float(nifty_c[t]) / float(nifty_c[t - 63])) - 1.0) + 0.08:
                return None

    rvol = float(v[t] / v20[t])
    rng = lh - ll
    if rng <= 0:
        return None
    cpos = (lc - ll) / rng
    matched = None
    for W in (22, 30):
        b_h, b_l, b_c, b_v, b_ap = h[t - W : t], l[t - W : t], c[t - W : t], v[t - W : t], atr_pct[t - W : t]
        piv = float(np.max(b_h))
        base_lo = float(np.min(b_l))
        depth = (piv - base_lo) / piv
        if depth < 0.045 or depth > 0.175 or base_lo < ema50[t] * 0.985:
            continue
        pre_lo = float(np.min(l[max(0, t - W - 55) : t - W + 1]))
        if pre_lo <= 0 or ((piv - pre_lo) / pre_lo) < 0.15:
            continue
        half = W // 2
        ap1, ap2 = float(np.nanmean(b_ap[:half])), float(np.nanmean(b_ap[half:]))
        v1, v2 = float(np.nanmean(b_v[:half])), float(np.nanmean(b_v[half:]))
        if ap1 <= 0 or v1 <= 0 or (ap2 / ap1) > 0.85 or (v2 / v1) > 0.85:
            continue
        lo2 = float(np.min(b_l[half:]))
        if (piv - lo2) > (piv - base_lo) * 0.70:
            continue
        diffs = np.diff(b_c); vt = b_v[1:]; rt = diffs / np.maximum(1e-6, b_c[:-1])
        dvp = float(np.nansum(vt * rt)) / max(1e-6, float(np.nansum(vt * np.abs(rt))))
        if dvp < 0.05:
            continue

        if lc > piv and c[t - 1] <= piv * 1.002 and ((piv - float(c[t - 1])) / piv) <= 0.035 and ((lc - piv) / atr) <= 1.1 and lc > lo and rvol >= 1.50 and cpos >= 0.62:
            matched = (W, "CONFIRMED", "STAGE 6 BREAKOUT", piv, base_lo, lo2, depth * 100.0, ap2 / ap1, v2 / v1, dvp)
            break
        elif allow_developing and lc <= piv and ((piv - lc) / piv) <= 0.032 and lc >= ema20[t] * 0.995:
            matched = (W, "DEVELOPING", "STAGE 5 PIVOT COIL", piv, base_lo, lo2, depth * 100.0, ap2 / ap1, v2 / v1, dvp)
            break
    if matched is None:
        return None

    W, stage, vcp_stage, piv, base_lo, lo2, depth_pct, atr_ratio, vol_dry_ratio, dvp = matched
    entry_px = round(lc if stage == "CONFIRMED" else (piv * 1.001), 2)
    stop_px = round(max(base_lo - 0.5 * atr, entry_px - 2.2 * atr, entry_px * 0.925), 2)
    risk = entry_px - stop_px
    if risk <= 0 or (risk / entry_px) <= 0.005 or (risk / entry_px) > 0.085:
        return None
    tp1 = round(entry_px + 1.35 * risk, 2)
    tp2 = round(entry_px + 2.4 * risk, 2)
    tp3 = round(entry_px + 3.2 * risk, 2)
    risk_pct = round((risk / entry_px) * 100.0, 2)
    reward_pct = round(((tp2 - entry_px) / entry_px) * 100.0, 2)
    net_rr = round((reward_pct - 0.45) / (risk_pct + 0.45), 2)
    if net_rr < 1.50:
        return None

    pts_rs = min(20.0, max(10.0, (rs_rank - 60.0) * 0.5))
    pts_atr = min(25.0, max(10.0, (1.0 - atr_ratio) * 80.0))
    pts_vol = min(25.0, max(10.0, (1.0 - vol_dry_ratio) * 80.0))
    pts_dvp = min(15.0, max(6.0, max(dvp, 0.0) * 45.0))
    pts_brk = 15.0 if (stage == "CONFIRMED" and rvol >= 1.75) else (12.0 if stage == "CONFIRMED" else 9.0)
    score = int(round(min(100.0, pts_rs + pts_atr + pts_vol + pts_dvp + pts_brk)))
    if score < 70:
        return None

    return {
        "pattern": "VCP Tightening Pivot",
        "stage": stage,
        "vcp_stage": vcp_stage,
        "signal_score": score,
        "base_days": W,
        "base_depth_pct": round(depth_pct, 1),
        "atr_contraction": round(atr_ratio, 2),
        "vol_dryup": round(vol_dry_ratio, 2),
        "pivot": round(piv, 2),
        "base_low": round(base_lo, 2),
        "rsi": round(float(rsi14[t]), 1),
        "vol_ratio": round(rvol, 2),
        "dvp": round(dvp, 2),
        "close": round(lc, 2),
        "entry": entry_px,
        "mid_stop": stop_px,
        "tp1": tp1,
        "tp2": tp2,
        "target": tp2,
        "tp3": tp3,
        "risk_pct": risk_pct,
        "reward_pct": reward_pct,
        "rr_ratio": net_rr,
        "gap_open_pct": round(((lo - float(c[t - 1])) / max(float(c[t - 1]), 1e-6)) * 100.0, 2),
    }

def backtest_vcp_history(processed: dict[str, pd.DataFrame], fund_map: dict | None = None) -> dict:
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
        if sym.startswith("^") or df is None or len(df) < 300:
            continue
        if isinstance(fund_map, dict):
            finfo = fund_map.get(sym, {})
            if finfo.get("passed") is False or float(finfo.get("mcap_cr", 0) or 0) < 3000.0:
                continue
            if float(finfo.get("roe", 0) or 0) < 12.0 and float(finfo.get("roce", 0) or 0) < 14.0:
                continue
        prep = _prep(df)
        if prep is None:
            continue
        o, h, l, c = prep[0], prep[1], prep[2], prep[3]
        last_exit = -1
        for t in range(252, len(c) - 32):
            if t <= last_exit:
                continue
            det = _detect_vcp_at_bar(prep, t, nifty_c, 80.0, allow_developing=False, enforce_nifty=True)
            if not det:
                continue
            en = float(o[t + 1])
            piv = float(det["pivot"])
            atr = float(prep[8][t])
            if not np.isfinite(en) or en <= 0 or en < piv * 0.996 or (en - piv) / atr > 1.15:
                continue
            stp = float(det["mid_stop"])
            rk = en - stp
            tp1 = round(en + 1.35 * rk, 2)
            tgt = float(det["tp2"])
            ej = min(t + 30, len(c) - 1)
            ex, ex_j, bh = float(c[ej]), ej, False
            for j in range(t + 1, ej + 1):
                if l[j] <= stp:
                    ex, ex_j = float(min(o[j], stp)), j
                    break
                if not bh and h[j] >= tp1:
                    bh = True
                    stp = max(stp, en * 1.006)
                if h[j] >= tgt:
                    ex, ex_j = (float(max(o[j], tgt)) if o[j] >= tgt else tgt), j
                    break
            gross = (0.5 * ((tp1 - en) / en) + 0.5 * ((ex - en) / en)) if bh else ((ex - en) / en)
            rets.append((gross - ROUND_TRIP_COST) * 100.0)
            last_exit = ex_j
    if not rets:
        return {"trades": 0, "win_rate": 0.0, "avg_return_pct": 0.0, "avg_net_pct": 0.0, "profit_factor": 0.0, "cost_pct": 0.45}
    arr = np.array(rets, dtype=float)
    pf = round(float(np.sum(arr[arr > 0]) / abs(np.sum(arr[arr < 0]))), 2) if np.any(arr < 0) else 99.0
    avg_v = round(float(np.mean(arr)), 2)
    return {"trades": int(len(arr)), "win_rate": round(float(np.mean(arr > 0) * 100.0), 1), "avg_return_pct": avg_v, "avg_net_pct": avg_v, "profit_factor": pf, "cost_pct": 0.45}

def build_vcp_report(processed, fundamentals, sector_map, updated_ist, session_mode) -> dict:
    nifty_df = processed.get("^NSEI")
    nifty_c = _col(nifty_df, ("close", "Close")) if nifty_df is not None else None
    r63 = {}
    for s, d in processed.items():
        if not s.startswith("^") and d is not None and not d.empty:
            cc = _col(d, ("close", "Close"))
            if cc is not None and len(cc) >= 64 and cc[-64] > 0:
                r63[s] = (cc[-1] - cc[-64]) / cc[-64]
    ranks = pd.Series(r63).rank(pct=True) * 100.0 if r63 else pd.Series(dtype=float)
    rows = []
    for sym, df in processed.items():
        if sym.startswith("^") or df is None or len(df) < 255:
            continue
        prep = _prep(df)
        if prep is None:
            continue
        rs_rk = float(ranks.get(sym, 50.0))
        det = _detect_vcp_at_bar(prep, len(prep[3]) - 1, nifty_c, rs_rk, allow_developing=True, enforce_nifty=False)
        if not det:
            continue
        clean = sym.replace(".NS", "").replace(".BO", "")
        fd = fundamentals.get(sym) if isinstance(fundamentals, dict) else {}
        roe = round(float(fd.get("roe", 0.0)), 1) if isinstance(fd, dict) and fd.get("roe") is not None else 0.0
        rows.append({
            "ticker": clean,
            "exchange": "BSE" if sym.endswith(".BO") else "NSE",
            "sector": DISPLAY_SECTORS.get(clean, sector_map.get(sym, sector_map.get(clean, "OTHER"))),
            "rs_rank": int(round(rs_rk)),
            "roe": roe,
            "quality_score": det["signal_score"],
            "box_end_date": str(df.index[-1])[:10],
            **det,
        })
    rows.sort(key=lambda r: (0 if r["stage"] == "CONFIRMED" else 1, -r["signal_score"], -r["rs_rank"]))
    conf = sum(1 for r in rows if r["stage"] == "CONFIRMED")
    dev = sum(1 for r in rows if r["stage"] == "DEVELOPING")
    exc = sum(1 for r in rows if r["signal_score"] >= 80)
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Candle Pattern",
        "subcategory": "VCP Tightening Pivot",
        "summary": {"total": len(rows), "confirmed": conf, "developing": dev, "strong_80_plus": exc, "near_breakout": dev, "fresh_breakout": conf},
        "study": backtest_vcp_history(processed, fund_map=fundamentals),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(VCP_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
