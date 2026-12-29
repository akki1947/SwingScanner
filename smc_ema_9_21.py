import json
import os
import pickle
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

SMC_EMA_PATH = os.path.join("public", "smc_ema_9_21.json")
ROUND_TRIP_COST = 0.0045


def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    if df is None or not hasattr(df, "columns"):
        return None
    for n in names:
        if n in df.columns:
            return pd.to_numeric(df[n], errors="coerce").to_numpy(dtype=float)
    return None


def _fund_ok(fundamentals: dict | None, sym: str) -> bool:
    if not isinstance(fundamentals, dict):
        return True
    finfo = fundamentals.get(sym, {})
    if finfo.get("passed") is False or float(finfo.get("mcap_cr", 0) or 0) < 3000.0:
        return False
    if float(finfo.get("roe", 0) or 0) < 12.0 and float(finfo.get("roce", 0) or 0) < 14.0:
        return False
    return True


def _detect_smc_ema_at_bar(o, h, l, c, v, ema9, ema21, sma50, sma200, atr14, v20, rsi2, t: int, nifty_c=None, nifty_e20=None, rs_rank: float = 50.0) -> dict | None:
    if t < 215 or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0 or np.isnan(sma200[t]):
        return None
    lc, lo, lh, ll = float(c[t]), float(o[t]), float(h[t]), float(l[t])
    atr = float(atr14[t])
    if lc < MIN_PRICE_INR or (lc * float(v20[t])) < MIN_TURNOVER_INR or (atr / lc) * 100.0 > 2.45:
        return None
    rs63 = 0.0
    if nifty_c is not None and len(nifty_c) > t and t >= 63 and c[t - 63] > 0 and nifty_c[t - 63] > 0:
        if float(nifty_c[t]) < float(np.nanmean(nifty_c[t - 49 : t + 1])):
            return None
        if nifty_e20 is not None and len(nifty_e20) > t and float(nifty_c[t]) < float(nifty_e20[t]):
            return None
        rs63 = (((lc / c[t - 63]) - 1.0) - ((float(nifty_c[t]) / float(nifty_c[t - 63])) - 1.0)) * 100.0
        if rs63 < 5.0:
            return None
    if not (lc > ema9[t] and ema9[t] > ema21[t] and ema21[t] > sma50[t] and sma50[t] > sma200[t] and sma200[t] >= sma200[t - 10]):
        return None
    if not (ema9[t] > ema9[t - 2] and ema21[t] > ema21[t - 2]):
        return None
    if float(np.min(rsi2[t - 2 : t])) > 45.0:
        return None
    pb_rvol = float(v[t - 1] / max(v20[t], 1.0))
    if pb_rvol > 0.85:
        return None

    cross_bars = [k for k in range(t - 18, t - 2) if ema9[k] > ema21[k] and ema9[k - 1] <= ema21[k - 1]]
    if not cross_bars:
        return None
    cb = cross_bars[-1]

    sw_lo = float(np.min(l[cb - 12 : cb + 2]))
    prior_lo = float(np.min(l[cb - 35 : cb - 12]))
    if sw_lo > prior_lo * 1.005:
        return None

    prior_sh = float(np.max(h[cb - 25 : cb - 2]))
    impulse_hi = float(np.max(h[cb : t]))
    hi65 = float(np.max(h[max(0, t - 65) : t]))
    if impulse_hi <= prior_sh or impulse_hi < hi65 * 0.998:
        return None
    if t - cb >= 4 and np.any(c[cb + 2 : t] < ema21[cb + 2 : t]):
        return None

    fvg_zone = None
    for k in range(max(cb, 2), t - 1):
        if l[k + 1] > h[k - 1] + 0.10 * atr:
            fvg_zone = (float(h[k - 1]), float(l[k + 1]))
    if fvg_zone is None:
        return None

    cpos = (lc - ll) / max(lh - ll, 1e-6)
    touched_ema = (ll <= ema9[t] * 1.004) and (ll >= ema21[t] - 0.65 * atr)
    touched_fvg = (ll <= fvg_zone[1] * 1.004) and (lh >= fvg_zone[0])
    if not (touched_ema and touched_fvg and float(c[t - 1]) < impulse_hi):
        return None

    if lc > lo and cpos >= 0.62:
        stage, entry_px = "CONFIRMED", round(lc, 2)
    elif lc >= ema21[t] and cpos >= 0.45:
        stage, entry_px = "DEVELOPING", round(max(lc, float(ema9[t])) * 1.001, 2)
    else:
        return None

    zone_bot = min(ll, fvg_zone[0])
    stop_px = round(zone_bot - 1.35 * atr, 2)
    risk = entry_px - stop_px
    if risk <= 0.4 * atr or (risk / entry_px) > 0.085:
        return None
    target_px = round(entry_px + 2.2 * risk, 2)
    risk_pct = round((risk / entry_px) * 100.0, 2)
    reward_pct = round(((target_px - entry_px) / entry_px) * 100.0, 2)
    net_rr = round((reward_pct - 0.45) / (risk_pct + 0.45), 2)
    vol_ratio = round(float(v[t] / max(v20[t], 1.0)), 2)

    q_score = int(round(min(100.0, 58.0 + min(15.0, rs63 * 0.9) + min(12.0, (0.90 - pb_rvol) * 35.0) + (rs_rank / 100.0) * 15.0)))
    return {
        "stage": stage,
        "box_days": int(t - cb + 12),
        "close": round(lc, 2),
        "box_top": round(prior_sh, 2),
        "box_floor": round(sw_lo, 2),
        "ema9": round(float(ema9[t]), 2),
        "ema21": round(float(ema21[t]), 2),
        "fvg_low": round(fvg_zone[0], 2),
        "fvg_high": round(fvg_zone[1], 2),
        "mid_stop": stop_px,
        "entry": entry_px,
        "target": target_px,
        "box_height_pct": round(((impulse_hi - sw_lo) / max(sw_lo, 1e-6)) * 100.0, 2),
        "gap_to_top_pct": round(((lc - prior_sh) / max(prior_sh, 1e-6)) * 100.0, 2),
        "risk_pct": risk_pct,
        "reward_pct": reward_pct,
        "rr_ratio": net_rr,
        "vol_ratio": vol_ratio,
        "pb_rvol": round(pb_rvol, 2),
        "rs_excess": round(rs63, 1),
        "gap_open_pct": round(((lo - float(c[t - 1])) / max(float(c[t - 1]), 1e-6)) * 100.0, 2),
        "quality_score": q_score,
        "footprint": f"BOS {prior_sh:.1f} | FVG {fvg_zone[0]:.1f}-{fvg_zone[1]:.1f} | 9/21 EMA Retest | PB {pb_rvol:.2f}x",
        "start_idx": int(cb - 12),
    }


