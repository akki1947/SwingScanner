import json, os, pickle
import numpy as np
import pandas as pd
from ichimoku_kumo_breakout import _align_nifty, DISPLAY_SECTORS, ROUND_TRIP_COST

GOLDEN_CROSS_PATH = os.path.join("public", "golden_cross_swing.json")

def _prep_gc_snapback(df: pd.DataFrame):
    if df is None or len(df) < 260 or "Close" not in df.columns:
        return None
    o = df["Open"].astype(float).values
    h = df["High"].astype(float).values
    l = df["Low"].astype(float).values
    c = df["Close"].astype(float).values
    v = df["Volume"].astype(float).values if "Volume" in df.columns else np.ones(len(c))
    cs, hs = pd.Series(c), pd.Series(h)
    sma10 = cs.rolling(10).mean().values
    sma20 = cs.rolling(20).mean().values
    sma50 = cs.rolling(50).mean().values
    sma200 = cs.rolling(200).mean().values
    high252 = hs.shift(1).rolling(252, min_periods=200).max().values
    v20 = pd.Series(v).shift(1).rolling(20).mean().values
    prev_c = np.roll(c, 1); prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev_c), np.abs(l - prev_c)))
    atr14 = pd.Series(tr).rolling(14).mean().values
    delta = np.diff(c, prepend=c[0])
    g2 = pd.Series(np.where(delta > 0, delta, 0.0)).ewm(alpha=1/2, adjust=False).mean().values
    l2 = pd.Series(np.where(delta < 0, -delta, 0.0)).ewm(alpha=1/2, adjust=False).mean().values
    rsi2 = 100.0 - (100.0 / (1.0 + g2 / np.maximum(l2, 1e-6)))
    return o, h, l, c, v, sma10, sma20, sma50, sma200, high252, v20, atr14, rsi2

