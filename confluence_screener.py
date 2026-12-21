import json, os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

CONFLUENCE_PATH = os.path.join("public", "confluence.json")
ROUND_TRIP_COST = 0.0045
DISPLAY_SECTORS = {
    "KALYANKJIL": "CONSUMER", "NYKAA": "CONSUMER", "INDHOTEL": "HOSPITALITY",
    "HDFCLIFE": "INSURANCE", "LICI": "INSURANCE", "COROMANDEL": "CHEMICALS",
    "PIDILITIND": "CHEMICALS", "HDFCAMC": "FINANCE", "360ONE": "FINANCE", "BSE": "EXCHANGE",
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
    w_ema20 = cs.rolling(100).mean().values
    prev_c = np.roll(c, 1); prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev_c), np.abs(l - prev_c)))
    atr5 = pd.Series(tr).shift(1).rolling(5).mean().values
    atr14 = pd.Series(tr).rolling(14).mean().values
    atr20 = pd.Series(tr).shift(1).rolling(20).mean().values
    v20 = pd.Series(v).shift(1).rolling(20).mean().values
    delta = np.diff(c, prepend=c[0])
    gain = pd.Series(np.where(delta > 0, delta, 0.0)).ewm(alpha=1/14, adjust=False).mean().values
    loss = pd.Series(np.where(delta < 0, -delta, 0.0)).ewm(alpha=1/14, adjust=False).mean().values
    rsi14 = 100.0 - (100.0 / (1.0 + gain / np.maximum(loss, 1e-6)))
    ema12 = cs.ewm(span=12, adjust=False).mean().values
    ema26 = cs.ewm(span=26, adjust=False).mean().values
    macd = ema12 - ema26
    macd_sig = pd.Series(macd).ewm(span=9, adjust=False).mean().values
    return o, h, l, c, v, vcol, ema20, ema50, ema200, w_ema20, atr5, atr14, atr20, v20, rsi14, macd, macd_sig