def _prep(df: pd.DataFrame):
    o, h, l, c, v = _col(df, ("Open", "open")), _col(df, ("High", "high")), _col(df, ("Low", "low")), _col(df, ("Close", "close")), _col(df, ("Volume", "volume"))
    if o is None or h is None or l is None or c is None or v is None or len(c) < 220:
        return None
    cs = pd.Series(c)
    ema9 = cs.ewm(span=9, adjust=False).mean().to_numpy(dtype=float)
    ema21 = cs.ewm(span=21, adjust=False).mean().to_numpy(dtype=float)
    sma50 = cs.rolling(50).mean().to_numpy(dtype=float)
    sma200 = cs.rolling(200).mean().to_numpy(dtype=float)
    prev_c = np.roll(c, 1)
    prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev_c), np.abs(l - prev_c)))
    atr14 = pd.Series(tr).rolling(14).mean().to_numpy(dtype=float)
    v20 = pd.Series(v).shift(1).rolling(20).mean().to_numpy(dtype=float)
    d2 = np.diff(c, prepend=c[0])
    u2 = pd.Series(np.where(d2 > 0, d2, 0.0)).ewm(alpha=0.5, adjust=False).mean().to_numpy(dtype=float)
    dn2 = pd.Series(np.where(d2 < 0, -d2, 0.0)).ewm(alpha=0.5, adjust=False).mean().to_numpy(dtype=float)
    rsi2 = 100.0 - (100.0 / (1.0 + u2 / np.maximum(dn2, 1e-6)))
    return o, h, l, c, v, ema9, ema21, sma50, sma200, atr14, v20, rsi2