def _detect_gc_snapback_at_bar(prep, t: int, nifty_arr=None, allow_developing: bool = False, enforce_nifty: bool = True) -> dict | None:
    o, h, l, c, v, sma10, sma20, sma50, sma200, high252, v20, atr14, rsi2 = prep
    if t < 255 or np.isnan(sma200[t]) or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0 or np.isnan(high252[t]):
        return None
    px, atr_v = float(c[t]), float(atr14[t])
    turnover_cr = (px * float(v20[t])) / 1e7
    if px < 150.0 or turnover_cr < 25.0 or (atr_v / px) > 0.032:
        return None
    if enforce_nifty and nifty_arr is not None:
        nc, nsma50 = nifty_arr
        if t < len(nc) and np.isfinite(nc[t]) and np.isfinite(nsma50[t]) and nc[t] < nsma50[t] * 0.995:
            return None
    r63 = (px / float(c[t - 63])) - 1.0 if c[t - 63] > 0 else 0.0
    if r63 < 0.14 or px < float(high252[t]) * 0.88:
        return None
    if not (sma50[t] > sma200[t] and sma50[t] > sma50[t - 5] and px >= sma50[t] * 0.965 and px > sma200[t]):
        return None
    drop3d_prev = (float(c[t - 1]) / float(c[t - 4])) - 1.0 if c[t - 4] > 0 else 0.0
    drop3d_now = (px / float(c[t - 3])) - 1.0 if c[t - 3] > 0 else 0.0
    vol_r = float(v[t]) / float(v20[t])
    clv = ((px - float(l[t])) - (float(h[t]) - px)) / max(float(h[t]) - float(l[t]), 1e-6)
    peak30 = float(np.max(h[t - 30 : t]))
    pb_low = float(np.min(l[t - 5 : t + 1]))
    dd_pct = ((peak30 - pb_low) / max(peak30, 1e-6)) * 100.0
    prior_run_pct = r63 * 100.0
    if rsi2[t - 1] <= 10.0 and drop3d_prev <= -0.042 and px > float(o[t]) and px > float(c[t - 1]) and vol_r >= 1.20 and clv >= 0.30:
        stage, entry, r2_val, dip_pct = "CONFIRMED", round(px, 2), round(float(rsi2[t - 1]), 1), round(abs(drop3d_prev) * 100.0, 1)
    elif allow_developing and rsi2[t] <= 10.0 and drop3d_now <= -0.042:
        stage, entry, r2_val, dip_pct = "DEVELOPING", round(max(px * 1.002, float(h[t]) * 1.001), 2), round(float(rsi2[t]), 1), round(abs(drop3d_now) * 100.0, 1)
    else:
        return None
    stop = round(entry * 0.920, 2)
    target = round(entry * 1.095, 2)
    risk_pct, reward_pct = 8.0, 9.5
    rr_ratio = round((reward_pct - ROUND_TRIP_COST * 100.0) / (risk_pct + ROUND_TRIP_COST * 100.0), 2)
    score = 64.0 + min(14.0, (10.0 - r2_val) * 1.6) + min(12.0, max(0.0, (vol_r - 1.0) * 18.0)) + min(6.0, max(0.0, (r63 - 0.14) * 30.0)) + (4.0 if stage == "CONFIRMED" else 0.0)
    sig_score = int(round(min(98.0, score)))
    present = [
        f"Golden Cross Regime: SMA-50 (Rs.{float(sma50[t]):,.2f}) > SMA-200 (Rs.{float(sma200[t]):,.2f}) | 52W High >= 88%",
        f"Connors RSI(2) Capitulation: RSI(2)={r2_val:.1f} after -{dip_pct:.1f}% 3D profit-booking dip",
        f"Volume-Supported Reversal: Trigger Vol {vol_r:.2f}x 20D avg | CLV {clv:+.2f} | Turnover Rs.{turnover_cr:,.0f} Cr/d",
        f"Hybrid Exit Plan: 50% Lock at Close > SMA-10 (Rs.{float(sma10[t]):,.2f}) + BE Trail, 50% Runner to Rs.{target:,.2f} (+9.5%)",
    ]
    missing = ["All Golden Cross + RSI(2) Capitulation & Volume Reversal triggers confirmed"] if stage == "CONFIRMED" else [f"Awaiting bullish green reversal close above Rs.{px:,.2f} on >=1.20x volume"]
    return {"pattern": "Golden Cross Pullback", "stage": stage, "signal_score": sig_score, "quality_score": sig_score, "tier": "HIGH" if sig_score >= 80 else "MODERATE", "sma50": round(float(sma50[t]), 2), "sma200": round(float(sma200[t]), 2), "sma10": round(float(sma10[t]), 2), "rsi2": r2_val, "prior_run_pct": round(prior_run_pct, 1), "pullback_pct": round(dd_pct, 1), "turnover_cr": round(turnover_cr, 1), "vol_ratio": round(vol_r, 2), "close": round(px, 2), "entry": entry, "mid_stop": stop, "target": target, "risk_pct": risk_pct, "reward_pct": reward_pct, "rr_ratio": rr_ratio, "present_confirmations": present, "missing_confirmations": missing, "invalidation": f"Daily close below stop Rs.{stop:,.2f} (-8.0%) invalidates swing snapback setup."}

def _run_gc_backtest(raw_map: dict[str, pd.DataFrame], fund_map: dict | None = None) -> dict:
    bt_map = raw_map
    if os.path.exists("ohlcv_5y_cache.pkl"):
        try:
            bt_map = pickle.load(open("ohlcv_5y_cache.pkl", "rb"))
        except Exception:
            bt_map = raw_map
    trades, nifty_df = [], bt_map.get("^NSEI")
    for sym, df in bt_map.items():
        if sym.startswith("^") or df is None or len(df) < 260: continue
        if isinstance(fund_map, dict) and fund_map.get(sym, {}).get("passed") is False: continue
        prep = _prep_gc_snapback(df)
        if prep is None: continue
        o, h, l, c, sma10 = prep[0], prep[1], prep[2], prep[3], prep[5]
        n_arr, n, t = _align_nifty(df, nifty_df), len(c), 255
        while t <= n - 18:
            sig = _detect_gc_snapback_at_bar(prep, t, nifty_arr=n_arr, allow_developing=False, enforce_nifty=True)
            if sig is None: t += 1; continue
            ent = float(o[t + 1])
            if not np.isfinite(ent) or ent <= 0 or ent > float(c[t]) * 1.015: t += 1; continue
            stp, tgt = round(ent * 0.920, 2), round(ent * 1.095, 2)
            half1_px, cur_s, exit_px = None, stp, float(c[min(n - 1, t + 15)])
            for j in range(t + 1, min(n, t + 16)):
                if float(l[j]) <= cur_s:
                    exit_px = min(float(o[j]), cur_s); break
                if half1_px is None and j > t + 1 and float(c[j]) > float(sma10[j]):
                    half1_px = float(c[j])
                    cur_s = max(cur_s, ent * 1.005)
                if float(h[j]) >= tgt:
                    exit_px = max(float(o[j]), tgt) if float(o[j]) >= tgt else tgt; break
            gross = (0.5 * ((half1_px - ent) / ent) + 0.5 * ((exit_px - ent) / ent)) if half1_px is not None else ((exit_px - ent) / ent)
            trades.append((gross - ROUND_TRIP_COST) * 100.0)
            t += 10
    if not trades:
        return {"trades": 0, "win_rate": 0.0, "avg_net_pct": 0.0, "profit_factor": 0.0}
    arr = np.array(trades, dtype=float)
    wins, losses = arr[arr > 0], arr[arr <= 0]
    return {"trades": int(len(arr)), "win_rate": round(float(np.mean(arr > 0) * 100.0), 1), "avg_net_pct": round(float(np.mean(arr)), 2), "profit_factor": round((float(np.sum(wins)) if len(wins) else 0.0) / max(abs(float(np.sum(losses))) if len(losses) else 1e-6, 1e-6), 2)}

