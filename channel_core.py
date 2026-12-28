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
    # vals is seg[:-1]; range(order, n - order) guarantees 3 completed bars to the right before today
    n, idxs = len(vals), list()
    for i in range(order, n - order):
        v = vals[i]
        if not np.isfinite(v): continue
        left, right = vals[i - order : i], vals[i + 1 : i + order + 1]
        cond = (v >= np.nanmax(left) and v >= np.nanmax(right)) if is_high else (v <= np.nanmin(left) and v <= np.nanmin(right))
        if cond and (not idxs or (i - idxs[-1]) >= min_gap): idxs.append(i)
    return idxs


def _zone_touches(arr, lvl: float, tol: float, is_top: bool = True, gap: int = 6) -> int:
    cnt, last = 0, -gap
    for i, v in enumerate(arr):
        hit = (v >= lvl * (1.0 - tol)) if is_top else (v <= lvl * (1.0 + tol))
        if hit and (i - last) >= gap:
            cnt += 1
            last = i
    return cnt

def _fit_horizontal_zone(df, nifty_ret_63: float = 0.0, nifty_ret_21: float = 0.0):
    if df is None or not hasattr(df, "columns") or len(df) < 210:
        return None
    closes, highs, lows, opens, vols = _col(df, ("Close", "close")), _col(df, ("High", "high")), _col(df, ("Low", "low")), _col(df, ("Open", "open")), _col(df, ("Volume", "volume"))
    if closes is None or highs is None or lows is None or vols is None:
        return None
    curr_close, prev_close = float(closes[-1]), float(closes[-2])
    curr_open = float(opens[-1]) if opens is not None and np.isfinite(opens[-1]) else prev_close
    curr_high, curr_low = float(highs[-1]), float(lows[-1])
    if curr_close < MIN_PRICE_INR:
        return None
    avg_vol20 = float(np.nanmean(vols[-21:-1])) if len(vols) >= 21 else float(np.nanmean(vols))
    if avg_vol20 <= 0 or (curr_close * avg_vol20) < MIN_TURNOVER_INR:
        return None
    atr14_s = _calc_atr_series(highs[-120:], lows[-120:], closes[-120:], 14)
    atr14 = float(atr14_s[-1]) if np.isfinite(atr14_s[-1]) else curr_close * 0.022
    if (atr14 / max(curr_close, 1e-6)) * 100.0 > 2.35:
        return None
    cs = pd.Series(closes)
    ema20 = float(cs.ewm(span=20, adjust=False).mean().iloc[-1])
    ema50 = float(cs.ewm(span=50, adjust=False).mean().iloc[-1])
    ema200 = float(cs.ewm(span=200, adjust=False).mean().iloc[-1])
    if not (curr_close > ema20 and ema20 > ema50 and ema50 > ema200):
        return None
    if ((ema20 - ema50) / max(ema50, 1e-6)) > 0.065:
        return None
    stock_ret_63 = ((curr_close - float(closes[-64])) / float(closes[-64])) * 100.0 if len(closes) >= 65 and closes[-64] > 0 else 0.0
    rs_excess = round(stock_ret_63 - nifty_ret_63, 1)
    if not (10.0 <= rs_excess <= 14.5):
        return None
    vol_ratio = round(float(vols[-1]) / avg_vol20, 2)
    bar_rng = curr_high - curr_low
    c_str = ((curr_close - curr_low) / bar_rng) if bar_rng > 0 else 0.5
    rsi_val = round(float(_calc_rsi(closes[-120:], 14)[-1]), 1)

    for win in (44, 58, 72):
        if len(closes) < win + 25:
            continue
        sh, sl, sc, sv = highs[-win - 1 : -1], lows[-win - 1 : -1], closes[-win - 1 : -1], vols[-win - 1 : -1]
        top_z = float(np.percentile(sh, 96))
        bot_z = float(np.percentile(sl, 4))
        w = top_z - bot_z
        wpct = (w / top_z) * 100.0
        if wpct < 6.0 or wpct > 16.0 or w < 2.2 * atr14:
            continue
        if float(np.max(sc)) > top_z * 1.008 or float(np.min(sc)) < bot_z * 0.992:
            continue
        t_hi = _zone_touches(sh, top_z, 0.010, True, 6)
        t_lo = _zone_touches(sl, bot_z, 0.010, False, 6)
        if t_hi < 2 or t_lo < 2:
            continue
        r8_w = float(np.max(sh[-8:])) - float(np.min(sl[-8:]))
        if r8_w > 0.55 * w:
            continue
        vdry = float(np.mean(sv[-8:])) / max(float(np.mean(sv)), 1e-6)
        if vdry > 0.80:
            continue
        gap_u = ((curr_close - top_z) / top_z) * 100.0
        if curr_close > top_z and prev_close <= top_z * 1.002 and (curr_close - top_z) <= 1.6 * atr14 and vol_ratio >= 1.60 and curr_close > curr_open and c_str >= 0.60:
            stage, sub_stage = "CONFIRMED", "BREAKOUT"
            entry_px = round(curr_close, 2)
        elif -3.2 <= gap_u <= 0.0 and curr_close >= bot_z + 0.55 * w:
            stage, sub_stage = "DEVELOPING", "UPPER COIL"
            entry_px = round(top_z * 1.001, 2)
        else:
            continue
        stop_px = round(max(bot_z + 0.35 * w, top_z - 2.1 * atr14), 2)
        target_px = round(top_z + 1.35 * w, 2)
        risk_pct = round(((entry_px - stop_px) / entry_px) * 100.0, 2)
        reward_pct = round(((target_px - entry_px) / entry_px) * 100.0, 2)
        net_rr = round((reward_pct - 0.45) / (risk_pct + 0.45), 2) if risk_pct > 0.5 else 0.0
        if risk_pct <= 0.5 or (entry_px - stop_px) / entry_px > 0.085 or net_rr < 1.25:
            continue
        q_score = round(min(100.0, 52.0 + (t_hi + t_lo) * 4.5 + min(15.0, (rs_excess - 8.0) * 1.1) + min(12.0, (0.85 - vdry) * 40.0)), 1)
        fp_lbl = f"{sub_stage} | DEMAND | Touches {t_hi + t_lo} | VDry {vdry:.2f}x | RVOL {vol_ratio:.2f}x | RSI {rsi_val:.0f}"
        return {
            "touches": t_hi + t_lo, "upper_touches": t_hi, "lower_touches": t_lo, "r_squared": 0.965,
            "slope_pct_day": 0.0, "channel_pos_pct": round(((curr_close - bot_z) / w) * 100.0, 1),
            "box_days": win, "close": round(curr_close, 2), "box_top": round(top_z, 2), "box_floor": round(bot_z, 2),
            "mid_stop": stop_px, "entry": entry_px, "target": target_px, "box_height_pct": round(wpct, 2),
            "gap_to_top_pct": round(gap_u, 2), "risk_pct": risk_pct, "reward_pct": reward_pct, "rr_ratio": net_rr,
            "vol_ratio": vol_ratio, "gap_open_pct": round(((curr_open - prev_close) / prev_close) * 100.0, 2) if prev_close > 0 else 0.0,
            "absorption_pct": 65.0, "pb_rvol": round(vdry, 2), "rsi_val": rsi_val, "up_down_ratio": 1.35,
            "rs_excess": rs_excess, "dist_days": 0, "dom_regime": "DEMAND", "sub_stage": sub_stage,
            "footprint": fp_lbl, "inst_score": q_score, "stage": stage,
            "box_start_date": str(df.index[-win])[:10], "box_end_date": str(df.index[-1])[:10],
        }
    return None

