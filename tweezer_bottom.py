import json, os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

TWEEZER_PATH = os.path.join("public", "tweezer_bottom.json")
ROUND_TRIP_COST = 0.0045
DISPLAY_SECTORS = {
    "KALYANKJIL": "CONSUMER", "NYKAA": "CONSUMER", "INDHOTEL": "HOSPITALITY",
    "HDFCLIFE": "INSURANCE", "LICI": "INSURANCE", "STARHEALTH": "INSURANCE", "COROMANDEL": "CHEMICALS",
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

def _detect_tweezer_at_bar(prep, t: int, nifty_c=None, allow_developing: bool = False) -> dict | None:
    o, h, l, c, v, _, ema20, ema50, ema200, w_ema20, atr5, atr14, atr20, v20, rsi14, macd, macd_sig = prep
    if t < 252 or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0:
        return None
    lc, lo, lh, ll = float(c[t]), float(o[t]), float(h[t]), float(l[t])
    if lc < MIN_PRICE_INR or (lc * v20[t]) < MIN_TURNOVER_INR:
        return None
    if ema50[t] < ema200[t] * 0.96:
        return None
    if nifty_c is not None and len(nifty_c) > t and t >= 63:
        if float(nifty_c[t]) < float(np.nanmean(nifty_c[t - 49 : t + 1])):
            return None
        if c[t - 63] > 0 and nifty_c[t - 63] > 0:
            if ((lc / c[t - 63]) - 1.0) <= ((float(nifty_c[t]) / float(nifty_c[t - 63])) - 1.0):
                return None
    vcp_ratio = float(atr5[t] / atr20[t]) if (not np.isnan(atr5[t]) and not np.isnan(atr20[t]) and atr20[t] > 0) else 1.0
    if vcp_ratio > 0.92:
        return None

    atr = float(atr14[t])
    rvol = float(v[t] / v20[t])
    cand_bars = (t, t - 1, t - 2) if not allow_developing else (t, t - 1, t - 2)
    matched = None
    for k in cand_bars:
        o1, h1, l1, c1 = float(o[k - 1]), float(h[k - 1]), float(l[k - 1]), float(c[k - 1])
        o2, h2, l2, c2 = float(o[k]), float(h[k]), float(l[k]), float(c[k])
        if c1 >= o1 or c2 <= o2:
            continue
        low_diff_atr = abs(l1 - l2) / atr
        if low_diff_atr > 0.18:
            continue
        rng2 = h2 - l2
        if rng2 <= 0:
            continue
        wick_ratio2 = (min(o2, c2) - l2) / rng2
        cpos2 = (c2 - l2) / rng2
        body_ratio2 = (c2 - o2) / rng2
        if wick_ratio2 < 0.25 or cpos2 < 0.60 or body_ratio2 < 0.25:
            continue
        prior_hi = float(np.max(h[k - 28 : k - 2]))
        tw_lo = min(l1, l2)
        if (prior_hi - tw_lo) < 2.2 * atr:
            continue
        sw_lo20 = float(np.min(l[k - 35 : k - 2]))
        near_ema20 = abs(tw_lo - ema200[k]) <= 1.3 * atr
        near_ema50 = abs(tw_lo - ema50[k]) <= 1.2 * atr
        near_swlo = abs(tw_lo - sw_lo20) <= 1.1 * atr
        if not (near_ema20 or near_ema50 or near_swlo):
            continue
        tw_hi = max(h1, h2)
        is_sweep = (tw_lo < sw_lo20 and min(c1, c2) >= sw_lo20 * 0.998)
        if lc > tw_hi and (lc - tw_hi) / atr <= 1.5 and rvol >= 1.25 and (k == t or c[t - 1] <= tw_hi):
            matched = (k, "CONFIRMED", tw_lo, tw_hi, wick_ratio2, cpos2, body_ratio2, low_diff_atr, near_ema20, near_ema50, near_swlo, is_sweep)
            break
        elif allow_developing and k == t and lc <= tw_hi and lc >= tw_lo:
            matched = (k, "DEVELOPING", tw_lo, tw_hi, wick_ratio2, cpos2, body_ratio2, low_diff_atr, near_ema20, near_ema50, near_swlo, is_sweep)
            break
    if matched is None:
        return None

    k, stage, tw_lo, tw_hi, wick_ratio2, cpos2, body_ratio2, low_diff_atr, near_ema20, near_ema50, near_swlo, is_sweep = matched
    sc, sv = c[t - 15 : t + 1], v[t - 15 : t + 1]
    diffs = np.diff(sc); vt = sv[1:]; rt = diffs / np.maximum(1e-6, sc[:-1])
    dvp = float(np.nansum(vt * rt)) / max(1e-6, float(np.nansum(vt * np.abs(rt))))
    rsi_v = float(rsi14[t])
    macd_bull = float(macd[t]) >= float(macd_sig[t]) or (float(macd[t] - macd_sig[t]) > float(macd[t - 1] - macd_sig[t - 1]))
    sup_lbl = "Liquidity Sweep + Support" if is_sweep else ("EMA200 + Swing Low" if (near_ema20 and near_swlo) else ("EMA200 Dynamic" if near_ema20 else ("Swing Low Zone" if near_swlo else "EMA50 Dynamic")))
    ms_lbl = "MSS + SWEEP" if is_sweep else ("MSS CONFIRMED" if stage == "CONFIRMED" else "TWEEZER COIL")

    wick_pts = min(25.0, (wick_ratio2 / 0.45) * 25.0)
    eq_pts = max(8.0, (1.0 - (low_diff_atr / 0.18)) * 20.0)
    sup_pts = 20.0 if (is_sweep or (near_ema20 and near_swlo)) else 15.0
    mom_pts = 15.0 if (45.0 <= rsi_v <= 68.0 and macd_bull) else 10.0
    vol_pts = 10.0 if (rvol >= 1.40 and dvp >= 0.10) else (7.0 if rvol >= 1.15 else 4.0)
    mtf_pts = 10.0 if lc > w_ema20[t] else 5.0
    score = int(round(min(100.0, wick_pts + eq_pts + sup_pts + mom_pts + vol_pts + mtf_pts)))
    if score < 70:
        return None

    entry_px = round(lc if stage == "CONFIRMED" else (tw_hi * 1.001), 2)
    stop_px = round(max(tw_lo - 0.5 * atr, entry_px - 1.5 * atr), 2)
    risk = entry_px - stop_px
    if risk <= 0 or (risk / entry_px) <= 0.005:
        return None
    res_hi40 = float(np.max(h[max(0, t - 40) : t]))
    tp1 = round(entry_px * 1.04, 2)
    tp2 = round(max(res_hi40, entry_px + 2.0 * risk), 2)
    tp3 = round(entry_px + 3.0 * risk, 2)
    risk_pct = round((risk / entry_px) * 100.0, 2)
    reward_pct = round(((tp2 - entry_px) / entry_px) * 100.0, 2)
    net_rr = round((reward_pct - 0.45) / (risk_pct + 0.45), 2)
    if net_rr < 1.40:
        return None

    present = [
        f"Equal Lows: Rs.{tw_lo:.2f} (spread {low_diff_atr:.2f} ATR)",
        f"Candle 2 Wick Ratio: {wick_ratio2 * 100:.0f}% | Upper Close: {cpos2 * 100:.0f}%",
        f"Support Context: {sup_lbl} (VCP {vcp_ratio:.2f}x)",
        "Stage-2 Trend + 1W Alignment Confirmed",
    ]
    missing = []
    if stage == "DEVELOPING":
        missing.append(f"Awaiting close above 2-candle high Rs.{tw_hi:.2f}")
    if rvol < 1.25:
        missing.append(f"Volume expansion pending ({rvol:.2f}x < 1.25x)")
    if not missing:
        missing.append("All Tweezers Bottom + breakout triggers confirmed")

    return {
        "pattern": "Tweezers Bottom",
        "stage": stage,
        "signal_score": score,
        "tier": "EXCEPTIONAL" if score >= 90 else ("STRONG" if score >= 80 else "MODERATE"),
        "market_structure": ms_lbl,
        "support_zone": sup_lbl,
        "wick_ratio_pct": round(wick_ratio2 * 100.0, 1),
        "close_pos_pct": round(cpos2 * 100.0, 1),
        "body_ratio_pct": round(body_ratio2 * 100.0, 1),
        "low_diff_atr": round(low_diff_atr, 2),
        "tweezer_low": round(tw_lo, 2),
        "tweezer_high": round(tw_hi, 2),
        "rsi": round(rsi_v, 1),
        "macd_state": "Bullish" if macd_bull else "Recovering",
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
        "present_confirmations": present,
        "missing_confirmations": missing,
        "invalidation": f"Daily close below Tweezers low buffer Rs.{stop_px:.2f} (-{risk_pct:.1f}%) invalidates setup.",
    }

def backtest_tweezer_history(processed: dict[str, pd.DataFrame]) -> dict:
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
            det = _detect_tweezer_at_bar(prep, t, nifty_c, allow_developing=False)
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

def build_tweezer_bottom_report(processed, fundamentals, sector_map, updated_ist, session_mode) -> dict:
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
        det = _detect_tweezer_at_bar(prep, len(prep[3]) - 1, nifty_c, allow_developing=True)
        if not det:
            continue
        clean = sym.replace(".NS", "").replace(".BO", "")
        fd = fundamentals.get(sym) if isinstance(fundamentals, dict) else {}
        roe = round(float(fd.get("roe", 0.0)), 1) if isinstance(fd, dict) and fd.get("roe") is not None else 0.0
        rows.append({
            "ticker": clean,
            "exchange": "BSE" if sym.endswith(".BO") else "NSE",
            "sector": DISPLAY_SECTORS.get(clean, sector_map.get(sym, sector_map.get(clean, "OTHER"))),
            "rs_rank": int(round(float(ranks.get(sym, 50.0)))),
            "roe": roe,
            "quality_score": det["signal_score"],
            "box_end_date": str(df.index[-1])[:10],
            **det,
        })
    rows.sort(key=lambda r: (0 if r["stage"] == "CONFIRMED" else 1, -r["signal_score"], -r["wick_ratio_pct"]))
    conf = sum(1 for r in rows if r["stage"] == "CONFIRMED")
    dev = sum(1 for r in rows if r["stage"] == "DEVELOPING")
    exc = sum(1 for r in rows if r["signal_score"] >= 80)
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Candle Pattern",
        "subcategory": "Tweezers Bottom",
        "summary": {"total": len(rows), "confirmed": conf, "developing": dev, "strong_80_plus": exc, "near_breakout": dev, "fresh_breakout": conf},
        "study": backtest_tweezer_history(processed),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(TWEEZER_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