def build_golden_cross_report(raw_map: dict[str, pd.DataFrame], fund_map: dict, sector_map: dict, updated_ist: str, session_mode: str) -> dict:
    ret63 = {sym: (pd.to_numeric(df["Close"], errors="coerce").dropna().values[-1] / pd.to_numeric(df["Close"], errors="coerce").dropna().values[-64]) - 1.0 for sym, df in raw_map.items() if not sym.startswith("^") and df is not None and "Close" in df.columns and len(pd.to_numeric(df["Close"], errors="coerce").dropna()) >= 65 and pd.to_numeric(df["Close"], errors="coerce").dropna().values[-64] > 0}
    sorted_syms = sorted(ret63.keys(), key=lambda k: ret63[k])
    rs_ranks = {s: int(round(((i + 1) / max(len(sorted_syms), 1)) * 100)) for i, s in enumerate(sorted_syms)}
    nifty_df, setups = raw_map.get("^NSEI"), []
    for sym, df in raw_map.items():
        if sym.startswith("^") or df is None or len(df) < 260: continue
        prep = _prep_gc_snapback(df)
        if prep is None: continue
        sig = _detect_gc_snapback_at_bar(prep, len(df) - 1, nifty_arr=_align_nifty(df, nifty_df), allow_developing=True, enforce_nifty=False)
        if sig is None: continue
        tkr = sym.replace(".NS", "").replace(".BO", "")
        finfo = fund_map.get(sym, {}) if isinstance(fund_map, dict) else {}
        if finfo.get("passed") is False: continue
        gap_pct = round(((float(prep[0][-1]) / float(prep[3][-2])) - 1.0) * 100.0, 2) if len(prep[3]) >= 2 and prep[3][-2] > 0 else 0.0
        sig.update({"ticker": tkr, "exchange": "BSE" if sym.endswith(".BO") else "NSE", "sector": DISPLAY_SECTORS.get(tkr, sector_map.get(sym, "OTHER")), "rs_rank": rs_ranks.get(sym, 50), "roe": round(float(finfo.get("roe", 0.0) or 0.0), 1), "box_end_date": str(df.index[-1])[:10], "gap_open_pct": gap_pct})
        setups.append(sig)
    setups.sort(key=lambda x: (0 if x["stage"] == "CONFIRMED" else 1, -x["signal_score"], -x["turnover_cr"]))
    study = _run_gc_backtest(raw_map, fund_map=fund_map)
    conf_n, dev_n = sum(1 for x in setups if x["stage"] == "CONFIRMED"), sum(1 for x in setups if x["stage"] == "DEVELOPING")
    payload = {"updated_ist": updated_ist, "session_mode": session_mode, "category": "Swing Trade", "subcategory": "Golden Cross Pullback", "summary": {"total": len(setups), "confirmed": conf_n, "developing": dev_n, "fresh_breakout": conf_n, "near_breakout": dev_n, "rejected": 0}, "study": study, "setups": setups}
    os.makedirs("public", exist_ok=True)
    with open(GOLDEN_CROSS_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
