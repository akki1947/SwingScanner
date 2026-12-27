import json, os, pickle
import numpy as np
import pandas as pd
from ichimoku_kumo_breakout import _align_nifty, DISPLAY_SECTORS, ROUND_TRIP_COST

EMA_CROSS_PATH = os.path.join("public", "ema_crossover.json")

def _sma_seeded_ema(arr: np.ndarray, span: int) -> np.ndarray:
    out = np.full(len(arr), np.nan)
    if len(arr) < span:
        return out
    alpha = 2.0 / (span + 1.0)
    out[span - 1] = float(np.mean(arr[:span]))
    for i in range(span, len(arr)):
        out[i] = alpha * float(arr[i]) + (1.0 - alpha) * out[i - 1]
    return out

def _calc_rsi14(c: np.ndarray) -> np.ndarray:
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.where(d > 0, d, 0.0)).ewm(alpha=1 / 14, adjust=False).mean().values
    dn = pd.Series(np.where(d < 0, -d, 0.0)).ewm(alpha=1 / 14, adjust=False).mean().values
    return 100.0 - (100.0 / (1.0 + up / np.maximum(dn, 1e-6)))

def _prep_ema_cross(df: pd.DataFrame):
    if df is None or len(df) < 260 or "Close" not in df.columns:
        return None
    o = df["Open"].astype(float).values
    h = df["High"].astype(float).values
    l = df["Low"].astype(float).values
    c = df["Close"].astype(float).values
    v = df["Volume"].astype(float).values if "Volume" in df.columns else np.ones(len(c))
    sma20 = pd.Series(c).rolling(20).mean().values
    ema20 = _sma_seeded_ema(c, 20)
    ema50 = _sma_seeded_ema(c, 50)
    ema200 = _sma_seeded_ema(c, 200)
    rsi14 = _calc_rsi14(c)
    v20 = pd.Series(v).shift(1).rolling(20).mean().values
    high252 = pd.Series(h).shift(1).rolling(252, min_periods=200).max().values
    prev_c = np.roll(c, 1); prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev_c), np.abs(l - prev_c)))
    atr14 = pd.Series(tr).rolling(14).mean().values
    return o, h, l, c, v, sma20, ema20, ema50, ema200, rsi14, v20, high252, atr14

