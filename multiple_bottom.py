import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

MULTIPLE_BOTTOM_PATH = os.path.join("public", "multiple_bottom.json")
ROUND_TRIP_COST = 0.0045
DISPLAY_SECTORS = {
    "KALYANKJIL": "CONSUMER",
    "NYKAA": "CONSUMER",
    "INDHOTEL": "HOSPITALITY",
    "HDFCLIFE": "INSURANCE",
    "LICI": "INSURANCE",
    "COROMANDEL": "CHEMICALS",
    "PIDILITIND": "CHEMICALS",
    "HDFCAMC": "FINANCE",
    "360ONE": "FINANCE",
    "BSE": "EXCHANGE",
    "ASHOKLEY": "AUTO",
}
LOOKBACK_DAYS = 220
MIN_SPAN_DAYS = 22
MAX_SPAN_DAYS = 160
MIN_DEPTH_PCT = 6.0
MAX_DEPTH_PCT = 35.0
MIN_PRIOR_DROP_PCT = 14.0
MIN_TREND_ATR_MULT = 4.2


def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    if not hasattr(df, "columns"):
        return None
    for name in names:
        if name in df.columns:
            return pd.to_numeric(df[name], errors="coerce").to_numpy(dtype=float)
    return None


def _calc_rsi(closes: np.ndarray, period: int = 14) -> np.ndarray:
    n = len(closes)
    rsi = np.full(n, 50.0, dtype=float)
    if n <= period:
        return rsi
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)
    avg_g = float(np.mean(gains[:period]))
    avg_l = float(np.mean(losses[:period]))
    for i in range(period, n - 1):
        avg_g = (avg_g * (period - 1) + gains[i]) / period
        avg_l = (avg_l * (period - 1) + losses[i]) / period
        if avg_l == 0:
            rsi[i + 1] = 100.0
        else:
            rs = avg_g / avg_l
            rsi[i + 1] = 100.0 - (100.0 / (1.0 + rs))
    return rsi


