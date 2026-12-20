import json, os, numpy as np, pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

ROUND_TRIP_COST = 0.0045
WINDOWS = (35, 48, 62, 78, 95)

def _col(df, names):
    if not hasattr(df, "columns"): return None
    for n in names:
        if n in df.columns: return pd.to_numeric(df[n], errors="coerce").to_numpy(dtype=float)
    return None

def _calc_rsi(closes, period=14):
    n = len(closes)
    rsi = np.full(n, 50.0, dtype=float)
    if n <= period: return rsi
    d = np.diff(closes)
    g, l = np.where(d > 0, d, 0.0), np.where(d < 0, -d, 0.0)
    ag, al = float(np.mean(g[:period])), float(np.mean(l[:period]))
    for i in range(period, n - 1):
        ag = (ag * (period - 1) + g[i]) / period
        al = (al * (period - 1) + l[i]) / period
        rsi[i + 1] = 100.0 if al == 0 else 100.0 - (100.0 / (1.0 + ag / al))
    return rsi

def _calc_atr_series(highs, lows, closes, period=14):
    n = len(closes)
    atr = np.full(n, np.nan, dtype=float)
    if n < period + 2: return atr
    tr = np.maximum(highs[1:] - lows[1:], np.maximum(np.abs(highs[1:] - closes[:-1]), np.abs(lows[1:] - closes[:-1])))
    for i in range(period, n): atr[i] = float(np.nanmean(tr[i - period : i]))
    return atr

def _find_pivots(vals, order=3, is_high=True, min_gap=6):
    n, idxs = len(vals), list()
    for i in range(order, n - order):
        v = vals[i]
        if not np.isfinite(v): continue
        left, right = vals[i - order : i], vals[i + 1 : i + order + 1]
        cond = (v >= np.nanmax(left) and v >= np.nanmax(right)) if is_high else (v <= np.nanmin(left) and v <= np.nanmin(right))
        if cond and (not idxs or (i - idxs[-1]) >= min_gap): idxs.append(i)
    return idxs