def _detect_ema_cross_at_bar(prep, t: int, nifty_arr=None, allow_developing: bool = False, enforce_nifty: bool = True, is_live_scan: bool = False) -> dict | None:
    o, h, l, c, v, sma20, ema20, ema50, ema200, rsi14, v20, high252, atr14 = prep
    if t < 220 or np.isnan(ema200[t]) or np.isnan(v20[t]) or v20[t] <= 0 or np.isnan(atr14[t]) or np.isnan(high252[t]):
        return None
    px, atr_v = float(c[t]), float(atr14[t])
    turnover_cr = (px * float(v20[t])) / 1e7
    if px < 150.0 or turnover_cr < 25.0 or (atr_v / px) > 0.030:
        return None
    e20, e50, e200 = float(ema20[t]), float(ema50[t]), float(ema200[t])
    if px < e200 * 0.985 or e50 < e200 * 0.975 or e50 < float(ema50[t - 8]) * 0.999 or e200 < float(ema200[t - 10]) * 0.998 or px < float(high252[t]) * 0.87:
        return None
    if enforce_nifty and nifty_arr is not None:
        nc, nsma50 = nifty_arr
        if t < len(nc) and np.isfinite(nc[t]) and np.isfinite(nsma50[t]) and nc[t] < nsma50[t] * 0.995:
            return None
    spread_pct = ((e20 - e50) / max(e50, 1e-6)) * 100.0
    vol_r = float(v[t]) / float(v20[t])
    clv = ((px - float(l[t])) - (float(h[t]) - px)) / max(float(h[t]) - float(l[t]), 1e-6)
    gain_1d = (px / float(c[t - 1])) - 1.0 if c[t - 1] > 0 else 0.0
    r63 = (px / float(c[t - 63])) - 1.0 if c[t - 63] > 0 else 0.0
    peak30 = float(np.max(h[t - 30 : t]))
    pb_low = float(np.min(l[t - 5 : t + 1]))
    dd_pct = ((peak30 - pb_low) / max(peak30, 1e-6)) * 100.0
    cross_bar = next((t - m for m in range(0, 6) if ema20[t - m] > ema50[t - m] and ema20[t - m - 1] <= ema50[t - m - 1]), None)
    max_v_cross = max((float(v[j]) / max(float(v20[j]), 1.0) for j in range(max(210, (cross_bar or t) - 4), t + 1) if c[j] > o[j]), default=vol_r) if cross_bar is not None else vol_r
    is_fresh_cross = (
        cross_bar is not None and cross_bar >= 210
        and e20 > e50 and e20 > float(ema20[t - 3])
        and np.all(ema20[cross_bar - 12 : cross_bar] < ema50[cross_bar - 12 : cross_bar])
        and px > e20 and max_v_cross >= 1.35 and (not is_live_scan or px >= float(o[t]) * 0.985)
        and (is_live_scan or (px > float(o[t]) and clv >= 0.45 and gain_1d <= 0.048 and px <= float(sma20[t]) * 1.045))
        and 52.0 <= float(rsi14[t]) <= 68.0
    )
    is_imminent = (
        allow_developing and (-1.00 <= spread_pct < 0.0)
        and e20 > float(ema20[t - 3]) and px > e50
        and np.all(ema20[t - 12 : t] < ema50[t - 12 : t])
    )
    if is_fresh_cross:
        stage = "CONFIRMED"
        entry = round(px, 2)
        age_d = t - cross_bar
        cross_lbl = f"Stage-2 EMA(20x50) Crossover ({age_d}d): EMA-20 Rs.{e20:,.2f} > EMA-50 Rs.{e50:,.2f} (+{spread_pct:.2f}%)"
        trig_lbl = f"Institutional Volume Impulse: Vol {vol_r:.2f}x | EMA-50 Rs.{e50:,.2f} > EMA-200 Rs.{e200:,.2f} | RSI(14)={float(rsi14[t]):.1f}"
        miss_lbl = ["All Stage-2 EMA(20x50) & Volume Impulse criteria confirmed"]
    elif is_imminent:
        stage = "DEVELOPING"
        entry = round(max(px * 1.002, float(h[t]) * 1.001), 2)
        age_d = 0
        cross_lbl = f"Imminent EMA(20x50) Crossover: EMA-20 Rs.{e20:,.2f} within {spread_pct:.2f}% of EMA-50 Rs.{e50:,.2f} after 12d+ base"
        trig_lbl = f"Stage-2 Uptrend Aligned: Close Rs.{px:,.2f} > EMA-50 Rs.{e50:,.2f} > EMA-200 Rs.{e200:,.2f} | Vol {vol_r:.2f}x"
        miss_lbl = [f"Awaiting EMA-20 (Rs.{e20:,.2f}) crossover above EMA-50 (Rs.{e50:,.2f}) on >= 1.35x volume"]
    else:
        return None
    stop = round(entry * 0.925, 2)
    target = round(entry * 1.120, 2)
    risk_pct, reward_pct = 7.5, 12.0
    rr_ratio = round((reward_pct - ROUND_TRIP_COST * 100.0) / (risk_pct + ROUND_TRIP_COST * 100.0), 2)
    score = 70.0 + min(12.0, (vol_r - 1.1) * 7.0) + min(10.0, (2.0 - abs(spread_pct)) * 4.0) + (5.0 if stage == "CONFIRMED" else 0.0)
    sig_score = int(round(min(98.0, score)))
    present = [
        cross_lbl,
        trig_lbl,
        f"Institutional Liquidity & Trend: Turnover Rs.{turnover_cr:,.0f} Cr/d | 63D Run +{r63 * 100.0:.1f}%",
        f"Long-Rally Hybrid Exit: 50% Lock at +4.5% (Rs.{entry * 1.045:,.2f}) + BE Trail, 50% Runner to Rs.{target:,.2f} (+12.0%)",
    ]
    return {
        "pattern": "EMA(20x50) Crossover", "stage": stage, "signal_score": sig_score, "quality_score": sig_score,
        "tier": "HIGH" if sig_score >= 80 else "MODERATE",
        "ema20": round(e20, 2), "ema50": round(e50, 2), "ema200": round(e200, 2),
        "spread_pct": round(spread_pct, 2), "cross_days": age_d, "rsi14": round(float(rsi14[t]), 1),
        "prior_run_pct": round(r63 * 100.0, 1), "pullback_pct": round(dd_pct, 1),
        "turnover_cr": round(turnover_cr, 1), "vol_ratio": round(max_v_cross, 2),
        "close": round(px, 2), "entry": entry, "mid_stop": stop, "target": target,
        "risk_pct": risk_pct, "reward_pct": reward_pct, "rr_ratio": rr_ratio,
        "present_confirmations": present, "missing_confirmations": miss_lbl,
        "invalidation": f"Daily close below stop Rs.{stop:,.2f} (-7.5%) or EMA-20 turning back below EMA-50 invalidates setup.",
    }

