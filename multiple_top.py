import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

MULTIPLE_TOP_PATH = os.path.join("public", "multiple_top.json")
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
MIN_SPAN_DAYS = 20
MAX_SPAN_DAYS = 110
MIN_DEPTH_PCT = 5.5
MAX_DEPTH_PCT = 18.0
MIN_PRIOR_RALLY_PCT = 14.0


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


def _calc_atr_pct(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> float:
    if len(closes) < period + 2:
        return 2.2
    tr = np.maximum(
        highs[1:] - lows[1:],
        np.maximum(np.abs(highs[1:] - closes[:-1]), np.abs(lows[1:] - closes[:-1])),
    )
    atr = float(np.nanmean(tr[-period:]))
    last_c = float(closes[-1])
    return (atr / last_c) * 100.0 if last_c > 0 else 2.2


def _find_swing_highs(highs: np.ndarray, order: int = 3) -> list[int]:
    n = len(highs)
    idxs = list()
    for i in range(order, n - order):
        val = highs[i]
        if not np.isfinite(val):
            continue
        left = highs[i - order : i]
        right = highs[i + 1 : i + order + 1]
        if val >= np.nanmax(left) and val >= np.nanmax(right):
            if not idxs or (i - idxs[-1]) >= 5:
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
) -> tuple[float, float, float]:
    wick_scores = list()
    touch_vols = list()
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
            body_hi = max(float(opens[k]), float(closes[k]))
            upper_wick = max(0.0, float(highs[k]) - body_hi) / rng
            close_rej = (float(highs[k]) - float(closes[k])) / rng
            bar_score = 0.55 * upper_wick + 0.45 * close_rej
            if bar_score > best_bar:
                best_bar = bar_score
        wick_scores.append(best_bar)

        va = max(0, idx - 2)
        vb = min(n, idx + 3)
        v_slice = vols[va:vb]
        touch_vols.append(float(np.nanmean(v_slice)) if len(v_slice) else 0.0)
        touch_rsis.append(float(np.nanmax(rsi_arr[a:b])))

    rej_pct = round(float(np.mean(wick_scores)) * 100.0, 1) if wick_scores else 0.0
    if len(touch_vols) >= 2 and touch_vols[0] > 0:
        decay_pct = round(((touch_vols[-1] - touch_vols[0]) / touch_vols[0]) * 100.0, 1)
    else:
        decay_pct = 0.0
    rsi_div = round(touch_rsis[-1] - touch_rsis[0], 1) if len(touch_rsis) >= 2 else 0.0
    return rej_pct, decay_pct, rsi_div