def _detect_at_bar(prep, t: int, nifty_c=None, rs_rank: float = 50.0, allow_developing: bool = False) -> dict | None:
    o, h, l, c, v, _, ema20, ema50, ema200, w_ema20, atr5, atr14, atr20, v20, rsi14, macd, macd_sig = prep
    if t < 252 or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0:
        return None
    lc, lo, lh, ll = float(c[t]), float(o[t]), float(h[t]), float(l[t])
    if lc < MIN_PRICE_INR or (lc * v20[t]) < MIN_TURNOVER_INR:
        return None
    if not (lc > ema50[t] and ema50[t] > ema200[t] and lc > w_ema20[t]):
        return None
    hi252 = float(np.max(h[t - 251 : t + 1]))
    if lc < 0.88 * hi252:
        return None
    nifty_bull = True
    rs_out = True
    if nifty_c is not None and len(nifty_c) > t and t >= 63:
        nifty_bull = float(nifty_c[t]) >= float(np.nanmean(nifty_c[t - 49 : t + 1]))
        if c[t - 63] > 0 and nifty_c[t - 63] > 0:
            rs_out = ((lc / c[t - 63]) - 1.0) > ((float(nifty_c[t]) / float(nifty_c[t - 63])) - 1.0)
    if not (nifty_bull and rs_out):
        return None
    vcp_ratio = float(atr5[t] / atr20[t]) if (not np.isnan(atr5[t]) and not np.isnan(atr20[t]) and atr20[t] > 0) else 1.0
    if vcp_ratio > 0.90:
        return None
    sc, sv = c[t - 15 : t + 1], v[t - 15 : t + 1]
    diffs = np.diff(sc); vt = sv[1:]; rt = diffs / np.maximum(1e-6, sc[:-1])
    dvp = float(np.nansum(vt * rt)) / max(1e-6, float(np.nansum(vt * np.abs(rt))))
    if dvp < 0.15:
        return None
    atr = float(atr14[t])
    sw_lo20 = float(np.min(l[t - 20 : t]))
    res_hi40 = float(np.max(h[max(0, t - 40) : t]))
    rng = lh - ll
    if rng <= 0:
        return None
    cpos = (lc - ll) / rng
    body = lc - lo
    rvol = float(v[t] / v20[t])
    near_ema20 = abs(ll - ema20[t]) <= 1.1 * atr
    near_ema50 = abs(ll - ema50[t]) <= 1.3 * atr
    near_swlo = abs(ll - sw_lo20) <= 1.1 * atr
    if not (near_ema20 or near_ema50 or near_swlo):
        return None

    pat_name, ms_lbl, stage, pat_pts = None, "NONE", "CONFIRMED", 0
    if lc > lo and cpos >= 0.65 and (body / rng) >= 0.45 and rvol >= 1.35:
        if ll < sw_lo20 and lc > sw_lo20:
            pat_name, ms_lbl, pat_pts = "Liquidity Sweep Hammer", "MSS + SWEEP", 20
        elif c[t - 1] < o[t - 1] and lo <= c[t - 1] * 1.003 and lc > o[t - 1] and body > abs(c[t - 1] - o[t - 1]):
            pat_name, ms_lbl, pat_pts = "Bullish Engulfing", "MSS", 19
        elif c[t - 2] < o[t - 2] and abs(c[t - 1] - o[t - 1]) <= 0.45 * abs(c[t - 2] - o[t - 2]) and lc > 0.5 * (o[t - 2] + c[t - 2]):
            pat_name, ms_lbl, pat_pts = "Morning Star", "MSS", 18
    elif allow_developing and lc >= ema20[t] * 0.992 and vcp_ratio <= 0.80:
        pat_name, ms_lbl, stage, pat_pts = "Support VCP Coil", "PULLBACK COIL", "DEVELOPING", 16
    if pat_name is None:
        return None

    ms_pts = 20 if "SWEEP" in ms_lbl else (17 if ms_lbl == "MSS" else 14)
    sup_lbl = "EMA20 + Swing Low" if (near_ema20 and near_swlo) else ("EMA20 Dynamic" if near_ema20 else ("Swing Low Zone" if near_swlo else "EMA50 Dynamic"))
    sup_pts = 15 if (near_ema20 or near_swlo) else 12
    rsi_v = float(rsi14[t])
    macd_bull = float(macd[t]) >= float(macd_sig[t]) or (float(macd[t] - macd_sig[t]) > float(macd[t - 1] - macd_sig[t - 1]))
    mom_pts = 15 if (45.0 <= rsi_v <= 68.0 and rsi_v > float(rsi14[t - 1]) and macd_bull) else (11 if (42.0 <= rsi_v <= 72.0) else 7)
    trd_pts = 10 if (lc > ema20[t] and ema20[t] > ema50[t]) else 7
    vol_pts = 10 if (rvol >= 1.60 and dvp >= 0.25) else (8 if rvol >= 1.35 else 6)
    mtf_pts = 10 if (lc > w_ema20[t] and float(w_ema20[t]) > float(w_ema20[t - 5])) else 7
    score = int(round(min(100.0, pat_pts + ms_pts + sup_pts + mom_pts + trd_pts + vol_pts + mtf_pts)))
    if score < 70:
        return None

    entry_px = round(lc if stage == "CONFIRMED" else (lh * 1.001), 2)
    pat_lo = float(min(ll, l[t - 1]))
    stop_px = round(max(pat_lo - 0.5 * atr, entry_px - 1.5 * atr), 2)
    risk = entry_px - stop_px
    if risk <= 0 or (risk / entry_px) <= 0.005:
        return None
    tp1 = round(entry_px * 1.04, 2)
    tp2 = round(max(res_hi40, entry_px + 2.0 * risk), 2)
    tp3 = round(entry_px + 3.0 * risk, 2)
    risk_pct = round((risk / entry_px) * 100.0, 2)
    reward_pct = round(((tp2 - entry_px) / entry_px) * 100.0, 2)
    net_rr = round((reward_pct - 0.45) / (risk_pct + 0.45), 2)
    if net_rr < 1.40:
        return None

    present = [f"{pat_name} ({ms_lbl})", f"Support: {sup_lbl}", f"VCP {vcp_ratio:.2f}x + DVP {dvp:+.2f}", "1W + Stage-2 Trend Aligned"]
    missing = []
    if rvol < 1.50:
        missing.append(f"Moderate RVOL ({rvol:.2f}x < 1.50x)")
    if not macd_bull:
        missing.append("MACD signal cross pending")
    if not missing:
        missing.append("All core institutional gates confirmed")

    return {
        "pattern": pat_name,
        "stage": stage,
        "signal_score": score,
        "tier": "EXCEPTIONAL" if score >= 90 else ("STRONG" if score >= 80 else "MODERATE"),
        "trend": "Bullish",
        "rsi": round(rsi_v, 1),
        "macd_state": "Bullish" if macd_bull else "Recovering",
        "vol_state": "High" if rvol >= 1.50 else ("Normal" if rvol >= 1.15 else "Low"),
        "vol_ratio": round(rvol, 2),
        "dvp": round(dvp, 2),
        "vcp_ratio": round(vcp_ratio, 2),
        "market_structure": ms_lbl,
        "support_zone": sup_lbl,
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
        "present_confirmations": present,
        "missing_confirmations": missing,
        "invalidation": f"Daily close below Rs.{stop_px:.2f} (-{risk_pct:.1f}%) invalidates {sup_lbl}.",
    }