def _run_ema_cross_backtest(raw_map: dict[str, pd.DataFrame], fund_map: dict | None = None) -> dict:
    bt_map = raw_map
    if os.path.exists("ohlcv_5y_cache.pkl"):
        try:
            bt_map = pickle.load(open("ohlcv_5y_cache.pkl", "rb"))
        except Exception:
            bt_map = raw_map
    trades, nifty_df = [], bt_map.get("^NSEI")
    for sym, df in bt_map.items():
        if sym.startswith("^") or df is None or len(df) < 260:
            continue
        if isinstance(fund_map, dict):
            finfo = fund_map.get(sym, {})
            if finfo.get("passed") is False or float(finfo.get("mcap_cr", 0) or 0) < 3000.0:
                continue
            if float(finfo.get("roe", 0) or 0) < 12.0 and float(finfo.get("roce", 0) or 0) < 14.0:
                continue
        prep = _prep_ema_cross(df)
        if prep is None:
            continue
        o, h, l, c = prep[0], prep[1], prep[2], prep[3]
        n_arr, n, t, last_t = _align_nifty(df, nifty_df), len(c), 220, -999
        while t <= n - 26:
            if t - last_t < 20:
                t += 1
                continue
            sig = _detect_ema_cross_at_bar(prep, t, nifty_arr=n_arr, allow_developing=False, enforce_nifty=True, is_live_scan=False)
            if sig is None:
                t += 1
                continue
            ent = float(o[t + 1])
            if not np.isfinite(ent) or ent <= 0 or ent > float(c[t]) * 1.015:
                t += 1
                continue
            stp, tgt = round(ent * 0.925, 2), round(ent * 1.120, 2)
            last_t = t
            half1_px, cur_s, exit_px = None, stp, float(c[min(n - 1, t + 25)])
            for j in range(t + 1, min(n, t + 26)):
                if float(l[j]) <= cur_s:
                    exit_px = min(float(o[j]), cur_s)
                    break
                if half1_px is None and float(h[j]) >= ent * 1.045:
                    half1_px = ent * 1.045
                    cur_s = max(cur_s, ent * 1.005)
                if float(h[j]) >= tgt:
                    exit_px = max(float(o[j]), tgt) if float(o[j]) >= tgt else tgt
                    break
            gross = (0.5 * ((half1_px - ent) / ent) + 0.5 * ((exit_px - ent) / ent)) if half1_px is not None else ((exit_px - ent) / ent)
            trades.append((gross - ROUND_TRIP_COST) * 100.0)
            t += 20
    if not trades:
        return {"trades": 0, "win_rate": 0.0, "avg_net_pct": 0.0, "profit_factor": 0.0}
    arr = np.array(trades, dtype=float)
    wins, losses = arr[arr > 0], arr[arr <= 0]
    pf_val = round((float(np.sum(wins)) if len(wins) else 0.0) / max(abs(float(np.sum(losses))) if len(losses) else 1.0, 0.01), 2)
    return {"trades": int(len(arr)), "win_rate": round(float(np.mean(arr > 0) * 100.0), 1), "avg_net_pct": round(float(np.mean(arr)), 2), "profit_factor": min(99.99, pf_val)}

