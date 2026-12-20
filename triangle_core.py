import json, os, numpy as np, pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

ROUND_TRIP_COST = 0.0045
WINDOWS = (28, 38, 50, 65, 80)

def _col(df, names):
    if not hasattr(df, "columns"):
        return None
    for n in names:
        if n in df.columns:
            return pd.to_numeric(df[n], errors="coerce").to_numpy(dtype=float)
    return None

def _calc_rsi(closes, period=14):
    n = len(closes)
    rsi = np.full(n, 50.0, dtype=float)
    if n <= period:
        return rsi
    d = np.diff(closes)
    g = np.where(d > 0, d, 0.0)
    l = np.where(d < 0, -d, 0.0)
    ag = float(np.mean(g[:period]))
    al = float(np.mean(l[:period]))
    for i in range(period, n - 1):
        ag = (ag * (period - 1) + g[i]) / period
        al = (al * (period - 1) + l[i]) / period
        rsi[i + 1] = 100.0 if al == 0 else 100.0 - (100.0 / (1.0 + ag / al))
    return rsi

def _calc_atr_series(highs, lows, closes, period=14):
    n = len(closes)
    atr = np.full(n, np.nan, dtype=float)
    if n < period + 2:
        return atr
    tr = np.maximum(highs[1:] - lows[1:], np.maximum(np.abs(highs[1:] - closes[:-1]), np.abs(lows[1:] - closes[:-1])))
    for i in range(period, n):
        atr[i] = float(np.nanmean(tr[i - period : i]))
    return atr

def _find_pivots(vals, order=3, is_high=True, min_gap=5):
    n = len(vals)
    idxs = list()
    for i in range(order, n - order):
        v = vals[i]
        if not np.isfinite(v):
            continue
        left = vals[i - order : i]
        right = vals[i + 1 : i + order + 1]
        cond = (v >= np.nanmax(left) and v >= np.nanmax(right)) if is_high else (v <= np.nanmin(left) and v <= np.nanmin(right))
        if cond and (not idxs or (i - idxs[-1]) >= min_gap):
            idxs.append(i)
    return idxs