def backtest_smc_ema_history(processed: dict[str, pd.DataFrame], fundamentals: dict | None = None, hold_bars: int = 28) -> dict:
    bt_map = processed
    if os.path.exists("ohlcv_5y_cache.pkl"):
        try:
            bt_map = pickle.load(open("ohlcv_5y_cache.pkl", "rb"))
        except Exception:
            bt_map = processed
    nifty_df = bt_map.get("^NSEI")
    nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
    nifty_e20 = pd.Series(nifty_c).ewm(span=20, adjust=False).mean().to_numpy(dtype=float) if nifty_c is not None else None
    rets = []
    for sym, df in bt_map.items():
        if sym.startswith("^") or not _fund_ok(fundamentals, sym):
            continue
        p = _prep(df)
        if p is None:
            continue
        o, h, l, c, v, ema9, ema21, sma50, sma200, atr14, v20, rsi2 = p
        n = len(c)
        last_exit = -1
        for t in range(215, n - hold_bars - 2):
            if t <= last_exit:
                continue
            det = _detect_smc_ema_at_bar(o, h, l, c, v, ema9, ema21, sma50, sma200, atr14, v20, rsi2, t, nifty_c, nifty_e20, 80.0)
            if not det or det["stage"] != "CONFIRMED":
                continue
            en = float(o[t + 1])
            lc = float(c[t])
            if not np.isfinite(en) or en <= 0 or en < lc * 0.996 or (en - lc) / lc > 0.025:
                continue
            stp, tgt = float(det["mid_stop"]), float(det["target"])
            cur_stp, bh, part_px, ex, ex_i = stp, False, en * 1.045, float(c[min(t + hold_bars, n - 1)]), hold_bars
            for j in range(1, hold_bars + 1):
                idx_j = t + j
                if idx_j >= n:
                    break
                if l[idx_j] <= cur_stp:
                    ex, ex_i = float(min(o[idx_j], cur_stp)), j
                    break
                if not bh and h[idx_j] >= part_px:
                    bh = True
                    cur_stp = max(cur_stp, en * 1.006)
                if h[idx_j] >= tgt:
                    ex, ex_i = (float(max(o[idx_j], tgt)) if o[idx_j] >= tgt else tgt), j
                    break
            gross = (0.5 * ((part_px - en) / en) + 0.5 * ((ex - en) / en)) if bh else ((ex - en) / en)
            rets.append(gross - ROUND_TRIP_COST)
            last_exit = t + ex_i
    if not rets:
        return {"trades": 0, "win_rate": 0.0, "avg_return_pct": 0.0, "avg_net_pct": 0.0, "cost_pct": 0.45}
    arr = np.array(rets, dtype=float)
    avg_v = round(float(np.mean(arr) * 100.0), 2)
    return {"trades": int(len(arr)), "win_rate": round(float(np.mean(arr > 0) * 100.0), 1), "avg_return_pct": avg_v, "avg_net_pct": avg_v, "cost_pct": 0.45}


def build_smc_ema_report(processed: dict[str, pd.DataFrame], fundamentals: dict, sector_map: dict, updated_ist: str, session_mode: str) -> dict:
    nifty_df = processed.get("^NSEI")
    nifty_c = _col(nifty_df, ("Close", "close")) if nifty_df is not None else None
    nifty_e20 = pd.Series(nifty_c).ewm(span=20, adjust=False).mean().to_numpy(dtype=float) if nifty_c is not None else None
    rs_scores = {}
    for sym, df in processed.items():
        if not sym.startswith("^") and df is not None and len(df) >= 65:
            c = _col(df, ("Close", "close"))
            if c is not None and c[-64] > 0:
                rs_scores[sym] = (c[-1] - c[-64]) / c[-64]
    sorted_syms = sorted(rs_scores, key=rs_scores.get)
    rs_rank_map = {sym: int(round((idx / max(1, len(sorted_syms) - 1)) * 99)) + 1 for idx, sym in enumerate(sorted_syms)}

    setups = []
    for sym, df in processed.items():
        if sym.startswith("^") or not _fund_ok(fundamentals, sym):
            continue
        p = _prep(df)
        if p is None:
            continue
        o, h, l, c, v, ema9, ema21, sma50, sma200, atr14, v20, rsi2 = p
        t = len(c) - 1
        rs_rank = rs_rank_map.get(sym, 50)
        det = _detect_smc_ema_at_bar(o, h, l, c, v, ema9, ema21, sma50, sma200, atr14, v20, rsi2, t, nifty_c, nifty_e20, rs_rank)
        if not det:
            continue
        si = det.pop("start_idx")
        det["box_start_date"] = str(df.index[si])[:10]
        det["box_end_date"] = str(df.index[t])[:10]
        frec = fundamentals.get(sym, {}) if isinstance(fundamentals, dict) else {}
        roe = float(frec.get("roe", 0.0) or 0.0)
        setups.append({
            "ticker": sym.replace(".NS", ""),
            "exchange": "NSE",
            "sector": sector_map.get(sym, "OTHER"),
            "rs_rank": rs_rank,
            "roe": round(roe, 1),
            **det,
        })
    stage_order = {"CONFIRMED": 0, "DEVELOPING": 1}
    setups.sort(key=lambda x: (stage_order.get(x["stage"], 9), -x["quality_score"]))
    confirmed = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    developing = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    report = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Candle Pattern",
        "subcategory": "9 & 21 EMA Crossover (SMC)",
        "summary": {"total": len(setups), "confirmed": confirmed, "developing": developing, "rejected": 0, "near_breakout": developing, "fresh_breakout": confirmed},
        "study": backtest_smc_ema_history(processed, fundamentals),
        "setups": setups,
    }
    os.makedirs("public", exist_ok=True)
    with open(SMC_EMA_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report