def build_ema_crossover_report(raw_map: dict[str, pd.DataFrame], fund_map: dict, sector_map: dict, updated_ist: str, session_mode: str) -> dict:
    ret63 = {sym: (pd.to_numeric(df["Close"], errors="coerce").dropna().values[-1] / pd.to_numeric(df["Close"], errors="coerce").dropna().values[-64]) - 1.0 for sym, df in raw_map.items() if not sym.startswith("^") and df is not None and "Close" in df.columns and len(pd.to_numeric(df["Close"], errors="coerce").dropna()) >= 65 and pd.to_numeric(df["Close"], errors="coerce").dropna().values[-64] > 0}
    sorted_syms = sorted(ret63.keys(), key=lambda k: ret63[k])
    rs_ranks = {s: int(round(((i + 1) / max(len(sorted_syms), 1)) * 100)) for i, s in enumerate(sorted_syms)}
    nifty_df, setups = raw_map.get("^NSEI"), []
    for sym, df in raw_map.items():
        if sym.startswith("^") or df is None or len(df) < 260:
            continue
        tkr = sym.replace(".NS", "").replace(".BO", "")
        finfo = fund_map.get(sym, {}) if isinstance(fund_map, dict) else {}
        if finfo.get("passed") is False or float(finfo.get("mcap_cr", 0) or 0) < 3000.0:
            continue
        if float(finfo.get("roe", 0) or 0) < 12.0 and float(finfo.get("roce", 0) or 0) < 14.0:
            continue
        prep = _prep_ema_cross(df)
        if prep is None:
            continue
        sig = _detect_ema_cross_at_bar(prep, len(df) - 1, nifty_arr=_align_nifty(df, nifty_df), allow_developing=True, enforce_nifty=False, is_live_scan=True)
        if sig is None:
            continue
        gap_pct = round(((float(prep[0][-1]) / float(prep[3][-2])) - 1.0) * 100.0, 2) if len(prep[3]) >= 2 and prep[3][-2] > 0 else 0.0
        sig.update({"ticker": tkr, "exchange": "BSE" if sym.endswith(".BO") else "NSE", "sector": DISPLAY_SECTORS.get(tkr, sector_map.get(sym, "OTHER")), "rs_rank": rs_ranks.get(sym, 50), "roe": round(float(finfo.get("roe", 0.0) or 0.0), 1), "box_end_date": str(df.index[-1])[:10], "gap_open_pct": gap_pct})
        setups.append(sig)
    setups.sort(key=lambda x: (0 if x["stage"] == "CONFIRMED" else 1, -x["signal_score"], -x["turnover_cr"]))
    study = _run_ema_cross_backtest(raw_map, fund_map=fund_map)
    conf_n, dev_n = sum(1 for x in setups if x["stage"] == "CONFIRMED"), sum(1 for x in setups if x["stage"] == "DEVELOPING")
    payload = {"updated_ist": updated_ist, "session_mode": session_mode, "category": "Swing Trade", "subcategory": "EMA(20x50) Crossover", "summary": {"total": len(setups), "confirmed": conf_n, "developing": dev_n, "fresh_breakout": conf_n, "near_breakout": dev_n, "rejected": 0}, "study": study, "setups": setups}
    os.makedirs("public", exist_ok=True)
    with open(EMA_CROSS_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