def _fit_channel(df, mode):
    if df is None or not hasattr(df, "columns") or len(df) < 210: return None
    closes, highs, lows, opens, vols = _col(df, ("Close", "close")), _col(df, ("High", "high")), _col(df, ("Low", "low")), _col(df, ("Open", "open")), _col(df, ("Volume", "volume"))
    if closes is None or highs is None or lows is None or vols is None: return None
    curr_close, prev_close = float(closes[-1]), float(closes[-2])
    curr_open = float(opens[-1]) if opens is not None and np.isfinite(opens[-1]) else prev_close
    curr_high, curr_low = float(highs[-1]), float(lows[-1])
    if curr_close < MIN_PRICE_INR: return None
    avg_vol20 = float(np.nanmean(vols[-21:-1])) if len(vols) >= 21 else float(np.nanmean(vols))
    if avg_vol20 <= 0 or (curr_close * avg_vol20) < MIN_TURNOVER_INR: return None
    atr_s = _calc_atr_series(highs[-120:], lows[-120:], closes[-120:], 14)
    atr14 = float(atr_s[-1]) if np.isfinite(atr_s[-1]) else curr_close * 0.022
    rsi_arr = _calc_rsi(closes[-120:], 14)
    curr_rsi = float(rsi_arr[-1])
    sma20, sma50, sma200 = float(np.nanmean(closes[-20:])), float(np.nanmean(closes[-50:])), float(np.nanmean(closes[-200:]))
    # Right-edge 25-bar slope check guarantees active channel direction matches current price trajectory
    s25, _ = np.polyfit(np.arange(25, dtype=float), closes[-26:-1], 1)
    s25_pct = (s25 / curr_close) * 100.0
    if mode == "ASC":
        if curr_rsi > 76.0 or not (curr_close > sma50 and sma20 >= sma50 * 0.995 and sma50 >= sma200 * 0.98 and s25_pct >= 0.08): return None
    elif mode == "DESC":
        if curr_close < sma200 * 0.90 or not (sma20 <= sma50 * 1.005 and s25_pct <= -0.04): return None
    elif mode == "HORIZ":
        if not (curr_close > sma50 * 0.98 and sma50 >= sma200 * 0.97 and abs(s25_pct) <= 0.08): return None
    best = None
    for win in WINDOWS:
        if len(closes) < win + 25: continue
        seg_c, seg_h, seg_l, seg_v = closes[-win:], highs[-win:], lows[-win:], vols[-win:]
        seg_o = opens[-win:] if opens is not None else seg_c.copy()
        seg_rsi = rsi_arr[-win:]
        if not (np.all(np.isfinite(seg_c)) and np.all(np.isfinite(seg_h)) and np.all(np.isfinite(seg_l))): continue
        hi_pivs = _find_pivots(seg_h[:-1], order=3, is_high=True, min_gap=6)
        lo_pivs = _find_pivots(seg_l[:-1], order=3, is_high=False, min_gap=6)
        if len(hi_pivs) < 2 or len(lo_pivs) < 2: continue
        if (win - 1 - hi_pivs[-1]) > 26 or (win - 1 - lo_pivs[-1]) > 28: continue
        m_hi, b_hi = np.polyfit(np.array(hi_pivs, dtype=float), seg_h[hi_pivs], 1)
        m_lo, b_lo = np.polyfit(np.array(lo_pivs, dtype=float), seg_l[lo_pivs], 1)
        mean_px = float(np.mean(seg_c[:-1]))
        if mean_px <= 0: continue
        sh_pct, sl_pct = (m_hi / mean_px) * 100.0, (m_lo / mean_px) * 100.0
        if mode == "ASC":
            if not (0.12 <= sh_pct <= 0.75 and 0.12 <= sl_pct <= 0.75): continue
            if seg_h[hi_pivs[-1]] <= seg_h[hi_pivs[0]] * 1.015 or seg_l[lo_pivs[-1]] <= seg_l[lo_pivs[0]] * 1.015: continue
            slope_diff = abs(m_hi - m_lo) / m_lo
            if slope_diff > 0.28: continue
        elif mode == "DESC":
            if not (-0.75 <= sh_pct <= -0.10 and -0.75 <= sl_pct <= -0.10): continue
            if seg_h[hi_pivs[-1]] >= seg_h[hi_pivs[0]] * 0.985 or seg_l[lo_pivs[-1]] >= seg_l[lo_pivs[0]] * 0.985: continue
            if seg_l[lo_pivs[-1]] > np.min(seg_l[:-1]) * 1.02: continue
            slope_diff = abs(m_hi - m_lo) / abs(m_hi)
            if slope_diff > 0.28: continue
        elif mode == "HORIZ":
            if abs(sh_pct) > 0.065 or abs(sl_pct) > 0.065: continue
            half = (win - 1) // 2
            s1, _ = np.polyfit(np.arange(half, dtype=float), seg_c[:half], 1)
            s2, _ = np.polyfit(np.arange(win - 1 - half, dtype=float), seg_c[half:-1], 1)
            if abs((s1 / mean_px) * 100.0) > 0.12 or abs((s2 / mean_px) * 100.0) > 0.12: continue
            slope_diff = (abs(sh_pct) + abs(sl_pct)) / 0.13
        x = np.arange(win, dtype=float)
        upper_rail = m_hi * x + b_hi
        lower_rail = m_lo * x + b_lo
        upper_rail = upper_rail + float(np.max(seg_h[hi_pivs] - upper_rail[hi_pivs]))
        lower_rail = lower_rail + float(np.min(seg_l[lo_pivs] - lower_rail[lo_pivs]))
        curr_upper, curr_lower = float(upper_rail[-1]), float(lower_rail[-1])
        width = curr_upper - curr_lower
        width_pct = (width / curr_upper) * 100.0 if curr_upper > 0 else 0.0
        if width <= 0 or width_pct < 5.0 or width_pct > 24.0: continue
        if width < 2.2 * atr14 or width > 8.5 * atr14: continue
        inside_mask = (seg_c[:-1] <= upper_rail[:-1] + 0.25 * atr14) & (seg_c[:-1] >= lower_rail[:-1] - 0.25 * atr14)
        if float(np.mean(inside_mask)) < 0.92 or curr_close < curr_lower - 0.30 * atr14: continue
        rej_scores = list()
        for idx in lo_pivs:
            rng = float(seg_h[idx] - seg_l[idx])
            if rng <= 0: continue
            lw = max(0.0, min(float(seg_o[idx]), float(seg_c[idx])) - float(seg_l[idx])) / rng
            cp = (float(seg_c[idx]) - float(seg_l[idx])) / rng
            rej_scores.append(0.55 * lw + 0.45 * cp)
        rej_pct = round(float(np.mean(rej_scores)) * 100.0, 1) if rej_scores else 0.0
        if rej_pct < (30.0 if mode == "DESC" else 36.0): continue
        rsi_div = round(float(seg_rsi[lo_pivs[-1]] - seg_rsi[lo_pivs[0]]), 1)
        if mode == "DESC" and rsi_div < -0.5: continue
        diffs = np.diff(seg_c)
        dn_vols = seg_v[1:][diffs < 0]
        pb_rvol = round(float(np.nanmean(dn_vols)) / avg_vol20, 2) if len(dn_vols) else 1.0
        if pb_rvol > 1.15: continue
        seg_rng = seg_h - seg_l
        vr = seg_rng > 0
        clv = np.zeros_like(seg_c)
        clv[vr] = ((seg_c[vr] - seg_l[vr]) - (seg_h[vr] - seg_c[vr])) / seg_rng[vr]
        tot_v = float(np.nansum(seg_v))
        clv_flow = round(float(np.nansum(seg_v * clv)) / tot_v, 3) if tot_v > 0 else 0.0
        if clv_flow < (-0.22 if mode == "DESC" else -0.05): continue
        gap_u = ((curr_close - curr_upper) / curr_upper) * 100.0
        gap_l = ((curr_close - curr_lower) / curr_lower) * 100.0
        vol_ratio = round(float(vols[-1]) / avg_vol20, 2)
        bar_rng = curr_high - curr_low
        c_str = ((curr_close - curr_low) / bar_rng) if bar_rng > 0 else 0.5
        if gap_u > 8.0: continue
        if gap_u > 4.5:
            stage, sub_stage = "EXTENDED", "EXTENDED"
            entry_px = round(curr_close, 2)
            stop_px = round(max(curr_lower - 0.4 * atr14, entry_px - 2.3 * atr14), 2)
            target_px = round(curr_upper + width, 2)
        elif curr_close > curr_upper and vol_ratio >= 1.20 and curr_close > curr_open and c_str >= 0.55:
            stage, sub_stage = "CONFIRMED", "BREAKOUT"
            entry_px = round(curr_close, 2)
            stop_px = round(max(curr_lower - 0.4 * atr14, entry_px - 2.3 * atr14), 2)
            target_px = round(curr_upper + width, 2)
        elif -3.8 <= gap_u <= 0.0:
            stage, sub_stage = "DEVELOPING", "UPPER COIL"
            entry_px = round(curr_upper * 1.001, 2)
            stop_px = round(max(curr_lower - 0.4 * atr14, entry_px - 2.3 * atr14), 2)
            target_px = round(curr_upper + width, 2)
        elif mode in ("ASC", "HORIZ") and -0.3 <= gap_l <= 2.4 and curr_close > curr_open and c_str >= 0.55:
            stage, sub_stage = "DEVELOPING", ("LOWER BOUNCE" if mode == "ASC" else "FLOOR BOUNCE")
            entry_px = round(curr_close * 1.001, 2)
            stop_px = round(curr_lower - 1.4 * atr14, 2)
            target_px = round(curr_upper, 2)
        else: continue
        risk_pct = round(((entry_px - stop_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
        reward_pct = round(((target_px - entry_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
        if risk_pct <= 0.5 or (reward_pct / risk_pct) < 1.6: continue
        pts_geom = min(25.0, (len(hi_pivs) + len(lo_pivs)) * 4.5 + max(0.0, 1.0 - slope_diff) * 8.0)
        pts_rej = min(15.0, max(0.0, (rej_pct - 25.0) * 0.38))
        pts_vol = min(20.0, max(0.0, (1.18 - pb_rvol) * 26.0) + min(10.0, max(0.0, (clv_flow + 0.05) * 40.0)))
        pts_rsi = min(10.0, max(0.0, 5.0 + rsi_div * 0.7)) if mode == "DESC" else (10.0 if 45.0 <= curr_rsi <= 74.0 else 5.0)
        pts_dma = (7.5 if curr_close > sma20 else 0.0) + (7.5 if curr_close > sma50 else 0.0)
        edge_dist = abs(gap_l) if "BOUNCE" in sub_stage else abs(gap_u)
        pts_edge = 15.0 if edge_dist <= 1.5 else (10.0 if edge_dist <= 2.5 else 6.0)
        inst_score = round(min(100.0, pts_geom + pts_rej + pts_vol + pts_rsi + pts_dma + pts_edge), 1)
        if inst_score < 64.0: continue
        rsi_str = f"RSI {rsi_div:+.1f}" if mode == "DESC" else f"RSI {curr_rsi:.0f}"
        fp_lbl = f"{sub_stage} | Rej {rej_pct:.0f}% | PB {pb_rvol:.2f}x | {rsi_str} | CLV {clv_flow:+.2f}"
        cand = (len(hi_pivs) + len(lo_pivs), inst_score, -edge_dist, {"touches": len(hi_pivs) + len(lo_pivs), "upper_touches": len(hi_pivs), "lower_touches": len(lo_pivs), "r_squared": round(max(0.0, 1.0 - slope_diff), 3), "slope_pct_day": round(sl_pct, 3), "channel_pos_pct": round(((curr_close - curr_lower) / width) * 100.0, 1), "box_days": win, "close": round(curr_close, 2), "box_top": round(curr_upper, 2), "box_floor": round(curr_lower, 2), "mid_stop": stop_px, "entry": entry_px, "target": target_px, "box_height_pct": round(width_pct, 2), "gap_to_top_pct": round(gap_l if "BOUNCE" in sub_stage else gap_u, 2), "risk_pct": risk_pct, "reward_pct": reward_pct, "rr_ratio": round(reward_pct / risk_pct, 2), "vol_ratio": vol_ratio, "gap_open_pct": round(((curr_open - prev_close) / prev_close) * 100.0, 2) if prev_close > 0 else 0.0, "absorption_pct": rej_pct, "pb_rvol": pb_rvol, "rsi_val": round(curr_rsi, 1), "up_down_ratio": clv_flow, "sub_stage": sub_stage, "footprint": fp_lbl, "inst_score": inst_score, "stage": stage, "box_start_date": str(df.index[-win])[:10], "box_end_date": str(df.index[-1])[:10]})
        if best is None or cand[:3] > best[:3]: best = cand
    return best[3] if best is not None else None

def _run_study(processed, mode):
    rets, wins = list(), 0
    for df in processed.values():
        if df is None or not hasattr(df, "columns") or len(df) < 245: continue
        for off in range(25, 225, 15):
            det = _fit_channel(df.iloc[:-off], mode)
            if not det or not (det["stage"] == "CONFIRMED" or ("BOUNCE" in det["sub_stage"] and abs(det["gap_to_top_pct"]) <= 1.2)): continue
            fwd = df.iloc[-off : -off + 25]
            closes, lows, highs = _col(fwd, ("Close", "close")), _col(fwd, ("Low", "low")), _col(fwd, ("High", "high"))
            if closes is None or lows is None or highs is None or len(closes) < 5: continue
            entry, stop, target, exit_px = det["entry"], det["mid_stop"], det["target"], float(closes[-1])
            for lo, hi in zip(lows, highs):
                if lo <= stop: exit_px = stop; break
                if hi >= target: exit_px = target; break
            net = ((exit_px - entry) / entry) - ROUND_TRIP_COST
            rets.append(net * 100.0)
            if net > 0: wins += 1
    n = len(rets)
    return {"trades": n, "win_rate": round((wins / n) * 100.0, 1) if n else 0.0, "avg_return_pct": round(float(np.mean(rets)), 2) if n else 0.0, "cost_pct": round(ROUND_TRIP_COST * 100.0, 2)}

def _build_report(processed, fundamentals, sector_map, updated_ist, session_mode, mode, subcat, out_path):
    rs_scores = {}
    for sym, df in processed.items():
        if df is not None and hasattr(df, "columns") and len(df) >= 65:
            c = _col(df, ("Close", "close"))
            if c is not None and c[-64] > 0: rs_scores[sym] = (c[-1] - c[-64]) / c[-64]
    sorted_syms = sorted(rs_scores, key=rs_scores.get)
    rs_rank_map = {sym: int(round((idx / max(1, len(sorted_syms) - 1)) * 99)) + 1 for idx, sym in enumerate(sorted_syms)}
    setups = list()
    for sym, df in processed.items():
        det = _fit_channel(df, mode)
        if not det: continue
        frec = fundamentals.get(sym) if isinstance(fundamentals, dict) else None
        roe = float(frec.get("roe", 0.0)) if isinstance(frec, dict) and frec.get("roe") is not None else 0.0
        rs_rank = rs_rank_map.get(sym, 50)
        q_score = int(round(min(100.0, det["inst_score"] * 0.80 + (rs_rank / 100.0) * 20.0)))
        row = {"ticker": sym.replace(".NS", ""), "exchange": "NSE", "sector": sector_map.get(sym, "OTHER"), "rs_rank": rs_rank, "roe": round(roe, 1), "quality_score": q_score, **det}
        if q_score >= 66: setups.append(row)
    stage_order = {"CONFIRMED": 0, "DEVELOPING": 1, "EXTENDED": 2}
    setups.sort(key=lambda x: (stage_order.get(x["stage"], 9), -x["quality_score"], -x["touches"]))
    confirmed = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    developing = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    near_brk = sum(1 for x in setups if x["stage"] == "DEVELOPING" and abs(x["gap_to_top_pct"]) <= 2.5)
    report = {"updated_ist": updated_ist, "session_mode": session_mode, "category": "Chart Patterns", "subcategory": subcat, "summary": {"total": len(setups), "confirmed": confirmed, "developing": developing, "rejected": 0, "near_breakout": near_brk, "fresh_breakout": confirmed}, "study": _run_study(processed, mode), "setups": setups}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f: json.dump(report, f, indent=2)
    return report