def _calc_atr_series(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> np.ndarray:
    n = len(closes)
    atr = np.full(n, np.nan, dtype=float)
    if n < period + 2:
        return atr
    tr = np.maximum(
        highs[1:] - lows[1:],
        np.maximum(np.abs(highs[1:] - closes[:-1]), np.abs(lows[1:] - closes[:-1])),
    )
    for i in range(period, n):
        atr[i] = float(np.nanmean(tr[i - period : i]))
    return atr


def _find_swing_lows(lows: np.ndarray, order: int = 4) -> list[int]:
    n = len(lows)
    idxs = list()
    for i in range(order, n - order):
        val = lows[i]
        if not np.isfinite(val):
            continue
        left = lows[i - order : i]
        right = lows[i + 1 : i + order + 1]
        if val <= np.nanmin(left) and val <= np.nanmin(right):
            if not idxs or (i - idxs[-1]) >= 8:
                idxs.append(i)
    return idxs


def _touch_metrics(
    opens: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    vols: np.ndarray,
    rsi_arr: np.ndarray,
    cluster: list[int],
) -> tuple[float, float, float, float]:
    wick_scores = list()
    touch_rvols = list()
    touch_rsis = list()
    n = len(closes)
    for idx in cluster:
        a = max(0, idx - 1)
        b = min(n, idx + 2)
        best_bar = 0.0
        for k in range(a, b):
            rng = float(highs[k] - lows[k])
            if rng <= 0:
                continue
            body_lo = min(float(opens[k]), float(closes[k]))
            lower_wick = max(0.0, body_lo - float(lows[k])) / rng
            close_pos = (float(closes[k]) - float(lows[k])) / rng
            bar_score = 0.55 * lower_wick + 0.45 * close_pos
            if bar_score > best_bar:
                best_bar = bar_score
        wick_scores.append(best_bar)

        base_a = max(0, idx - 22)
        base_b = max(1, idx - 2)
        base_v = float(np.nanmean(vols[base_a:base_b])) if base_b > base_a else float(np.nanmean(vols[: idx + 1]))
        va = max(0, idx - 1)
        vb = min(n, idx + 2)
        v_touch = float(np.nanmean(vols[va:vb])) if vb > va else 0.0
        touch_rvols.append((v_touch / base_v) if base_v > 0 else 1.0)
        touch_rsis.append(float(rsi_arr[idx]))

    rej_pct = round(float(np.mean(wick_scores)) * 100.0, 1) if wick_scores else 0.0
    pass_ratio = (sum(1 for s in wick_scores if s >= 0.38) / len(wick_scores)) if wick_scores else 0.0
    if len(touch_rvols) >= 2 and touch_rvols[0] > 0:
        decay_pct = round(((touch_rvols[-1] - touch_rvols[0]) / touch_rvols[0]) * 100.0, 1)
    else:
        decay_pct = 0.0
    rsi_div = round(touch_rsis[-1] - touch_rsis[0], 1) if len(touch_rsis) >= 2 else 0.0
    return rej_pct, pass_ratio, decay_pct, rsi_div


def _detect_multiple_bottom(df: pd.DataFrame, nifty_c=None) -> dict | None:
    if df is None or not hasattr(df, "columns") or len(df) < LOOKBACK_DAYS + 20:
        return None
    closes = _col(df, ("Close", "close"))
    highs = _col(df, ("High", "high"))
    lows = _col(df, ("Low", "low"))
    opens = _col(df, ("Open", "open"))
    vols = _col(df, ("Volume", "volume"))
    if closes is None or highs is None or lows is None or vols is None:
        return None

    win_c = closes[-LOOKBACK_DAYS:]
    win_h = highs[-LOOKBACK_DAYS:]
    win_l = lows[-LOOKBACK_DAYS:]
    win_o = opens[-LOOKBACK_DAYS:] if opens is not None else win_c.copy()
    win_v = vols[-LOOKBACK_DAYS:]
    win_dates = df.index[-LOOKBACK_DAYS:]

    curr_close = float(win_c[-1])
    prev_close = float(win_c[-2])
    curr_open = float(win_o[-1]) if np.isfinite(win_o[-1]) else prev_close
    curr_high = float(win_h[-1])
    curr_low = float(win_l[-1])
    if curr_close < MIN_PRICE_INR:
        return None

    avg_vol20 = float(np.nanmean(win_v[-21:-1])) if len(win_v) >= 21 else float(np.nanmean(win_v))
    if avg_vol20 <= 0 or (curr_close * avg_vol20) < MIN_TURNOVER_INR:
        return None

    atr_series = _calc_atr_series(win_h, win_l, win_c, 14)
    atr14 = float(atr_series[-1]) if np.isfinite(atr_series[-1]) else (curr_close * 0.022)
    atr_pct = (atr14 / curr_close) * 100.0 if curr_close > 0 else 2.2
    zone_tol_pct = min(1.8, max(1.0, atr_pct * 0.70))
    atr_ratio_5_20 = float(np.nanmean(atr_series[-5:])) / float(np.nanmean(atr_series[-20:])) if np.nanmean(atr_series[-20:]) > 0 else 1.0

    rsi_arr = _calc_rsi(win_c, 14)
    sma20 = float(np.nanmean(win_c[-20:]))
    sma50 = float(np.nanmean(win_c[-50:]))

    # Zero-lookahead: order=4 pivots are strictly confirmed at least 4 sessions before current bar
    swing_idx = _find_swing_lows(win_l, order=4)
    if len(swing_idx) < 2:
        return None

    best = None
    for anchor_pos in range(len(swing_idx) - 1):
        i0 = swing_idx[anchor_pos]
        if (LOOKBACK_DAYS - 1 - i0) < MIN_SPAN_DAYS:
            continue

        pre_start = max(0, i0 - 55)
        if i0 - pre_start < 8:
            continue
        prior_peak = float(np.nanmax(win_h[pre_start : i0 + 1]))
        base_low = float(win_l[i0])
        atr_at_t1 = float(atr_series[i0]) if np.isfinite(atr_series[i0]) else atr14
        if prior_peak <= 0 or atr_at_t1 <= 0:
            continue
        prior_drop_pct = ((prior_peak - base_low) / prior_peak) * 100.0
        trend_strength_atr = (prior_peak - base_low) / atr_at_t1
        if prior_drop_pct < MIN_PRIOR_DROP_PCT or trend_strength_atr < MIN_TREND_ATR_MULT:
            continue

        band_hi = base_low * (1.0 + zone_tol_pct / 100.0)
        band_lo = base_low * (1.0 - zone_tol_pct / 100.0)
        raw_cluster = [idx for idx in swing_idx[anchor_pos:] if band_lo <= float(win_l[idx]) <= band_hi]
        if len(raw_cluster) < 2:
            continue

        cluster = [raw_cluster[0]]
        running_neck = float(np.nanmax(win_h[raw_cluster[0] + 2 : raw_cluster[1] + 1])) if raw_cluster[1] > raw_cluster[0] + 2 else float(win_h[raw_cluster[1]])
        for nxt in raw_cluster[1:]:
            between_max_c = float(np.nanmax(win_c[cluster[-1] : nxt]))
            if len(cluster) >= 2 and between_max_c > running_neck * 1.015:
                break
            cluster.append(nxt)
            running_neck = float(np.nanmax(win_h[cluster[0] + 2 : nxt + 1])) if nxt > cluster[0] + 2 else float(win_h[nxt])
        if len(cluster) < 2:
            continue

        span_days = int(cluster[-1] - cluster[0])
        if span_days < MIN_SPAN_DAYS or span_days > MAX_SPAN_DAYS or (LOOKBACK_DAYS - 1 - cluster[-1]) > 42:
            continue

        # Separate close-violation integrity (0% below floor) vs ATR wick penetration tolerance
        floor_val = float(min(win_l[idx] for idx in cluster))
        if float(np.nanmin(win_c[cluster[0] :])) < floor_val:
            continue
        if float(np.nanmin(win_l[cluster[0] :])) < floor_val - (0.75 * atr14):
            continue

        inter_h = win_h[cluster[0] + 2 : cluster[-1] + 1]
        if len(inter_h) < 5:
            continue
        # Cap single-candle outlier spikes at 98th percentile of rebound highs
        neckline = float(min(np.nanmax(inter_h), np.nanpercentile(inter_h, 98)))
        depth_pct = ((neckline - floor_val) / neckline) * 100.0 if neckline > 0 else 0.0
        if depth_pct < MIN_DEPTH_PCT or depth_pct > MAX_DEPTH_PCT:
            continue

        rej_pct, pass_ratio, vol_decay_pct, rsi_div = _touch_metrics(win_o, win_h, win_l, win_c, win_v, rsi_arr, cluster)
        if rsi_div < -0.5 or pass_ratio < 0.66 or rej_pct < 40.0 or vol_decay_pct > 10.0:
            continue

        # Chaikin Close Location Value (CLV) Volume Flow inside base
        seg_h = win_h[cluster[0] :]
        seg_l = win_l[cluster[0] :]
        seg_c = win_c[cluster[0] :]
        seg_v = win_v[cluster[0] :]
        seg_rng = seg_h - seg_l
        valid_rng = seg_rng > 0
        clv = np.zeros_like(seg_c)
        clv[valid_rng] = ((seg_c[valid_rng] - seg_l[valid_rng]) - (seg_h[valid_rng] - seg_c[valid_rng])) / seg_rng[valid_rng]
        tot_v = float(np.nansum(seg_v))
        clv_flow = round(float(np.nansum(seg_v * clv)) / tot_v, 3) if tot_v > 0 else 0.0
        if clv_flow < 0.02:
            continue

        gap_to_top_pct = ((curr_close - neckline) / neckline) * 100.0
        vol_ratio = round(float(win_v[-1]) / avg_vol20, 2)
        bar_rng = curr_high - curr_low
        close_strength = ((curr_close - curr_low) / bar_rng) if bar_rng > 0 else 0.5

        # 6-Pillar 100-Point Institutional Score (Independent Evidence)
        pts_struct = 25.0 if len(cluster) >= 3 else 17.0
        pts_rej = min(15.0, max(0.0, (rej_pct - 25.0) * 0.38))
        pts_vol = min(20.0, max(0.0, (-vol_decay_pct) * 0.25) + min(10.0, clv_flow * 45.0))
        pts_rsi = min(10.0, max(0.0, 4.0 + rsi_div * 0.8))
        pts_dma = (5.0 if curr_close > sma20 else 0.0) + (5.0 if curr_close > sma50 else 0.0)
        pts_comp = 10.0 if atr_ratio_5_20 <= 0.88 else (6.0 if atr_ratio_5_20 <= 1.02 else 2.0)
        pts_ready = 10.0 if abs(gap_to_top_pct) <= 2.5 else (6.0 if abs(gap_to_top_pct) <= 5.0 else 2.0)
        inst_score = round(min(100.0, pts_struct + pts_rej + pts_vol + pts_rsi + pts_dma + pts_comp + pts_ready), 1)
        if inst_score < 68.0:
            continue

        is_retest_bounce = (
            curr_close > neckline
            and curr_close > curr_open
            and close_strength >= 0.50
            and curr_low <= neckline * 1.015
            and curr_low >= neckline - (0.75 * atr14)
            and gap_to_top_pct <= 7.0
            and curr_close > sma50
        )
        if gap_to_top_pct > 9.0:
            continue
        nifty_ok = True
        if nifty_c is not None and len(nifty_c) >= len(closes) and len(nifty_c) >= 50:
            nc_sub = nifty_c[:len(closes)]
            nifty_ok = float(nc_sub[-1]) >= float(np.nanmean(nc_sub[-50:]))
        if curr_close > neckline and nifty_ok and (
            (gap_to_top_pct <= 6.5 and vol_ratio >= 1.20 and curr_close > curr_open and close_strength >= 0.55 and curr_close > sma50 and sma20 >= sma50 * 0.99)
            or is_retest_bounce
        ):
            stage = "CONFIRMED"
            sub_stage = "RETEST" if is_retest_bounce and vol_ratio < 1.20 else "BREAKOUT"
        elif gap_to_top_pct > 4.5:
            stage = "EXTENDED"
            sub_stage = "EXTENDED"
        elif (
            curr_close <= neckline
            and gap_to_top_pct >= -4.0
            and atr_ratio_5_20 <= 1.08
            and curr_close >= sma20
            and sma20 > float(np.nanmean(win_c[-25:-5]))
            and float(rsi_arr[-1]) >= 48.0
            and curr_close >= float(np.nanmean(win_c[-200:])) * 0.96
            and sma50 >= float(np.nanmean(win_c[-60:-10])) * 0.996
        ):
            stage = "DEVELOPING"
            sub_stage = "PRE-BREAKOUT"
        else:
            continue

        footprint_lbl = f"{sub_stage} | Rej {rej_pct:.0f}% | RVOL {vol_decay_pct:+.0f}% | RSI {rsi_div:+.1f} | CLV {clv_flow:+.2f}"
        entry_px = round(curr_close if stage == "CONFIRMED" else neckline * 1.001, 2)
        stop_px = round(max(floor_val - 0.5 * atr14, neckline - 2.3 * atr14), 2)
        target_px = round(neckline + 0.85 * (neckline - floor_val), 2)

        cand = (len(cluster), inst_score, -abs(gap_to_top_pct), {
            "touches": len(cluster),
            "box_days": span_days,
            "close": round(curr_close, 2),
            "box_top": round(neckline, 2),
            "box_floor": round(floor_val, 2),
            "mid_stop": stop_px,
            "entry": entry_px,
            "target": target_px,
            "box_height_pct": round(depth_pct, 2),
            "gap_to_top_pct": round(gap_to_top_pct, 2),
            "vol_ratio": vol_ratio,
            "gap_open_pct": round(((curr_open - prev_close) / prev_close) * 100.0, 2) if prev_close > 0 else 0.0,
            "prior_move_pct": round(-prior_drop_pct, 1),
            "absorption_pct": rej_pct,
            "vol_decay_pct": vol_decay_pct,
            "rsi_div": rsi_div,
            "up_down_ratio": clv_flow,
            "sub_stage": sub_stage,
            "footprint": footprint_lbl,
            "inst_score": inst_score,
            "stage": stage,
            "box_start_date": str(win_dates[cluster[0]])[:10],
            "box_end_date": str(win_dates[-1])[:10],
        })
        if best is None or cand[:3] > best[:3]:
            best = cand

    if best is None:
        return None
    det = best[3]
    entry = det["entry"]
    stop = det["mid_stop"]
    target = det["target"]
    risk_pct = round(((entry - stop) / entry) * 100.0, 2) if entry > 0 else 0.0
    reward_pct = round(((target - entry) / entry) * 100.0, 2) if entry > 0 else 0.0
    det["risk_pct"] = risk_pct
    det["reward_pct"] = reward_pct
    det["rr_ratio"] = round(reward_pct / risk_pct, 2) if risk_pct > 0 else 0.0
    return det


def _backtest_study(processed: dict) -> dict:
    import pickle
    bt_map = processed
    if os.path.exists("ohlcv_5y_cache.pkl"):
        try:
            bt_map = pickle.load(open("ohlcv_5y_cache.pkl", "rb"))
        except Exception:
            bt_map = processed
    rets = list()
    wins = 0
    offsets = tuple(range(25, 980, 22))
    nifty_df = bt_map.get("^NSEI")
    nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
    for sym, df in bt_map.items():
        if sym.startswith("^") or df is None or not hasattr(df, "columns") or len(df) < 500:
            continue
        for off in offsets:
            if off + 240 > len(df):
                continue
            sub = df.iloc[:-off]
            det = _detect_multiple_bottom(sub, nifty_c)
            if not det or det["stage"] not in ("CONFIRMED", "DEVELOPING"):
                continue
            v_sub = _col(sub, ("Volume", "volume"))
            avg_v20 = float(np.nanmean(v_sub[-21:-1])) if v_sub is not None and len(v_sub) >= 21 else 0.0
            fwd = df.iloc[-off : -off + 25]
            opens = _col(fwd, ("Open", "open"))
            closes = _col(fwd, ("Close", "close"))
            lows = _col(fwd, ("Low", "low"))
            highs = _col(fwd, ("High", "high"))
            vols = _col(fwd, ("Volume", "volume"))
            if opens is None or closes is None or lows is None or highs is None or vols is None or len(closes) < 6 or avg_v20 <= 0:
                continue
            nk = float(det["box_top"])
            cur_stp = float(det["mid_stop"])
            target = float(det["target"])
            fill_i, en = None, None
            if det["stage"] == "CONFIRMED":
                en0 = float(opens[0])
                if en0 >= nk * 0.996 and (en0 - float(det["close"])) / float(det["close"]) <= 0.025 and en0 > cur_stp:
                    fill_i, en = 0, en0
            else:
                for k in range(min(8, len(closes))):
                    if highs[k] >= nk * 1.001 and closes[k] > opens[k] and (vols[k] / avg_v20) >= 1.05:
                        cand = float(max(opens[k], nk * 1.001))
                        if (cand - nk) / nk <= 0.025 and cand > cur_stp:
                            fill_i, en = k, cand
                            break
            if fill_i is None or en is None:
                continue
            exit_px = float(closes[-1])
            for j in range(fill_i, len(closes)):
                op, lo, hi = float(opens[j]), float(lows[j]), float(highs[j])
                if j > fill_i and lo <= cur_stp:
                    exit_px = float(min(op, cur_stp))
                    break
                if hi >= target:
                    exit_px = float(max(op, target)) if op >= target else target
                    break
            net = ((exit_px - en) / en) - ROUND_TRIP_COST
            rets.append(net * 100.0)
            if net > 0:
                wins += 1
    n = len(rets)
    return {
        "trades": n,
        "win_rate": round((wins / n) * 100.0, 1) if n else 0.0,
        "avg_return_pct": round(float(np.mean(rets)), 2) if n else 0.0,
        "avg_net_pct": round(float(np.mean(rets)), 2) if n else 0.0,
        "cost_pct": round(ROUND_TRIP_COST * 100.0, 2),
    }

def build_multiple_bottom_report(
    processed: dict,
    fundamentals: dict,
    sector_map: dict,
    updated_ist: str,
    session_mode: str,
) -> dict:
    rs_scores = {}
    for sym, df in processed.items():
        if df is not None and hasattr(df, "columns") and len(df) >= 65:
            c = _col(df, ("Close", "close"))
            if c is not None and c[-64] > 0:
                rs_scores[sym] = (c[-1] - c[-64]) / c[-64]
    sorted_syms = sorted(rs_scores, key=rs_scores.get)
    rs_rank_map = {
        sym: int(round((idx / max(1, len(sorted_syms) - 1)) * 99)) + 1
        for idx, sym in enumerate(sorted_syms)
    }

    setups = list()
    nifty_df = processed.get('^NSEI')
    nifty_c = _col(nifty_df, ('Close', 'close')) if nifty_df is not None else None
    for sym, df in processed.items():
        if sym.startswith('^'): continue
        det = _detect_multiple_bottom(df, nifty_c)
        if not det:
            continue
        frec = fundamentals.get(sym) if isinstance(fundamentals, dict) else None
        roe = float(frec.get("roe", 0.0)) if isinstance(frec, dict) and frec.get("roe") is not None else 0.0
        rs_rank = rs_rank_map.get(sym, 50)
        q_score = int(round(min(100.0, det["inst_score"] * 0.80 + (rs_rank / 100.0) * 20.0)))
        row = {
            "ticker": sym.replace(".NS", ""),
            "exchange": "NSE",
            "sector": DISPLAY_SECTORS.get(sym.replace(".NS", ""), sector_map.get(sym, "OTHER")),
            "rs_rank": rs_rank,
            "roe": round(roe, 1),
            "quality_score": q_score,
            **det,
        }
        if q_score >= 76:
            setups.append(row)

    stage_order = {"CONFIRMED": 0, "DEVELOPING": 1, "EXTENDED": 2}
    setups.sort(key=lambda x: (stage_order.get(x["stage"], 9), -x["quality_score"], -x["touches"]))

    confirmed = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    developing = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    near_brk = sum(1 for x in setups if x["stage"] == "DEVELOPING" and x["gap_to_top_pct"] >= -4.5)

    report = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Chart Patterns",
        "subcategory": "Multiple Bottom",
        "summary": {
            "total": len(setups),
            "confirmed": confirmed,
            "developing": developing,
            "rejected": 0,
            "near_breakout": near_brk,
            "fresh_breakout": confirmed,
        },
        "study": _backtest_study(processed),
        "setups": setups,
    }
    os.makedirs(os.path.dirname(MULTIPLE_BOTTOM_PATH), exist_ok=True)
    with open(MULTIPLE_BOTTOM_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report