def backtest_confluence_history(processed: dict[str, pd.DataFrame]) -> dict:
    rets = []
    nifty_df = processed.get("^NSEI")
    nifty_c = _col(nifty_df, ("close", "Close")) if nifty_df is not None else None
    for sym, df in processed.items():
        if sym.startswith("^") or df is None or len(df) < 275:
            continue
        prep = _prep(df)
        if prep is None:
            continue
        o, h, l, c = prep[0], prep[1], prep[2], prep[3]
        last_exit = -1
        for t in range(252, len(c) - 22):
            if t <= last_exit:
                continue
            det = _detect_at_bar(prep, t, nifty_c, 75.0, allow_developing=False)
            if not det:
                continue
            en = float(o[t + 1])
            if en < float(c[t]) * 0.996 or (en - float(c[t])) / float(c[t]) > 0.025:
                continue
            stp, tgt = float(det["mid_stop"]), float(det["tp2"])
            ej = min(t + 20, len(c) - 1)
            ex, ex_j, cur_stp, bh_flag, part_px = float(c[ej]), ej, stp, False, en * 1.04
            for j in range(t + 1, ej + 1):
                if l[j] <= cur_stp:
                    ex, ex_j = float(min(o[j], cur_stp)), j
                    break
                if not bh_flag and h[j] >= part_px:
                    bh_flag = True
                    cur_stp = max(cur_stp, en * 1.006)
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

def build_confluence_report(processed, fundamentals, sector_map, updated_ist, session_mode) -> dict:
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
        det = _detect_at_bar(prep, len(prep[3]) - 1, nifty_c, rs_rk, allow_developing=True)
        if not det:
            continue
        clean = sym.replace(".NS", "").replace(".BO", "")
        fd = fundamentals.get(sym) if isinstance(fundamentals, dict) else {}
        roe = round(float(fd.get("roe", 0.0)), 1) if isinstance(fd, dict) and fd.get("roe") is not None else 0.0
        rows.append({
            "ticker": clean,
            "exchange": "BSE" if sym.endswith(".BO") else "NSE",
            "sector": DISPLAY_SECTORS.get(clean, sector_map.get(sym, sector_map.get(clean, "OTHER"))),
            "timeframe": "1D + 1W",
            "rs_rank": int(round(rs_rk)),
            "roe": roe,
            "quality_score": det["signal_score"],
            "box_end_date": str(df.index[-1])[:10],
            **det,
        })
    rows.sort(key=lambda r: (0 if r["stage"] == "CONFIRMED" else 1, -r["signal_score"], -r["rr_ratio"]))
    conf = sum(1 for r in rows if r["stage"] == "CONFIRMED")
    dev = sum(1 for r in rows if r["stage"] == "DEVELOPING")
    exc = sum(1 for r in rows if r["signal_score"] >= 80)
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Momentum",
        "subcategory": "Multi-Layer Bullish Confluence",
        "summary": {"total": len(rows), "confirmed": conf, "developing": dev, "strong_80_plus": exc, "near_breakout": dev, "fresh_breakout": conf},
        "study": backtest_confluence_history(processed),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(CONFLUENCE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