def _detect_multiple_top(df: pd.DataFrame, nifty_c=None) -> dict | None:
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
    if curr_close < MIN_PRICE_INR:
        return None

    avg_vol20 = float(np.nanmean(win_v[-21:-1])) if len(win_v) >= 21 else float(np.nanmean(win_v))
    if avg_vol20 <= 0 or (curr_close * avg_vol20) < MIN_TURNOVER_INR:
        return None

    atr_pct = _calc_atr_pct(win_h, win_l, win_c, 14)
    zone_tol_pct = min(1.8, max(1.0, atr_pct * 0.70))
    rsi_arr = _calc_rsi(win_c, 14)
    sma20 = float(np.nanmean(win_c[-20:]))
    sma50 = float(np.nanmean(win_c[-50:]))
    sma50_prev = float(np.nanmean(win_c[-60:-10]))
    sma200 = float(np.nanmean(win_c[-200:]))

    swing_idx = _find_swing_highs(win_h, order=3)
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
        prior_trough = float(np.nanmin(win_l[pre_start : i0 + 1]))
        base_high = float(win_h[i0])
        if prior_trough <= 0:
            continue
        prior_rally_pct = ((base_high - prior_trough) / prior_trough) * 100.0
        if prior_rally_pct < MIN_PRIOR_RALLY_PCT:
            continue

        band_hi = base_high * (1.0 + zone_tol_pct / 100.0)
        band_lo = base_high * (1.0 - zone_tol_pct / 100.0)
        cluster = [idx for idx in swing_idx[anchor_pos:] if band_lo <= float(win_h[idx]) <= band_hi]
        if len(cluster) < 2:
            continue
        span_days = int(cluster[-1] - cluster[0])
        if span_days < MIN_SPAN_DAYS or span_days > MAX_SPAN_DAYS or (LOOKBACK_DAYS - 1 - cluster[-1]) > 45:
            continue

        ceil_val = float(max(win_h[idx] for idx in cluster))
        if float(np.nanmax(win_h[cluster[0] :])) > ceil_val * 1.008:
            continue
        inter_l = win_l[cluster[0] : cluster[-1] + 1]
        if len(inter_l) < 5:
            continue
        neckline = float(np.nanmin(inter_l))
        depth_pct = ((ceil_val - neckline) / ceil_val) * 100.0 if ceil_val > 0 else 0.0
        if depth_pct < MIN_DEPTH_PCT or depth_pct > MAX_DEPTH_PCT:
            continue

        rej_pct, vol_decay_pct, rsi_div = _touch_metrics(win_o, win_h, win_l, win_c, win_v, rsi_arr, cluster)

        seg_c = win_c[cluster[0] :]
        seg_v = win_v[cluster[0] :]
        diffs = np.diff(seg_c)
        v_tail = seg_v[1:]
        up_vol = float(np.nansum(v_tail[diffs > 0]))
        dn_vol = float(np.nansum(v_tail[diffs < 0]))
        dn_up_ratio = round(dn_vol / up_vol, 2) if up_vol > 0 else 1.5

        gap_to_neck_pct = ((curr_close - neckline) / neckline) * 100.0
        vol_ratio = round(float(win_v[-1]) / avg_vol20, 2)

        pts_touch = 25.0 if len(cluster) >= 3 else 15.0
        pts_vol_decay = 15.0 if vol_decay_pct <= -25.0 else (10.0 if vol_decay_pct <= 0.0 else (4.0 if vol_decay_pct <= 15.0 else 0.0))
        pts_rej = min(15.0, max(0.0, (rej_pct - 25.0) * 0.38))
        pts_rsi = 15.0 if rsi_div <= -5.0 else (10.0 if rsi_div <= -1.5 else (5.0 if rsi_div <= 0.0 else 0.0))
        pts_obv = 15.0 if dn_up_ratio >= 1.25 else (10.0 if dn_up_ratio >= 1.05 else (5.0 if dn_up_ratio >= 0.95 else 0.0))
        pts_dma = 15.0 if (curr_close < sma20 and curr_close < sma50 and sma50 <= sma50_prev) else (8.0 if curr_close < sma20 else 0.0)
        inst_score = round(min(100.0, pts_touch + pts_vol_decay + pts_rej + pts_rsi + pts_obv + pts_dma), 1)

        # Pure Bearish Multiple Top Distribution & Neckline Breakdown Logic
        if inst_score < 70.0 or rej_pct < 42.0 or vol_decay_pct > 0.0 or dn_up_ratio < 1.15 or atr_pct > 2.45 or sma50 > sma50_prev:
            continue
        rs_weak_ok = True
        if nifty_c is not None and len(nifty_c) >= len(closes) and len(closes) >= 64:
            nc_sub = nifty_c[:len(closes)]
            if closes[-64] > 0 and nc_sub[-64] > 0:
                rs_weak_ok = ((closes[-1] / closes[-64]) - 1.0) <= ((float(nc_sub[-1]) / float(nc_sub[-64])) - 1.0) - 0.05
        if not rs_weak_ok:
            continue
        if gap_to_neck_pct < -10.0:
            continue
        elif gap_to_neck_pct < -5.0:
            stage = "EXTENDED"
            sub_stage = "EXTENDED"
            entry_px = round(curr_close, 2)
        elif curr_close < neckline * 0.998:
            rs_weak_ok = True
            if nifty_c is not None and len(nifty_c) >= len(closes) and len(closes) >= 64:
                nc_sub = nifty_c[:len(closes)]
                if closes[-64] > 0 and nc_sub[-64] > 0:
                    rs_weak_ok = ((closes[-1] / closes[-64]) - 1.0) <= ((float(nc_sub[-1]) / float(nc_sub[-64])) - 1.0) - 0.06
            if not rs_weak_ok:
                continue
            rs_weak_ok = True
            if nifty_c is not None and len(nifty_c) >= len(closes) and len(closes) >= 64:
                nc_sub = nifty_c[:len(closes)]
                if closes[-64] > 0 and nc_sub[-64] > 0:
                    rs_weak_ok = ((closes[-1] / closes[-64]) - 1.0) <= ((float(nc_sub[-1]) / float(nc_sub[-64])) - 1.0) - 0.06
            if not rs_weak_ok:
                continue
            if not (-2.5 <= gap_to_neck_pct <= -0.2 and vol_ratio >= 1.25 and curr_close < curr_open and curr_close < sma20 and sma20 < sma50 and sma50 < sma50_prev and curr_close < sma200):
                continue
            stage = "CONFIRMED"
            sub_stage = "BREAKDOWN"
            entry_px = round(curr_close, 2)
        elif gap_to_neck_pct <= 6.5:
            stage = "DEVELOPING"
            sub_stage = "PRE-BREAKDOWN"
            entry_px = round(neckline * 0.999, 2)
        else:
            continue

        stop_px = round(min(ceil_val * 1.005, neckline * 1.055), 2)
        target_px = round(max(1.0, neckline - 0.75 * (ceil_val - neckline)), 2)

        footprint_lbl = f"{sub_stage} | Rej {rej_pct:.0f}% | Vol {vol_decay_pct:+.0f}% | RSI {rsi_div:+.1f} | D/U {dn_up_ratio:.2f}x"

        cand = (1 if stage == "CONFIRMED" else 0, len(cluster), inst_score, {
            "touches": len(cluster),
            "box_days": span_days,
            "close": round(curr_close, 2),
            "box_top": round(ceil_val, 2),
            "box_floor": round(neckline, 2),
            "mid_stop": stop_px,
            "entry": entry_px,
            "target": target_px,
            "box_height_pct": round(depth_pct, 2),
            "gap_to_top_pct": round(gap_to_neck_pct, 2),
            "vol_ratio": vol_ratio,
            "gap_open_pct": round(((curr_open - prev_close) / prev_close) * 100.0, 2) if prev_close > 0 else 0.0,
            "prior_move_pct": round(prior_rally_pct, 1),
            "absorption_pct": rej_pct,
            "vol_decay_pct": vol_decay_pct,
            "rsi_div": rsi_div,
            "up_down_ratio": dn_up_ratio,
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
    risk_pct = round(((stop - entry) / entry) * 100.0, 2) if entry > 0 else 0.0
    reward_pct = round(((entry - target) / entry) * 100.0, 2) if entry > 0 else 0.0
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
            det = _detect_multiple_top(sub, nifty_c)
            if not det or det["stage"] not in ("CONFIRMED", "DEVELOPING"):
                continue
            fwd = df.iloc[-off : -off + 22]
            opens = _col(fwd, ("Open", "open"))
            closes = _col(fwd, ("Close", "close"))
            lows = _col(fwd, ("Low", "low"))
            highs = _col(fwd, ("High", "high"))
            if opens is None or closes is None or lows is None or highs is None or len(closes) < 6:
                continue
            nk = float(det["box_floor"])
            cur_stp = float(det["mid_stop"])
            target = float(det["target"])
            fill_i, en = None, None
            if det["stage"] == "CONFIRMED":
                en0 = float(opens[0])
                if en0 <= nk * 1.004 and (float(det["close"]) - en0) / float(det["close"]) <= 0.025 and en0 < cur_stp:
                    fill_i, en = 0, en0
            else:
                for k in range(min(7, len(closes) - 1)):
                    if closes[k] < nk * 0.995 and closes[k] < opens[k]:
                        cand = float(opens[k + 1])
                        if cand <= nk * 1.003 and (nk - cand) / nk <= 0.030 and cand < cur_stp:
                            fill_i, en = k + 1, cand
                            break
            if fill_i is None or en is None:
                continue
            part_px = en * 0.96
            bh_flag = False
            exit_px = float(closes[-1])
            for j in range(fill_i, len(closes)):
                op, lo, hi = float(opens[j]), float(lows[j]), float(highs[j])
                if hi >= cur_stp:
                    exit_px = float(max(op, cur_stp))
                    break
                if not bh_flag and lo <= part_px:
                    bh_flag = True
                    cur_stp = min(cur_stp, en * 0.994)
                if lo <= target:
                    exit_px = float(min(op, target)) if op <= target else target
                    break
            gross = (0.5 * ((en - part_px) / en) + 0.5 * ((en - exit_px) / en)) if bh_flag else ((en - exit_px) / en)
            net = gross - ROUND_TRIP_COST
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


def build_multiple_top_report(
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
        det = _detect_multiple_top(df, nifty_c)
        if not det:
            continue
        frec = fundamentals.get(sym) if isinstance(fundamentals, dict) else None
        roe = float(frec.get("roe", 0.0)) if isinstance(frec, dict) and frec.get("roe") is not None else 0.0
        rs_rank = rs_rank_map.get(sym, 50)
        q_score = int(round(min(100.0, det["inst_score"] * 0.85 + 15.0)))
        if det["stage"] != "CONFIRMED" and q_score < 72:
            continue
        row = {
            "ticker": sym.replace(".NS", ""),
            "exchange": "NSE",
            "sector": DISPLAY_SECTORS.get(sym.replace(".NS", ""), sector_map.get(sym, "OTHER")),
            "rs_rank": rs_rank,
            "roe": round(roe, 1),
            "quality_score": q_score,
            **det,
        }
        setups.append(row)

    stage_order = {"CONFIRMED": 0, "DEVELOPING": 1, "EXTENDED": 2}
    setups.sort(key=lambda x: (stage_order.get(x["stage"], 9), -x["quality_score"], -x["touches"]))

    confirmed = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    developing = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    near_brk = sum(1 for x in setups if x["stage"] == "DEVELOPING" and x["gap_to_top_pct"] <= 4.5)

    report = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Chart Patterns",
        "subcategory": "Multiple Top",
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
    os.makedirs(os.path.dirname(MULTIPLE_TOP_PATH), exist_ok=True)
    with open(MULTIPLE_TOP_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report