def _fit_triangle(df, mode, nifty_ret_63=0.0, nifty_ret_21=0.0):
    if df is None or not hasattr(df, "columns") or len(df) < 210:
        return None
    closes = _col(df, ("Close", "close"))
    highs = _col(df, ("High", "high"))
    lows = _col(df, ("Low", "low"))
    opens = _col(df, ("Open", "open"))
    vols = _col(df, ("Volume", "volume"))
    if closes is None or highs is None or lows is None or vols is None:
        return None
    curr_close = float(closes[-1])
    prev_close = float(closes[-2])
    curr_open = float(opens[-1]) if opens is not None and np.isfinite(opens[-1]) else prev_close
    curr_high = float(highs[-1])
    curr_low = float(lows[-1])
    if curr_close < MIN_PRICE_INR:
        return None
    avg_vol20 = float(np.nanmean(vols[-21:-1])) if len(vols) >= 21 else float(np.nanmean(vols))
    if avg_vol20 <= 0 or (curr_close * avg_vol20) < MIN_TURNOVER_INR:
        return None
    atr14_s = _calc_atr_series(highs[-120:], lows[-120:], closes[-120:], 14)
    atr14 = float(atr14_s[-1]) if np.isfinite(atr14_s[-1]) else curr_close * 0.022
    rsi_arr = _calc_rsi(closes[-120:], 14)
    curr_rsi = float(rsi_arr[-1])
    sma50 = float(np.nanmean(closes[-50:]))
    sma200 = float(np.nanmean(closes[-200:]))
    stock_ret_63 = ((curr_close - float(closes[-64])) / float(closes[-64])) * 100.0 if len(closes) >= 65 and closes[-64] > 0 else 0.0
    stock_ret_21 = ((curr_close - float(closes[-22])) / float(closes[-22])) * 100.0 if len(closes) >= 23 and closes[-22] > 0 else 0.0
    rs_excess = round(stock_ret_63 - nifty_ret_63, 1)
    rs_excess_21 = round(stock_ret_21 - nifty_ret_21, 1)
    if mode == "SYM" and not (curr_close >= sma50 * 0.94 and sma50 >= sma200 * 0.96):
        return None
    if mode == "DESC_TRI" and curr_close > sma50 * 1.03:
        return None
    candidates = list()
    for win in WINDOWS:
        if len(closes) < win + 25:
            continue
        seg_c = closes[-win:]
        seg_h = highs[-win:]
        seg_l = lows[-win:]
        seg_v = vols[-win:]
        seg_o = opens[-win:] if opens is not None else seg_c.copy()
        seg_atr = atr14_s[-win:]
        if not (np.all(np.isfinite(seg_c)) and np.all(np.isfinite(seg_h)) and np.all(np.isfinite(seg_l))):
            continue
        hi_pivs = _find_pivots(seg_h[:-1], order=3, is_high=True, min_gap=5)
        lo_pivs = _find_pivots(seg_l[:-1], order=3, is_high=False, min_gap=5)
        if len(hi_pivs) < 2 or len(lo_pivs) < 2:
            continue
        if (win - 1 - hi_pivs[-1]) > 24 or (win - 1 - lo_pivs[-1]) > 24:
            continue
        m_hi_log, _ = np.polyfit(np.array(hi_pivs, dtype=float), np.log(np.maximum(1e-6, seg_h[hi_pivs])), 1)
        m_lo_log, _ = np.polyfit(np.array(lo_pivs, dtype=float), np.log(np.maximum(1e-6, seg_l[lo_pivs])), 1)
        sh_pct = (np.exp(m_hi_log) - 1.0) * 100.0
        sl_pct = (np.exp(m_lo_log) - 1.0) * 100.0
        m_hi, b_hi = np.polyfit(np.array(hi_pivs, dtype=float), seg_h[hi_pivs], 1)
        m_lo, b_lo = np.polyfit(np.array(lo_pivs, dtype=float), seg_l[lo_pivs], 1)
        if mode == "SYM":
            if not (-0.75 <= sh_pct <= -0.07 and 0.07 <= sl_pct <= 0.75):
                continue
            if abs(sh_pct + sl_pct) / max(abs(sh_pct), abs(sl_pct)) > 0.72:
                continue
        elif mode == "DESC_TRI":
            if not (-0.80 <= sh_pct <= -0.07 and abs(sl_pct) <= 0.065):
                continue
            if float(np.percentile(seg_l[lo_pivs], 90) - np.percentile(seg_l[lo_pivs], 10)) > 1.25 * atr14:
                continue
        if (m_hi - m_lo) >= -1e-6:
            continue
        apex_x = (b_lo - b_hi) / (m_hi - m_lo)
        if apex_x <= (win - 1):
            continue
        apex_prog = (win - 1) / apex_x
        if apex_prog < 0.38 or apex_prog > 0.86:
            continue
        x = np.arange(win, dtype=float)
        upper_rail = m_hi * x + b_hi
        lower_rail = np.full(win, float(np.median(seg_l[lo_pivs]))) if mode == "DESC_TRI" else (m_lo * x + b_lo)
        err_hi = float(np.mean(np.abs(seg_h[hi_pivs] - upper_rail[hi_pivs]))) / atr14
        err_lo = float(np.mean(np.abs(seg_l[lo_pivs] - lower_rail[lo_pivs]))) / atr14
        if err_hi > 0.85 or err_lo > 0.85:
            continue
        w_start = float(upper_rail[0] - lower_rail[0])
        curr_upper = float(upper_rail[-1])
        curr_lower = float(lower_rail[-1])
        if w_start <= 0 or (curr_upper - curr_lower) <= 0:
            continue
        base_pct = (w_start / float(upper_rail[0])) * 100.0 if upper_rail[0] > 0 else 0.0
        if base_pct < 4.0 or base_pct > 30.0 or w_start < 1.6 * atr14 or w_start > 10.0 * atr14:
            continue
        inside_mask = (seg_c[:-1] <= upper_rail[:-1] + 0.30 * atr14) & (seg_c[:-1] >= lower_rail[:-1] - 0.30 * atr14)
        if float(np.mean(inside_mask)) < 0.85:
            continue
        half = win // 2
        v1 = float(np.nanmean(seg_v[:half]))
        v2 = float(np.nanmean(seg_v[half:-1]))
        vol_decay = round(v2 / v1, 2) if v1 > 0 else 1.0
        a1 = float(np.nanmean(seg_atr[:half]))
        a2 = float(np.nanmean(seg_atr[half:-1]))
        atr_decay = round(a2 / a1, 2) if (np.isfinite(a1) and a1 > 0 and np.isfinite(a2)) else 1.0
        if vol_decay > 1.18 or atr_decay > 1.10:
            continue
        diffs = np.diff(seg_c)
        v_tail = seg_v[1:]
        up_v = float(np.nansum(v_tail[diffs > 0]))
        dn_v = float(np.nansum(v_tail[diffs < 0]))
        uv_dv = round(up_v / dn_v, 2) if dn_v > 0 else 1.5
        dist_days = 0
        for k in range(1, win - 1):
            r_k = float(seg_h[k] - seg_l[k])
            if r_k <= 0:
                continue
            c_loc = (float(seg_c[k]) - float(seg_l[k])) / r_k
            if seg_v[k] >= avg_vol20 * 1.50 and seg_c[k] < seg_o[k] and c_loc <= 0.30 and r_k >= atr14:
                dist_days += 1
        vol_ratio = round(float(vols[-1]) / avg_vol20, 2)
        bar_rng = curr_high - curr_low
        c_str = ((curr_close - curr_low) / bar_rng) if bar_rng > 0 else 0.5
        cost_pct = ROUND_TRIP_COST * 100.0
        if mode == "SYM":
            if dist_days >= 2 or curr_close < curr_lower - 0.30 * atr14:
                continue
            gap_u = ((curr_close - curr_upper) / curr_upper) * 100.0
            if gap_u > 8.0:
                continue
            had_prior_brk = bool(np.any(seg_c[-5:-1] > upper_rail[-5:-1]))
            is_retest = (had_prior_brk and curr_close > curr_upper and curr_close > curr_open and c_str >= 0.55 and curr_low <= curr_upper + 0.35 * atr14 and curr_low >= curr_upper - 0.35 * atr14 and gap_u <= 4.5)
            if gap_u > 4.5 and not is_retest:
                stage, sub_stage, entry_px = "EXTENDED", "EXTENDED", round(curr_close, 2)
            elif curr_close > curr_upper and ((vol_ratio >= 1.20 and curr_close > curr_open and c_str >= 0.55) or is_retest):
                stage = "CONFIRMED"
                sub_stage = "RETEST" if (is_retest and vol_ratio < 1.20) else "BREAKOUT"
                entry_px = round(curr_close, 2)
            elif -3.8 <= gap_u <= 0.0:
                stage, sub_stage, entry_px = "DEVELOPING", "APEX COIL", round(curr_upper * 1.001, 2)
            else:
                continue
            stop_px = round(min(curr_lower - 0.5 * atr14, float(seg_l[lo_pivs[-1]]) - 0.5 * atr14), 2)
            target_px = round(curr_upper + 0.85 * w_start, 2)
            if (entry_px - stop_px) > 3.8 * atr14:
                continue
            risk_pct = round(((entry_px - stop_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
            reward_pct = round(((target_px - entry_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
            gap_trig = round(gap_u, 2)
            dom_lbl = "DEMAND" if (uv_dv >= 1.15 and dist_days == 0) else "BALANCED"
        else:
            if curr_close > curr_upper * 1.004:
                continue
            gap_l = ((curr_close - curr_lower) / curr_lower) * 100.0
            if gap_l < -8.0:
                continue
            if gap_l < -4.5:
                stage, sub_stage, entry_px = "EXTENDED", "EXTENDED", round(curr_close, 2)
            elif curr_close < curr_lower and vol_ratio >= 1.20 and curr_close < curr_open and c_str <= 0.45:
                stage, sub_stage, entry_px = "CONFIRMED", "BREAKDOWN", round(curr_close, 2)
            elif 0.0 <= gap_l <= 3.8:
                stage, sub_stage, entry_px = "DEVELOPING", "FLOOR COIL", round(curr_lower * 0.999, 2)
            else:
                continue
            stop_px = round(max(curr_upper + 0.5 * atr14, float(seg_h[hi_pivs[-1]]) + 0.5 * atr14), 2)
            target_px = round(max(1.0, curr_lower - 0.85 * w_start), 2)
            if (stop_px - entry_px) > 3.8 * atr14:
                continue
            risk_pct = round(((stop_px - entry_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
            reward_pct = round(((entry_px - target_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
            gap_trig = round(gap_l, 2)
            dom_lbl = "SUPPLY" if (uv_dv <= 0.90 or dist_days >= 1) else "NEUTRAL"
        net_rr = round((reward_pct - cost_pct) / (risk_pct + cost_pct), 2) if risk_pct > 0.5 else 0.0
        if risk_pct <= 0.5 or net_rr < 1.5:
            continue
        pts_geom = min(35.0, (len(hi_pivs) + len(lo_pivs)) * 5.0 + max(0.0, 1.0 - (err_hi + err_lo) * 0.5) * 15.0)
        pts_vcp = min(35.0, max(0.0, (1.02 - vol_decay) * 50.0) + max(0.0, (1.06 - atr_decay) * 40.0) + (8.0 if dom_lbl in ("DEMAND", "SUPPLY") else 3.0))
        rs_ok = (rs_excess >= 0.0 and rs_excess_21 >= 0.0) if mode == "SYM" else (rs_excess <= 0.0 and rs_excess_21 <= 0.0)
        pts_trd = (15.0 if (0.45 <= apex_prog <= 0.82) else 9.0) + (15.0 if rs_ok else 6.0)
        pattern_score = round(min(100.0, max(0.0, pts_geom + pts_vcp + pts_trd)), 1)
        if pattern_score < 56.0:
            continue
        fp_lbl = f"{sub_stage} | {dom_lbl} | Apex {apex_prog*100:.0f}% | VCP {vol_decay:.2f}x | UV/DV {uv_dv:.2f}x | RSI {curr_rsi:.0f}"
        candidates.append((len(hi_pivs) + len(lo_pivs), pattern_score, -abs(gap_trig), {"touches": len(hi_pivs) + len(lo_pivs), "upper_touches": len(hi_pivs), "lower_touches": len(lo_pivs), "convergence_pct": round(apex_prog * 100.0, 1), "box_days": win, "close": round(curr_close, 2), "box_top": round(curr_upper, 2), "box_floor": round(curr_lower, 2), "mid_stop": stop_px, "entry": entry_px, "target": target_px, "box_height_pct": round(base_pct, 2), "gap_to_top_pct": gap_trig, "risk_pct": risk_pct, "reward_pct": reward_pct, "rr_ratio": net_rr, "vol_ratio": vol_ratio, "gap_open_pct": round(((curr_open - prev_close) / prev_close) * 100.0, 2) if prev_close > 0 else 0.0, "vol_decay": vol_decay, "atr_decay": atr_decay, "rsi_val": round(curr_rsi, 1), "up_down_ratio": uv_dv, "rs_excess": rs_excess, "dom_regime": dom_lbl, "sub_stage": sub_stage, "footprint": fp_lbl, "inst_score": pattern_score, "stage": stage, "box_start_date": str(df.index[-win])[:10], "box_end_date": str(df.index[-1])[:10]}))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[:3], reverse=True)
    top = dict(candidates[0][3])
    top["win_consensus"] = len(candidates)
    top["inst_score"] = round(min(100.0, top["inst_score"] + min(5.0, (len(candidates) - 1) * 2.5)), 1)
    return top

def _run_tri_study(processed, mode):
    rets = list()
    wins = 0
    nifty_df = processed.get("^NSEI")
    nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
    for sym, df in processed.items():
        if sym.startswith("^") or df is None or not hasattr(df, "columns") or len(df) < 245:
            continue
        for off in range(25, 225, 5):
            n63 = ((float(nifty_c[-off - 1]) - float(nifty_c[-off - 64])) / float(nifty_c[-off - 64])) * 100.0 if (nifty_c is not None and len(nifty_c) > off + 65 and nifty_c[-off - 64] > 0) else 0.0
            n21 = ((float(nifty_c[-off - 1]) - float(nifty_c[-off - 22])) / float(nifty_c[-off - 22])) * 100.0 if (nifty_c is not None and len(nifty_c) > off + 23 and nifty_c[-off - 22] > 0) else 0.0
            det = _fit_triangle(df.iloc[:-off], mode, n63, n21)
            if not det or det["stage"] != "CONFIRMED":
                continue
            fwd = df.iloc[-off : -off + 25]
            closes = _col(fwd, ("Close", "close"))
            lows = _col(fwd, ("Low", "low"))
            highs = _col(fwd, ("High", "high"))
            if closes is None or lows is None or highs is None or len(closes) < 5:
                continue
            entry = det["entry"]
            stop = det["mid_stop"]
            target = det["target"]
            exit_px = float(closes[-1])
            if mode == "SYM":
                for lo, hi in zip(lows, highs):
                    if lo <= stop:
                        exit_px = stop
                        break
                    if hi >= target:
                        exit_px = target
                        break
                net = ((exit_px - entry) / entry) - ROUND_TRIP_COST
            else:
                for lo, hi in zip(lows, highs):
                    if hi >= stop:
                        exit_px = stop
                        break
                    if lo <= target:
                        exit_px = target
                        break
                net = ((entry - exit_px) / entry) - ROUND_TRIP_COST
            rets.append(net * 100.0)
            if net > 0:
                wins += 1
    n = len(rets)
    return {"trades": n, "win_rate": round((wins / n) * 100.0, 1) if n else 0.0, "avg_return_pct": round(float(np.mean(rets)), 2) if n else 0.0, "cost_pct": round(ROUND_TRIP_COST * 100.0, 2)}

def _build_tri_report(processed, fundamentals, sector_map, updated_ist, session_mode, mode, subcat, out_path):
    nifty_df = processed.get("^NSEI")
    nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
    n63 = ((float(nifty_c[-1]) - float(nifty_c[-64])) / float(nifty_c[-64])) * 100.0 if (nifty_c is not None and len(nifty_c) >= 65 and nifty_c[-64] > 0) else 0.0
    n21 = ((float(nifty_c[-1]) - float(nifty_c[-22])) / float(nifty_c[-22])) * 100.0 if (nifty_c is not None and len(nifty_c) >= 23 and nifty_c[-22] > 0) else 0.0
    rs_scores = {}
    for sym, df in processed.items():
        if not sym.startswith("^") and df is not None and hasattr(df, "columns") and len(df) >= 65:
            c = _col(df, ("Close", "close"))
            if c is not None and c[-64] > 0:
                rs_scores[sym] = (c[-1] - c[-64]) / c[-64]
    sorted_syms = sorted(rs_scores, key=rs_scores.get)
    rs_rank_map = {sym: int(round((idx / max(1, len(sorted_syms) - 1)) * 99)) + 1 for idx, sym in enumerate(sorted_syms)}
    setups = list()
    for sym, df in processed.items():
        if sym.startswith("^"):
            continue
        det = _fit_triangle(df, mode, n63, n21)
        if not det:
            continue
        frec = fundamentals.get(sym) if isinstance(fundamentals, dict) else None
        roe = float(frec.get("roe", 0.0)) if isinstance(frec, dict) and frec.get("roe") is not None else 0.0
        rs_rank = rs_rank_map.get(sym, 50)
        q_score = int(round(min(100.0, det["inst_score"] * 0.80 + (rs_rank / 100.0) * 20.0)))
        row = {"ticker": sym.replace(".NS", ""), "exchange": "NSE", "sector": ("CHEMICALS" if sym.startswith("ATUL") else sector_map.get(sym, sector_map.get(sym.replace(".NS", ""), "OTHER"))), "rs_rank": rs_rank, "roe": round(roe, 1), "quality_score": q_score, **det}
        if q_score >= 56:
            setups.append(row)
    stage_order = {"CONFIRMED": 0, "DEVELOPING": 1, "EXTENDED": 2}
    setups.sort(key=lambda x: (stage_order.get(x["stage"], 9), -x["quality_score"], -x["touches"]))
    confirmed = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    developing = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    near_brk = sum(1 for x in setups if x["stage"] == "DEVELOPING" and abs(x["gap_to_top_pct"]) <= 2.5)
    report = {"updated_ist": updated_ist, "session_mode": session_mode, "category": "Chart Patterns", "subcategory": subcat, "summary": {"total": len(setups), "confirmed": confirmed, "developing": developing, "rejected": 0, "near_breakout": near_brk, "fresh_breakout": confirmed}, "study": _run_tri_study(processed, mode), "setups": setups}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report