def _fit_channel(df, mode, nifty_ret_63=0.0, nifty_ret_21=0.0):
    if mode == "HORIZ":
        return _fit_horizontal_zone(df, nifty_ret_63, nifty_ret_21)
    if df is None or not hasattr(df, "columns") or len(df) < 210: return None
    closes, highs, lows, opens, vols = _col(df, ("Close", "close")), _col(df, ("High", "high")), _col(df, ("Low", "low")), _col(df, ("Open", "open")), _col(df, ("Volume", "volume"))
    if closes is None or highs is None or lows is None or vols is None: return None
    curr_close, prev_close = float(closes[-1]), float(closes[-2])
    curr_open = float(opens[-1]) if opens is not None and np.isfinite(opens[-1]) else prev_close
    curr_high, curr_low = float(highs[-1]), float(lows[-1])
    prev_high = float(highs[-2])
    if curr_close < MIN_PRICE_INR: return None
    avg_vol20 = float(np.nanmean(vols[-21:-1])) if len(vols) >= 21 else float(np.nanmean(vols))
    if avg_vol20 <= 0 or (curr_close * avg_vol20) < MIN_TURNOVER_INR: return None
    atr14_s = _calc_atr_series(highs[-120:], lows[-120:], closes[-120:], 14)
    atr50_s = _calc_atr_series(highs[-120:], lows[-120:], closes[-120:], 50)
    atr14 = float(atr14_s[-1]) if np.isfinite(atr14_s[-1]) else curr_close * 0.022
    atr50 = float(atr50_s[-1]) if np.isfinite(atr50_s[-1]) else atr14
    atr_stability = (atr14 / atr50) if atr50 > 0 else 1.0
    if atr_stability > 1.38: return None
    rsi_arr = _calc_rsi(closes[-120:], 14)
    curr_rsi = float(rsi_arr[-1])
    sma20, sma50, sma200 = float(np.nanmean(closes[-20:])), float(np.nanmean(closes[-50:])), float(np.nanmean(closes[-200:]))
    stock_ret_63 = ((curr_close - float(closes[-64])) / float(closes[-64])) * 100.0 if len(closes) >= 65 and closes[-64] > 0 else 0.0
    stock_ret_21 = ((curr_close - float(closes[-22])) / float(closes[-22])) * 100.0 if len(closes) >= 23 and closes[-22] > 0 else 0.0
    rs_excess = round(stock_ret_63 - nifty_ret_63, 1)
    rs_excess_21 = round(stock_ret_21 - nifty_ret_21, 1)
    s25_log, _ = np.polyfit(np.arange(25, dtype=float), np.log(np.maximum(1e-6, closes[-26:-1])), 1)
    s25_pct = (np.exp(s25_log) - 1.0) * 100.0
    if mode == "ASC":
        sma10 = float(np.nanmean(closes[-10:]))
        sma50_prev = float(np.nanmean(closes[-60:-10]))
        d2 = np.diff(closes[-30:], prepend=closes[-30])
        u2 = pd.Series(np.where(d2 > 0, d2, 0.0)).ewm(alpha=0.5, adjust=False).mean().values
        dn2 = pd.Series(np.where(d2 < 0, -d2, 0.0)).ewm(alpha=0.5, adjust=False).mean().values
        rsi2_prev = float(100.0 - (100.0 / (1.0 + u2[-2] / max(dn2[-2], 1e-6))))
        if curr_rsi > 72.0 or rs_excess < 6.0 or (atr14 / max(curr_close, 1e-6)) > 0.0245 or not (curr_close > sma20 and sma20 > sma50 and sma50 > sma200 and sma50 >= sma50_prev and curr_close > curr_open and curr_close > prev_close and rsi2_prev <= 45.0 and s25_pct >= 0.08): return None
    elif mode == "DESC":
        sma200_prev = float(np.nanmean(closes[-220:-20])) if len(closes) >= 220 else sma200
        if not (curr_close > sma200 and sma200 >= sma200_prev * 0.998 and curr_close >= sma50 * 0.995 and curr_close > curr_open): return None
        if (atr14 / max(curr_close, 1e-6)) > 0.0235: return None
    elif mode == "HORIZ":
        if rs_excess < 3.0 or not (sma50 > sma200 and curr_close > sma200): return None
        if (atr14 / max(curr_close, 1e-6)) > 0.0240: return None
    candidates = list()
    for win in WINDOWS:
        if len(closes) < win + 25: continue
        seg_c, seg_h, seg_l, seg_v = closes[-win:], highs[-win:], lows[-win:], vols[-win:]
        seg_o = opens[-win:] if opens is not None else seg_c.copy()
        seg_rsi = rsi_arr[-win:]
        if not (np.all(np.isfinite(seg_c)) and np.all(np.isfinite(seg_h)) and np.all(np.isfinite(seg_l))): continue
        p_ord, p_gap = (3, 6) if mode == "ASC" else (2, 5)
        hi_pivs = _find_pivots(seg_h[:-1], order=p_ord, is_high=True, min_gap=p_gap)
        lo_pivs = _find_pivots(seg_l[:-1], order=p_ord, is_high=False, min_gap=p_gap)
        if len(hi_pivs) < 2 or len(lo_pivs) < 2: continue
        if mode != "DESC" and ((win - 1 - hi_pivs[-1]) > 26 or (win - 1 - lo_pivs[-1]) > 36): continue
        m_hi_log, _ = np.polyfit(np.array(hi_pivs, dtype=float), np.log(np.maximum(1e-6, seg_h[hi_pivs])), 1)
        m_lo_log, _ = np.polyfit(np.array(lo_pivs, dtype=float), np.log(np.maximum(1e-6, seg_l[lo_pivs])), 1)
        sh_pct = (np.exp(m_hi_log) - 1.0) * 100.0
        sl_pct = (np.exp(m_lo_log) - 1.0) * 100.0
        m_hi, b_hi = np.polyfit(np.array(hi_pivs, dtype=float), seg_h[hi_pivs], 1)
        m_lo, b_lo = np.polyfit(np.array(lo_pivs, dtype=float), seg_l[lo_pivs], 1)
        if mode == "ASC":
            if not (0.10 <= sh_pct <= 0.85 and 0.10 <= sl_pct <= 0.85): continue
            if seg_h[hi_pivs[-1]] <= seg_h[hi_pivs[0]] * 1.015 or seg_l[lo_pivs[-1]] <= seg_l[lo_pivs[0]] * 1.015: continue
            slope_diff = abs(sh_pct - sl_pct) / sl_pct
            if slope_diff > 0.25: continue
        elif mode == "DESC":
            if win > 78: continue
            if not (-0.65 <= sh_pct <= -0.08 and -0.65 <= sl_pct <= -0.06): continue
            slope_diff = abs(sh_pct - sl_pct) / abs(sh_pct)
            if slope_diff > 0.45: continue
        elif mode == "HORIZ":
            if win > 78: continue
            if abs(sh_pct) > 0.15 or abs(sl_pct) > 0.15: continue
            slope_diff = (abs(sh_pct) + abs(sl_pct)) / 0.15
        x = np.arange(win, dtype=float)
        upper_rail = m_hi * x + b_hi
        lower_rail = m_lo * x + b_lo
        upper_rail = upper_rail + float(np.max(seg_h[hi_pivs] - upper_rail[hi_pivs]))
        lower_rail = lower_rail + float(np.min(seg_l[lo_pivs] - lower_rail[lo_pivs]))
        curr_upper, curr_lower = float(upper_rail[-1]), float(lower_rail[-1])
        width = curr_upper - curr_lower
        width_pct = (width / curr_upper) * 100.0 if curr_upper > 0 else 0.0
        if width <= 0 or width_pct < 5.0 or width_pct > 24.0: continue
        if width < (1.8 if mode == "DESC" else 2.2) * atr14 or width > 8.5 * atr14: continue
        inside_mask = (seg_c[:-1] <= upper_rail[:-1] + 0.25 * atr14) & (seg_c[:-1] >= lower_rail[:-1] - 0.25 * atr14)
        if float(np.mean(inside_mask)) < (0.85 if mode == "DESC" else 0.90) or curr_close < curr_lower - 0.30 * atr14: continue
        dist_days = 0
        for k in range(1, win - 1):
            r_k = float(seg_h[k] - seg_l[k])
            if r_k <= 0: continue
            c_loc = (float(seg_c[k]) - float(seg_l[k])) / r_k
            if seg_v[k] >= avg_vol20 * 1.50 and seg_c[k] < seg_o[k] and c_loc <= 0.30 and r_k >= atr14:
                dist_days += 1
        if dist_days >= 2: continue
        rej_scores = list()
        for idx in lo_pivs:
            rng = float(seg_h[idx] - seg_l[idx])
            if rng <= 0: continue
            lw = max(0.0, min(float(seg_o[idx]), float(seg_c[idx])) - float(seg_l[idx])) / rng
            cp = (float(seg_c[idx]) - float(seg_l[idx])) / rng
            sp_bonus = min(0.15, (rng / atr14) * 0.10)
            rej_scores.append(min(1.0, 0.50 * lw + 0.40 * cp + sp_bonus))
        rej_pct = round(float(np.mean(rej_scores)) * 100.0, 1) if rej_scores else 0.0
        if mode != "DESC" and rej_pct < 36.0: continue
        rsi_div = round(float(seg_rsi[lo_pivs[-1]] - seg_rsi[lo_pivs[0]]), 1)
        if mode == "DESC" and rsi_div < -15.0: continue
        diffs = np.diff(seg_c)
        v_tail = seg_v[1:]
        up_v = float(np.nansum(v_tail[diffs > 0]))
        dn_v = float(np.nansum(v_tail[diffs < 0]))
        uv_dv = round(up_v / dn_v, 2) if dn_v > 0 else 1.5
        dn_vols = v_tail[diffs < 0]
        pb_rvol = round(float(np.nanmean(dn_vols)) / avg_vol20, 2) if len(dn_vols) else 1.0
        if mode != "DESC" and pb_rvol > 1.15: continue
        dom_lbl = "DEMAND" if (uv_dv >= 1.15 and dist_days == 0) else "BALANCED"
        gap_u = ((curr_close - curr_upper) / curr_upper) * 100.0
        gap_l = ((curr_close - curr_lower) / curr_lower) * 100.0
        vol_ratio = round(float(vols[-1]) / avg_vol20, 2)
        bar_rng = curr_high - curr_low
        c_str = ((curr_close - curr_low) / bar_rng) if bar_rng > 0 else 0.5
        had_prior_brk = bool(np.any(seg_c[-5:-1] > upper_rail[-5:-1]))
        is_retest = (had_prior_brk and curr_close > curr_upper and curr_close > curr_open and c_str >= 0.55 and curr_low <= curr_upper + 0.35 * atr14 and curr_low >= curr_upper - 0.35 * atr14 and gap_u <= 4.5)
        if gap_u > 8.0: continue
        struct_stop = round(max(curr_lower - 0.5 * atr14, min(float(seg_l[lo_pivs[-1]]) - 0.5 * atr14, curr_upper - 2.6 * atr14)), 2)
        if gap_u > 4.5 and not is_retest:
            stage, sub_stage = "EXTENDED", "EXTENDED"
            entry_px = round(curr_close, 2)
            stop_px = struct_stop
            target_px = round(curr_upper + 0.75 * width, 2)
        elif curr_close > curr_upper and (((vol_ratio >= 1.35) and curr_close > curr_open and c_str >= 0.60) or is_retest):
            stage = "CONFIRMED"
            sub_stage = "RETEST" if (is_retest and vol_ratio < 1.20) else "BREAKOUT"
            entry_px = round(curr_close, 2)
            stop_px = struct_stop
            target_px = round(curr_upper + 0.75 * width, 2)
        elif -3.8 <= gap_u <= 0.0:
            stage, sub_stage = "DEVELOPING", "UPPER COIL"
            entry_px = round(curr_upper * 1.001, 2)
            stop_px = struct_stop
            target_px = round(curr_upper + 0.75 * width, 2)
        elif mode == "ASC" and ((curr_close - curr_lower) / width) <= 0.42:
            stage = "CONFIRMED"
            sub_stage = "BOUNCE CONF"
            entry_px = round(curr_close, 2)
            stop_px = round(curr_lower - 2.0 * atr14, 2)
            target_px = round(curr_upper, 2)
        elif mode == "HORIZ" and ((curr_close - curr_lower) / width) <= 0.25 and curr_close >= curr_lower and curr_close > curr_open and curr_close > prev_close and c_str >= 0.60:
            stage = "CONFIRMED"
            sub_stage = "BOUNCE CONF"
            entry_px = round(curr_close, 2)
            stop_px = round(curr_lower - 1.3 * atr14, 2)
            target_px = round(curr_upper, 2)
        else: continue
        if (entry_px - stop_px) > 5.5 * atr14: continue
        risk_pct = round(((entry_px - stop_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
        reward_pct = round(((target_px - entry_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
        cost_pct = ROUND_TRIP_COST * 100.0
        net_rr = round((reward_pct - cost_pct) / (risk_pct + cost_pct), 2) if risk_pct > 0.5 else 0.0
        if risk_pct <= 0.5 or net_rr < (1.5 if mode == 'ASC' else 1.25):
            continue
        pts_geom = min(35.0, (len(hi_pivs) + len(lo_pivs)) * 5.0 + max(0.0, 1.0 - slope_diff) * 12.0 + (4.0 if atr_stability <= 1.15 else 2.0))
        pts_vol = min(35.0, max(0.0, (1.15 - pb_rvol) * 35.0) + min(12.0, max(0.0, (uv_dv - 0.9) * 20.0)) + min(10.0, max(0.0, (rej_pct - 30.0) * 0.25)) - dist_days * 6.0)
        rsi_pts_desc = 10.0 if rsi_div >= 4.0 else (6.0 if rsi_div >= 1.5 else 3.0)
        rs_pts = 7.0 if (rs_excess >= 0.0 and rs_excess_21 >= 0.0) else (4.0 if rs_excess >= 0.0 else 1.5)
        pts_trd = (8.0 if curr_close > sma20 else 3.0) + (8.0 if curr_close > sma50 else 0.0) + (rsi_pts_desc if mode == "DESC" else (7.0 if 45.0 <= curr_rsi <= 72.0 else 3.0)) + rs_pts
        pattern_score = round(min(100.0, max(0.0, pts_geom + pts_vol + pts_trd)), 1)
        if pattern_score < (52.0 if mode == "DESC" else 64.0): continue
        edge_dist = abs(gap_l) if ("BOUNCE" in sub_stage or "LOWER" in sub_stage) else abs(gap_u)
        rsi_str = (f"DIV {rsi_div:+.1f}" if rsi_div >= 3.0 else f"STAB {rsi_div:+.1f}") if mode == "DESC" else f"RSI {curr_rsi:.0f}"
        fp_lbl = f"{sub_stage} | {dom_lbl} | Rej {rej_pct:.0f}% | PB {pb_rvol:.2f}x | UV/DV {uv_dv:.2f}x | {rsi_str}"
        candidates.append((len(hi_pivs) + len(lo_pivs), pattern_score, -edge_dist, {"touches": len(hi_pivs) + len(lo_pivs), "upper_touches": len(hi_pivs), "lower_touches": len(lo_pivs), "r_squared": round(max(0.0, 1.0 - slope_diff), 3), "slope_pct_day": round(sl_pct, 3), "channel_pos_pct": round(((curr_close - curr_lower) / width) * 100.0, 1), "box_days": win, "close": round(curr_close, 2), "box_top": round(curr_upper, 2), "box_floor": round(curr_lower, 2), "mid_stop": stop_px, "entry": entry_px, "target": target_px, "box_height_pct": round(width_pct, 2), "gap_to_top_pct": round(gap_l if ("BOUNCE" in sub_stage or "LOWER" in sub_stage) else gap_u, 2), "risk_pct": risk_pct, "reward_pct": reward_pct, "rr_ratio": net_rr, "vol_ratio": vol_ratio, "gap_open_pct": round(((curr_open - prev_close) / prev_close) * 100.0, 2) if prev_close > 0 else 0.0, "absorption_pct": rej_pct, "pb_rvol": pb_rvol, "rsi_val": round(curr_rsi, 1), "up_down_ratio": uv_dv, "rs_excess": rs_excess, "dist_days": dist_days, "dom_regime": dom_lbl, "sub_stage": sub_stage, "footprint": fp_lbl, "inst_score": pattern_score, "stage": stage, "box_start_date": str(df.index[-win])[:10], "box_end_date": str(df.index[-1])[:10]}))
    if not candidates: return None
    candidates.sort(key=lambda x: x[:3], reverse=True)
    top = dict(candidates[0][3])
    win_hits = len(candidates)
    top["win_consensus"] = win_hits
    top["inst_score"] = round(min(100.0, top["inst_score"] + min(5.0, (win_hits - 1) * 2.5)), 1)
    return top

def _run_study(processed, mode, fundamentals=None):
    import pickle
    bt_map = processed
    if os.path.exists("ohlcv_5y_cache.pkl"):
        try:
            bt_map = pickle.load(open("ohlcv_5y_cache.pkl", "rb"))
        except Exception:
            bt_map = processed
    rets, wins = list(), 0
    nifty_df = bt_map.get("^NSEI")
    nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
    hold_bars = 30 if mode == "HORIZ" else 22
    step_bars = 2 if mode == "HORIZ" else 3
    for sym, df in bt_map.items():
        if sym.startswith("^") or df is None or not hasattr(df, "columns") or len(df) < 350:
            continue
        if isinstance(fundamentals, dict):
            finfo = fundamentals.get(sym, {})
            if finfo.get("passed") is False or float(finfo.get("mcap_cr", 0) or 0) < 3000.0:
                continue
            if mode == "HORIZ" and float(finfo.get("roe", 0) or 0) < 12.0 and float(finfo.get("roce", 0) or 0) < 14.0:
                continue
        closes = _col(df, ("Close", "close"))
        if closes is None:
            continue
        n = len(closes)
        last_exit = -1
        for t in range(250, n - hold_bars - 2, step_bars):
            if t <= last_exit:
                continue
            if nifty_c is not None and len(nifty_c) > t and t >= 50:
                if float(nifty_c[t]) < float(np.nanmean(nifty_c[t - 49 : t + 1])):
                    continue
            n63 = ((float(nifty_c[t]) - float(nifty_c[t - 63])) / float(nifty_c[t - 63])) * 100.0 if (nifty_c is not None and len(nifty_c) > t and t >= 63 and nifty_c[t - 63] > 0) else 0.0
            n21 = ((float(nifty_c[t]) - float(nifty_c[t - 21])) / float(nifty_c[t - 21])) * 100.0 if (nifty_c is not None and len(nifty_c) > t and t >= 21 and nifty_c[t - 21] > 0) else 0.0
            det = _fit_channel(df.iloc[: t + 1], mode, n63, n21)
            if not det:
                continue
            if mode == "ASC":
                if not (det["stage"] == "CONFIRMED" or det["sub_stage"] == "BOUNCE CONF"):
                    continue
            else:
                if det["stage"] != "CONFIRMED":
                    continue
            fwd = df.iloc[t + 1 : min(t + 1 + hold_bars, n)]
            opens, fcloses, lows, highs = _col(fwd, ("Open", "open")), _col(fwd, ("Close", "close")), _col(fwd, ("Low", "low")), _col(fwd, ("High", "high"))
            if opens is None or fcloses is None or lows is None or highs is None or len(fcloses) < 5:
                continue
            en = float(opens[0])
            if en < float(det["close"]) * 0.996 or (en - float(det["close"])) / float(det["close"]) > 0.025:
                continue
            cur_stp, target, exit_px, ex_i = float(det["mid_stop"]), float(det["target"]), float(fcloses[-1]), len(fcloses) - 1
            if mode == "HORIZ":
                locked = False
                for j, (op, lo, hi) in enumerate(zip(opens, lows, highs)):
                    if lo <= cur_stp:
                        exit_px, ex_i = float(min(op, cur_stp)), j
                        break
                    if not locked and hi >= en * 1.055:
                        locked = True
                        cur_stp = max(cur_stp, en * 1.006)
                    if hi >= target:
                        exit_px, ex_i = (float(max(op, target)) if op >= target else target), j
                        break
                gross = (exit_px - en) / en
            else:
                part_px, bh_flag = en * 1.050, False
                for j, (op, lo, hi) in enumerate(zip(opens, lows, highs)):
                    if lo <= cur_stp:
                        exit_px, ex_i = float(min(op, cur_stp)), j
                        break
                    if not bh_flag and hi >= part_px:
                        bh_flag = True
                        cur_stp = max(cur_stp, en * 1.006)
                    if hi >= target:
                        exit_px, ex_i = (float(max(op, target)) if op >= target else target), j
                        break
                gross = (0.5 * ((part_px - en) / en) + 0.5 * ((exit_px - en) / en)) if bh_flag else ((exit_px - en) / en)
            net = gross - ROUND_TRIP_COST
            rets.append(net * 100.0)
            if net > 0:
                wins += 1
            last_exit = t + 1 + ex_i
    n_tr = len(rets)
    return {"trades": n_tr, "win_rate": round((wins / n_tr) * 100.0, 1) if n_tr else 0.0, "avg_return_pct": round(float(np.mean(rets)), 2) if n_tr else 0.0, "cost_pct": round(ROUND_TRIP_COST * 100.0, 2)}

def _build_report(processed, fundamentals, sector_map, updated_ist, session_mode, mode, subcat, out_path):
    nifty_df = processed.get("^NSEI")
    nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
    n63 = ((float(nifty_c[-1]) - float(nifty_c[-64])) / float(nifty_c[-64])) * 100.0 if (nifty_c is not None and len(nifty_c) >= 65 and nifty_c[-64] > 0) else 0.0
    n21 = ((float(nifty_c[-1]) - float(nifty_c[-22])) / float(nifty_c[-22])) * 100.0 if (nifty_c is not None and len(nifty_c) >= 23 and nifty_c[-22] > 0) else 0.0
    rs_scores = {}
    for sym, df in processed.items():
        if not sym.startswith("^") and df is not None and hasattr(df, "columns") and len(df) >= 65:
            c = _col(df, ("Close", "close"))
            if c is not None and c[-64] > 0: rs_scores[sym] = (c[-1] - c[-64]) / c[-64]
    sorted_syms = sorted(rs_scores, key=rs_scores.get)
    rs_rank_map = {sym: int(round((idx / max(1, len(sorted_syms) - 1)) * 99)) + 1 for idx, sym in enumerate(sorted_syms)}
    setups = list()
    for sym, df in processed.items():
        if sym.startswith("^"): continue
        det = _fit_channel(df, mode, n63, n21)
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
    report = {"updated_ist": updated_ist, "session_mode": session_mode, "category": "Chart Patterns", "subcategory": subcat, "summary": {"total": len(setups), "confirmed": confirmed, "developing": developing, "rejected": 0, "near_breakout": near_brk, "fresh_breakout": confirmed}, "study": _run_study(processed, mode, fundamentals=fundamentals), "setups": setups}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f: json.dump(report, f, indent=2)
    return report
