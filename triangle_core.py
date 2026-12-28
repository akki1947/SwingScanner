import json, os, numpy as np, pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

ROUND_TRIP_COST = 0.0045
WINDOWS = (24, 34, 46, 60, 75)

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

def _fit_triangle(df, mode, nifty_ret_63=0.0, nifty_ret_21=0.0, nifty_bull=True):
    if df is None or not hasattr(df, "columns") or len(df) < 225:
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
    if mode in ("ASC_TRI", "SYM"):
        sma20 = float(np.nanmean(closes[-20:]))
        if not (curr_close >= sma20 * 0.995 and sma20 >= sma50 * 0.995 and sma50 > sma200):
            return None
        if rs_excess < 8.0 or rs_excess_21 < 0.0:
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
        piv_ord = 2 if mode == "ASC_TRI" else 3
        piv_gap = 4 if mode == "ASC_TRI" else 5
        hi_pivs = [p for p in _find_pivots(seg_h[:-1], order=piv_ord, is_high=True, min_gap=piv_gap) if (p + piv_ord) <= (win - 2)]
        lo_pivs = [p for p in _find_pivots(seg_l[:-1], order=piv_ord, is_high=False, min_gap=piv_gap) if (p + piv_ord) <= (win - 2)]
        if len(hi_pivs) < 2 or len(lo_pivs) < 2 or (len(hi_pivs) + len(lo_pivs)) < 5:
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
        elif mode == "ASC_TRI":
            if not (0.07 <= sl_pct <= 0.70):
                continue
            ceil_px = float(np.max(seg_h[hi_pivs]))
            near_ceil = [p for p in hi_pivs if (ceil_px - float(seg_h[p])) <= 0.65 * atr14]
            if len(near_ceil) < 2 or len(near_ceil) > 3 or float(np.max(seg_c[:-1])) > ceil_px * 1.001:
                continue
            m_hi = 0.0
            b_hi = ceil_px
        elif mode == "DESC_TRI":
            if not (-0.80 <= sh_pct <= -0.07 and abs(sl_pct) <= 0.065):
                continue
            if float(np.percentile(seg_l[lo_pivs], 90) - np.percentile(seg_l[lo_pivs], 10)) > 1.25 * atr14:
                continue
            m_lo = 0.0
            b_lo = float(np.median(seg_l[lo_pivs]))
        if (m_hi - m_lo) >= -1e-6:
            continue
        apex_x = (b_lo - b_hi) / (m_hi - m_lo)
        rem_bars = apex_x - (win - 1)
        if rem_bars < 2.5:
            continue
        apex_prog = (win - 1) / apex_x
        if mode == "ASC_TRI":
            if apex_prog < 0.40 or apex_prog > 0.76 or rem_bars < 6.0:
                continue
        elif apex_prog < 0.35 or apex_prog > 0.88:
            continue
        x = np.arange(win, dtype=float)
        upper_rail = np.full(win, b_hi) if mode == "ASC_TRI" else (m_hi * x + b_hi)
        lower_rail = np.full(win, b_lo) if mode == "DESC_TRI" else (m_lo * x + b_lo)
        mad_hi = float(np.median(np.abs(seg_h[hi_pivs] - upper_rail[hi_pivs]))) / atr14
        mad_lo = float(np.median(np.abs(seg_l[lo_pivs] - lower_rail[lo_pivs]))) / atr14
        if mad_hi > 0.85 or mad_lo > 0.85:
            continue
        w_start = float(upper_rail[0] - lower_rail[0])
        curr_upper = float(upper_rail[-1])
        curr_lower = float(lower_rail[-1])
        if w_start <= 0 or (curr_upper - curr_lower) <= 0:
            continue
        base_pct = (w_start / float(upper_rail[0])) * 100.0 if upper_rail[0] > 0 else 0.0
        if base_pct < 4.0 or base_pct > 30.0 or w_start < 1.5 * atr14 or w_start > 9.5 * atr14:
            continue
        half = win // 2
        inside_mask = (seg_c[:-1] <= upper_rail[:-1] + 0.30 * atr14) & (seg_c[:-1] >= lower_rail[:-1] - 0.30 * atr14)
        if float(np.mean(inside_mask)) < 0.85:
            continue
        if mode == "ASC_TRI" and np.any(seg_c[half:-1] < lower_rail[half:-1] - 0.35 * atr14):
            continue
        v1 = float(np.nanmedian(seg_v[:half]))
        v2 = float(np.nanmedian(seg_v[half:-1]))
        vol_decay = round(v2 / v1, 2) if v1 > 0 else 1.0
        a1 = float(np.nanmedian(seg_atr[:half]))
        a2 = float(np.nanmedian(seg_atr[half:-1]))
        atr_decay = round(a2 / a1, 2) if (np.isfinite(a1) and a1 > 0 and np.isfinite(a2)) else 1.0
        if vol_decay > (0.88 if mode == "ASC_TRI" else 1.18) or atr_decay > 1.10:
            continue
        t1, t2 = win // 3, (2 * win) // 3
        ntr = (seg_h[:-1] - seg_l[:-1]) / np.maximum(1e-6, seg_c[:-1])
        ntr_1 = float(np.nanmedian(ntr[:t1])) if t1 > 0 else 0.02
        ntr_3 = float(np.nanmedian(ntr[t2:])) if len(ntr[t2:]) > 0 else ntr_1
        prog_tight = round(ntr_3 / max(1e-6, ntr_1), 2)
        diffs = np.diff(seg_c)
        v_tail = seg_v[1:]
        r_tail = diffs / np.maximum(1e-6, seg_c[:-1])
        up_v = float(np.nansum(v_tail[diffs > 0]))
        dn_v = float(np.nansum(v_tail[diffs < 0]))
        uv_dv = round(up_v / dn_v, 2) if dn_v > 0 else 1.5
        dvp_num = float(np.nansum(v_tail * r_tail))
        dvp_den = float(np.nansum(v_tail * np.abs(r_tail)))
        dvp = round(dvp_num / dvp_den, 2) if dvp_den > 0 else 0.0
        rng_all = np.maximum(1e-6, seg_h[:-1] - seg_l[:-1])
        clv_arr = ((seg_c[:-1] - seg_l[:-1]) - (seg_h[:-1] - seg_c[:-1])) / rng_all
        vw_clv = round(float(np.nansum(clv_arr * seg_v[:-1])) / max(1e-6, float(np.nansum(seg_v[:-1]))), 2)
        dist_days = 0
        dist_score = 0.0
        for k in range(1, win - 1):
            r_k = float(seg_h[k] - seg_l[k])
            if r_k <= 0:
                continue
            c_loc = (float(seg_c[k]) - float(seg_l[k])) / r_k
            if seg_v[k] >= avg_vol20 * 1.45 and r_k >= atr14 and c_loc <= 0.35 and (seg_c[k] < seg_o[k] or seg_c[k] < seg_c[k - 1]):
                dist_days += 1
                dist_score += (1.5 if k >= t2 else (1.0 if k >= t1 else 0.6))
        vol_ratio = round(float(vols[-1]) / avg_vol20, 2)
        bar_rng = curr_high - curr_low
        c_str = ((curr_close - curr_low) / bar_rng) if bar_rng > 0 else 0.5
        cost_pct = ROUND_TRIP_COST * 100.0
        if mode in ("SYM", "ASC_TRI"):
            if dist_score >= 2.0 or curr_close < curr_lower * 0.999:
                continue
            gap_u = ((curr_close - curr_upper) / curr_upper) * 100.0
            ext_atr = (curr_close - curr_upper) / atr14
            if gap_u > 8.0 or ext_atr > 2.2:
                continue
            had_prior_brk = bool(np.any(seg_c[-5:-1] > upper_rail[-5:-1]))
            is_retest = (had_prior_brk and curr_close > curr_upper and curr_close > curr_open and c_str >= 0.55 and curr_low <= curr_upper + 0.35 * atr14 and curr_low >= curr_upper - 0.35 * atr14 and gap_u <= 4.5)
            coil_lbl = "CEILING COIL" if mode == "ASC_TRI" else "APEX COIL"
            if (gap_u > 4.5 or ext_atr > 1.8) and not is_retest:
                stage, sub_stage, entry_px = "EXTENDED", "EXTENDED", round(curr_close, 2)
            elif curr_close > curr_upper and ((vol_ratio >= 1.25 and curr_close > curr_open and c_str >= 0.60 and (mode != "ASC_TRI" or (curr_close > sma50 and nifty_bull))) or is_retest):
                stage = "CONFIRMED"
                sub_stage = "RETEST" if (is_retest and vol_ratio < 1.25) else "BREAKOUT"
                entry_px = round(curr_close, 2)
            elif -3.5 <= gap_u <= 0.0:
                stage, sub_stage, entry_px = "DEVELOPING", coil_lbl, round(curr_upper * 1.001, 2)
            else:
                continue
            raw_stp = min(curr_lower - 0.5 * atr14, float(seg_l[lo_pivs[-1]]) - 0.5 * atr14)
            stop_px = round(max(raw_stp, curr_upper - 2.5 * atr14), 2) if mode == "ASC_TRI" else round(raw_stp, 2)
            tgt_mult = 0.85
            target_px = round(curr_upper + tgt_mult * w_start, 2)
            if (entry_px - stop_px) > 3.6 * atr14:
                continue
            risk_pct = round(((entry_px - stop_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
            reward_pct = round(((target_px - entry_px) / entry_px) * 100.0, 2) if entry_px > 0 else 0.0
            gap_trig = round(gap_u, 2)
            dom_lbl = "DEMAND" if (dvp >= 0.12 and vw_clv >= 0.08 and dist_days == 0) else "BALANCED"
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
        min_rr = 1.40 if mode == "ASC_TRI" else 1.50
        if risk_pct <= 0.5 or net_rr < min_rr:
            continue
        geom_score = int(round(min(100.0, max(0.0, (len(hi_pivs) + len(lo_pivs)) * 12.0 + max(0.0, 1.0 - (mad_hi + mad_lo) * 0.65) * 45.0))))
        readiness_score = int(round(min(100.0, max(0.0, max(0.0, (1.05 - vol_decay) * 85.0) + max(0.0, (1.05 - atr_decay) * 75.0) + max(0.0, dvp * 45.0) + (18.0 if dom_lbl in ("DEMAND", "SUPPLY") else 6.0) + (12.0 if (0.45 <= apex_prog <= 0.82) else 5.0)))))
        rs_ok = (rs_excess >= 0.0 and rs_excess_21 >= 0.0) if mode in ("SYM", "ASC_TRI") else (rs_excess <= 0.0 and rs_excess_21 <= 0.0)
        exec_score = int(round(min(100.0, max(0.0, min(45.0, net_rr * 18.0) + (30.0 if rs_ok else 12.0) + (25.0 if stage == "CONFIRMED" else 16.0)))))
        pattern_score = round(geom_score * 0.35 + readiness_score * 0.40 + exec_score * 0.25, 1)
        if pattern_score < 56.0:
            continue
        fp_lbl = f"{sub_stage} | {dom_lbl} | DVP {dvp:+.2f} | CLV {vw_clv:+.2f} | VCP {vol_decay:.2f}x | Apex {apex_prog*100:.0f}%"
        candidates.append((len(hi_pivs) + len(lo_pivs), pattern_score, -abs(gap_trig), {"touches": len(hi_pivs) + len(lo_pivs), "upper_touches": len(hi_pivs), "lower_touches": len(lo_pivs), "convergence_pct": round(apex_prog * 100.0, 1), "rem_bars_apex": round(rem_bars, 1), "box_days": win, "close": round(curr_close, 2), "box_top": round(curr_upper, 2), "box_floor": round(curr_lower, 2), "mid_stop": stop_px, "entry": entry_px, "target": target_px, "box_height_pct": round(base_pct, 2), "gap_to_top_pct": gap_trig, "risk_pct": risk_pct, "reward_pct": reward_pct, "rr_ratio": net_rr, "vol_ratio": vol_ratio, "gap_open_pct": round(((curr_open - prev_close) / prev_close) * 100.0, 2) if prev_close > 0 else 0.0, "vol_decay": vol_decay, "atr_decay": atr_decay, "prog_tight": prog_tight, "rsi_val": round(curr_rsi, 1), "up_down_ratio": uv_dv, "dvp": dvp, "vw_clv": vw_clv, "rs_excess": rs_excess, "dom_regime": dom_lbl, "sub_stage": sub_stage, "footprint": fp_lbl, "geom_score": geom_score, "readiness_score": readiness_score, "exec_score": exec_score, "inst_score": pattern_score, "stage": stage, "box_start_date": str(df.index[-win])[:10], "box_end_date": str(df.index[-1])[:10]}))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[:3], reverse=True)
    top = dict(candidates[0][3])
    top["win_consensus"] = len(candidates)
    top["geom_score"] = min(100, top["geom_score"] + min(10, (len(candidates) - 1) * 5))
    top["inst_score"] = round(min(100.0, top["inst_score"] + min(5.0, (len(candidates) - 1) * 2.5)), 1)
    return top
def _run_tri_study(processed, mode):
    import pickle
    bt_map = processed
    if os.path.exists("ohlcv_5y_cache.pkl"):
        try:
            bt_map = pickle.load(open("ohlcv_5y_cache.pkl", "rb"))
        except Exception:
            bt_map = processed
    if mode == "ASC_TRI":
        rets, wins = list(), 0
        nifty_df = bt_map.get("^NSEI")
        nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
        offsets = tuple(range(25, 980, 22))
        for sym, df in bt_map.items():
            if sym.startswith("^") or df is None or not hasattr(df, "columns") or len(df) < 500:
                continue
            for off in offsets:
                if off + 240 > len(df):
                    continue
                sub = df.iloc[:-off]
                n63 = ((float(nifty_c[-off-1]) - float(nifty_c[-off-64])) / float(nifty_c[-off-64])) * 100.0 if (nifty_c is not None and len(nifty_c) > off + 65 and nifty_c[-off-64] > 0) else 0.0
                n21 = ((float(nifty_c[-off-1]) - float(nifty_c[-off-22])) / float(nifty_c[-off-22])) * 100.0 if (nifty_c is not None and len(nifty_c) > off + 23 and nifty_c[-off-22] > 0) else 0.0
                n_bull = (float(nifty_c[-off-1]) >= float(np.nanmean(nifty_c[-off-50:-off]))) if (nifty_c is not None and len(nifty_c) > off + 51) else True
                if mode == "ASC_TRI" and not n_bull:
                    continue
                det = _fit_triangle(sub, mode, n63, n21, n_bull)
                if not det or det["stage"] not in ("CONFIRMED", "DEVELOPING"):
                    continue
                v_sub = _col(sub, ("Volume", "volume"))
                av20 = float(np.nanmean(v_sub[-21:-1])) if v_sub is not None and len(v_sub) >= 21 else 1.0
                fwd = df.iloc[-off : -off + 24]
                fo, fc, fl, fh, fv = _col(fwd, ("Open", "open")), _col(fwd, ("Close", "close")), _col(fwd, ("Low", "low")), _col(fwd, ("High", "high")), _col(fwd, ("Volume", "volume"))
                if fo is None or len(fc) < 6:
                    continue
                ceil_px, stp, tgt = float(det["box_top"]), float(det["mid_stop"]), float(det["target"])
                fill_i, en = None, None
                if det["stage"] == "CONFIRMED":
                    en0 = float(fo[0])
                    if en0 >= ceil_px * 0.998 and (en0 - float(det["close"])) / float(det["close"]) <= 0.025 and en0 > stp:
                        fill_i, en = 0, en0
                else:
                    for k in range(min(7, len(fc))):
                        if fh[k] >= ceil_px * 1.001 and fc[k] > fo[k] and (fv[k] / max(av20, 1.0)) >= 1.25:
                            cand = float(max(fo[k], ceil_px * 1.001))
                            if (cand - ceil_px) / ceil_px <= 0.025 and cand > stp:
                                fill_i, en = k, cand
                                break
                if fill_i is None or en is None:
                    continue
                part_px, bh, ex = en * (1.050 if mode == "ASC_TRI" else 1.045), False, float(fc[-1])
                for j in range(fill_i, len(fc)):
                    op, lo, hi = float(fo[j]), float(fl[j]), float(fh[j])
                    if j > fill_i and lo <= stp:
                        ex = float(min(op, stp)); break
                    if not bh and hi >= part_px:
                        bh = True; stp = max(stp, en * (1.005 if mode == "ASC_TRI" else 1.006))
                    if hi >= tgt:
                        ex = float(max(op, tgt)) if op >= tgt else tgt; break
                gross = (0.5 * ((part_px - en) / en) + 0.5 * ((ex - en) / en)) if bh else ((ex - en) / en)
                net = gross - ROUND_TRIP_COST
                rets.append(net * 100.0)
                if net > 0:
                    wins += 1
        cnt = len(rets)
        return {"trades": cnt, "win_rate": round((wins / cnt) * 100.0, 1) if cnt else 0.0, "avg_return_pct": round(float(np.mean(rets)), 2) if cnt else 0.0, "avg_net_pct": round(float(np.mean(rets)), 2) if cnt else 0.0, "cost_pct": round(ROUND_TRIP_COST * 100.0, 2)}
    rets = list()
    wins = 0
    nifty_df = bt_map.get("^NSEI")
    nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
    hold_days = 20
    for sym, df in processed.items():
        if sym.startswith("^") or df is None or not hasattr(df, "columns") or len(df) < 255:
            continue
        closes = _col(df, ("Close", "close"))
        highs = _col(df, ("High", "high"))
        lows = _col(df, ("Low", "low"))
        opens = _col(df, ("Open", "open"))
        vols = _col(df, ("Volume", "volume"))
        if closes is None or highs is None or lows is None or opens is None or vols is None:
            continue
        n = len(closes)
        atr_s = _calc_atr_series(highs, lows, closes, 14)
        last_exit_t = -1
        for t in range(250, n - hold_days - 1):
            if t <= last_exit_t:
                continue
            c0, o0 = float(closes[t]), float(opens[t])
            if c0 < MIN_PRICE_INR:
                continue
            av20 = float(np.nanmean(vols[t - 20 : t]))
            if av20 <= 0 or (c0 * av20) < MIN_TURNOVER_INR:
                continue
            rvol = float(vols[t]) / av20
            rng = float(highs[t] - lows[t])
            cstr = (c0 - float(lows[t])) / rng if rng > 0 else 0.5
            sma50 = float(np.nanmean(closes[t - 49 : t + 1]))
            sma200 = float(np.nanmean(closes[t - 199 : t + 1]))
            atr14 = float(atr_s[t])
            if not np.isfinite(atr14) or atr14 <= 0:
                continue
            if mode in ("ASC_TRI", "SYM"):
                r_min = 1.25 if mode == "ASC_TRI" else 1.15
                c_min = 0.60 if mode == "ASC_TRI" else 0.55
                if not (c0 > sma50 and sma50 > sma200 and rvol >= r_min and c0 > o0 and cstr >= c_min):
                    continue
                if nifty_c is not None and len(nifty_c) > t and t >= 63:
                    if float(nifty_c[t]) < float(np.nanmean(nifty_c[t - 49 : t + 1])):
                        continue
                    if closes[t - 63] > 0 and nifty_c[t - 63] > 0 and ((c0 / closes[t - 63]) - 1.0) <= ((float(nifty_c[t]) / float(nifty_c[t - 63])) - 1.0):
                        continue
                matched = None
                for win in (24, 34, 46, 60):
                    s = t - win + 1
                    sh, sl, sc, sv = highs[s : t + 1], lows[s : t + 1], closes[s : t + 1], vols[s : t + 1]
                    hp = _find_pivots(sh[:-1], order=2, is_high=True, min_gap=4)
                    lp = _find_pivots(sl[:-1], order=2, is_high=False, min_gap=4)
                    if len(hp) < 2 or len(lp) < 2:
                        continue
                    m_lo, b_lo = np.polyfit(np.array(lp, dtype=float), sl[lp], 1)
                    m_lo_log, _ = np.polyfit(np.array(lp, dtype=float), np.log(np.maximum(1e-6, sl[lp])), 1)
                    sl_pct = (np.exp(m_lo_log) - 1.0) * 100.0
                    x = np.arange(win, dtype=float)
                    lo_rail = m_lo * x + b_lo
                    if mode == "ASC_TRI":
                        if not (0.07 <= sl_pct <= 0.70):
                            continue
                        cu = float(np.max(sh[hp]))
                        if len([p for p in hp if (cu - float(sh[p])) <= 0.65 * atr14]) < 2 or float(np.max(sc[:-1])) > cu * 1.001:
                            continue
                        ur = np.full(win, cu)
                        if float(np.median(np.abs(sl[lp] - lo_rail[lp]))) / atr14 > 0.75:
                            continue
                        ap = (win - 1) / ((cu - b_lo) / m_lo) if m_lo > 1e-6 else 0.0
                        if ap < 0.35 or ap > 0.88:
                            continue
                        half = win // 2
                        if np.any(sc[half:-1] < lo_rail[half:-1] - 0.35 * atr14):
                            continue
                        if float(np.nanmedian(sv[half:-1])) / max(1e-6, float(np.nanmedian(sv[:half]))) > 1.05:
                            continue
                    else:
                        m_hi, b_hi = np.polyfit(np.array(hp, dtype=float), sh[hp], 1)
                        m_hi_log, _ = np.polyfit(np.array(hp, dtype=float), np.log(np.maximum(1e-6, sh[hp])), 1)
                        sh_pct = (np.exp(m_hi_log) - 1.0) * 100.0
                        if not (-0.85 <= sh_pct <= -0.025 and 0.025 <= sl_pct <= 0.85 and (m_hi - m_lo) < -1e-6):
                            continue
                        ap = (win - 1) / ((b_lo - b_hi) / (m_hi - m_lo))
                        if ap < 0.35 or ap > 0.92:
                            continue
                        ur = m_hi * x + b_hi
                        cu = float(ur[-1])
                        if float(np.median(np.abs(sh[hp] - ur[hp]))) / atr14 > 0.85 or float(np.median(np.abs(sl[lp] - lo_rail[lp]))) / atr14 > 0.85:
                            continue
                        in_m = (sc[:-1] <= ur[:-1] + 0.45 * atr14) & (sc[:-1] >= lo_rail[:-1] - 0.35 * atr14)
                        if float(np.mean(in_m)) < 0.85:
                            continue
                    w0, w1 = float(ur[0] - lo_rail[0]), cu - float(lo_rail[-1])
                    if w0 < 1.5 * atr14 or w0 > 9.5 * atr14 or w1 <= 0 or (w1 / w0) > 0.72:
                        continue
                    gap_u = ((c0 - cu) / cu) * 100.0
                    if not (0.15 <= gap_u <= 4.5 and (c0 - cu) / atr14 <= 1.8):
                        continue
                    en = float(opens[t + 1])
                    if en < cu * 0.998 or ((en - c0) / c0) > 0.025:
                        continue
                    stp = max(float(lo_rail[-1]) - 0.5 * atr14, cu - 1.6 * atr14)
                    tgt = cu + 0.65 * w0
                    rk, rw = ((en - stp) / en) * 100.0, ((tgt - en) / en) * 100.0
                    if rk <= 0.5 or (rw - 0.45) / (rk + 0.45) < 1.40:
                        continue
                    matched = (en, stp, tgt)
                    break
                if matched is None:
                    continue
                entry, stop, target = matched
                ej = min(t + hold_days, n - 1)
                exit_px, ex_j, cur_stp, booked_half, part_px = float(closes[ej]), ej, stop, False, entry * 1.04
                for j in range(t + 1, ej + 1):
                    if lows[j] <= cur_stp:
                        exit_px = float(min(opens[j], cur_stp)) if np.isfinite(opens[j]) else cur_stp
                        ex_j = j
                        break
                    if not booked_half and highs[j] >= part_px:
                        booked_half = True
                        cur_stp = max(cur_stp, entry * 1.006)
                    if highs[j] >= target:
                        exit_px = float(max(opens[j], target)) if (np.isfinite(opens[j]) and opens[j] >= target) else target
                        ex_j = j
                        break
                gross = (0.5 * ((part_px - entry) / entry) + 0.5 * ((exit_px - entry) / entry)) if booked_half else ((exit_px - entry) / entry)
                net = gross - ROUND_TRIP_COST
            else:
                if not (c0 < sma50 and sma50 < sma200 and rvol >= 1.20 and c0 < o0):
                    continue
                if nifty_c is not None and len(nifty_c) > t and t >= 63 and closes[t - 63] > 0 and nifty_c[t - 63] > 0:
                    if (((c0 / closes[t - 63]) - 1.0) - ((float(nifty_c[t]) / float(nifty_c[t - 63])) - 1.0)) * 100.0 > -10.0:
                        continue
                matched = None
                for win in (24, 34, 46, 60):
                    s = t - win + 1
                    sh, sl, sc, sv = highs[s : t + 1], lows[s : t + 1], closes[s : t + 1], vols[s : t + 1]
                    hp = _find_pivots(sh[:-1], order=2, is_high=True, min_gap=4)
                    lp = _find_pivots(sl[:-1], order=2, is_high=False, min_gap=4)
                    if len(hp) < 2 or len(lp) < 2:
                        continue
                    m_hi_log, _ = np.polyfit(np.array(hp, dtype=float), np.log(np.maximum(1e-6, sh[hp])), 1)
                    if not (-0.75 <= (np.exp(m_hi_log) - 1.0) * 100.0 <= -0.07):
                        continue
                    flr_px = float(np.min(sl[lp]))
                    if len([p for p in lp if (float(sl[p]) - flr_px) <= 0.65 * atr14]) < 2:
                        continue
                    if not (float(sc[-2]) < flr_px and float(np.min(sc[:-2])) >= flr_px * 0.999):
                        continue
                    m_hi, b_hi = np.polyfit(np.array(hp, dtype=float), sh[hp], 1)
                    if m_hi >= -1e-6:
                        continue
                    ap = (win - 1) / ((flr_px - b_hi) / m_hi)
                    if ap < 0.35 or ap > 0.88:
                        continue
                    ur = m_hi * np.arange(win, dtype=float) + b_hi
                    if float(np.median(np.abs(sh[hp] - ur[hp]))) / atr14 > 0.75:
                        continue
                    w0, w1 = float(ur[0]) - flr_px, float(ur[-1]) - flr_px
                    if w0 < 1.5 * atr14 or w0 > 9.5 * atr14 or w1 <= 0 or (w1 / w0) > 0.72:
                        continue
                    diffs = np.diff(sc)
                    v_tail = sv[1:]
                    r_tail = diffs / np.maximum(1e-6, sc[:-1])
                    dvp = float(np.nansum(v_tail * r_tail)) / max(1e-6, float(np.nansum(v_tail * np.abs(r_tail))))
                    if dvp > -0.20:
                        continue
                    gap_l = ((c0 - flr_px) / flr_px) * 100.0
                    if not (-5.5 <= gap_l <= -0.20 and (flr_px - c0) / atr14 <= 2.2):
                        continue
                    en = float(opens[t + 1])
                    if en > flr_px * 1.002 or ((c0 - en) / c0) > 0.025:
                        continue
                    stp = min(float(ur[-1]) + 0.5 * atr14, flr_px + 1.4 * atr14)
                    tgt = max(1.0, flr_px - 0.65 * w0)
                    rk, rw = ((stp - en) / en) * 100.0, ((en - tgt) / en) * 100.0
                    if rk <= 0.5 or (rw - 0.45) / (rk + 0.45) < 1.40:
                        continue
                    matched = (en, stp, tgt)
                    break
                if matched is None:
                    continue
                entry, stop, target = matched
                ej = min(t + hold_days, n - 1)
                exit_px, ex_j, cur_stp, booked_half, part_px = float(closes[ej]), ej, stop, False, entry * 0.96
                for j in range(t + 1, ej + 1):
                    if highs[j] >= cur_stp:
                        exit_px = float(max(opens[j], cur_stp)) if np.isfinite(opens[j]) else cur_stp
                        ex_j = j
                        break
                    if not booked_half and lows[j] <= part_px:
                        booked_half = True
                        cur_stp = min(cur_stp, entry * 0.994)
                    if lows[j] <= target:
                        exit_px = float(min(opens[j], target)) if (np.isfinite(opens[j]) and opens[j] <= target) else target
                        ex_j = j
                        break
                gross = (0.5 * ((entry - part_px) / entry) + 0.5 * ((entry - exit_px) / entry)) if booked_half else ((entry - exit_px) / entry)
                net = gross - ROUND_TRIP_COST
            rets.append(net * 100.0)
            if net > 0:
                wins += 1
            last_exit_t = ex_j
    cnt = len(rets)
    return {"trades": cnt, "win_rate": round((wins / cnt) * 100.0, 1) if cnt else 0.0, "avg_return_pct": round(float(np.mean(rets)), 2) if cnt else 0.0, "cost_pct": round(ROUND_TRIP_COST * 100.0, 2)}

def _build_tri_report(processed, fundamentals, sector_map, updated_ist, session_mode, mode, subcat, out_path):
    nifty_df = processed.get("^NSEI")
    nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
    n63 = ((float(nifty_c[-1]) - float(nifty_c[-64])) / float(nifty_c[-64])) * 100.0 if (nifty_c is not None and len(nifty_c) >= 65 and nifty_c[-64] > 0) else 0.0
    n21 = ((float(nifty_c[-1]) - float(nifty_c[-22])) / float(nifty_c[-22])) * 100.0 if (nifty_c is not None and len(nifty_c) >= 23 and nifty_c[-22] > 0) else 0.0
    n_bull = (float(nifty_c[-1]) >= float(np.nanmean(nifty_c[-50:]))) if (nifty_c is not None and len(nifty_c) >= 50) else True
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
        det = _fit_triangle(df, mode, n63, n21, n_bull)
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
