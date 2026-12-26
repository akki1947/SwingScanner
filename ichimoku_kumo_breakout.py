import json, os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

KUMO_PATH = os.path.join("public", "ichimoku_kumo_breakout.json")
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

def _align_nifty(df: pd.DataFrame, nifty_df: pd.DataFrame | None):
    if nifty_df is None or "Close" not in nifty_df.columns:
        return None, None
    nc = pd.to_numeric(nifty_df["Close"], errors="coerce").dropna()
    if len(nc) < 65:
        return None, None
    nc = nc.copy()
    nc.index = pd.to_datetime(nc.index).tz_localize(None).normalize()
    nc = nc[~nc.index.duplicated(keep="last")]
    idx = pd.to_datetime(df.index).tz_localize(None).normalize()
    aligned = nc.reindex(idx).ffill()
    n_sma50 = aligned.rolling(50).mean()
    return aligned.to_numpy(dtype=float), n_sma50.to_numpy(dtype=float)

def _prep_ichimoku(df: pd.DataFrame):
    o, h, l, c = _col(df, ("open", "Open")), _col(df, ("high", "High")), _col(df, ("low", "Low")), _col(df, ("close", "Close"))
    if o is None or h is None or l is None or c is None or len(c) < 220:
        return None
    vcol = next((k for k in ("volume", "Volume", "vol") if k in df.columns), None)
    v = df[vcol].astype(float).values if vcol else np.ones(len(c), dtype=float)

    hs, ls, cs = pd.Series(h), pd.Series(l), pd.Series(c)
    tenkan = ((hs.rolling(9).max() + ls.rolling(9).min()) * 0.5).values
    kijun = ((hs.rolling(26).max() + ls.rolling(26).min()) * 0.5).values
    fut_a = (tenkan + kijun) * 0.5
    fut_b = ((hs.rolling(52).max() + ls.rolling(52).min()) * 0.5).values
    span_a = pd.Series(fut_a).shift(26).values
    span_b = pd.Series(fut_b).shift(26).values

    ema20 = cs.ewm(span=20, adjust=False).mean().values
    ema50 = cs.ewm(span=50, adjust=False).mean().values
    ema200 = cs.ewm(span=200, adjust=False).mean().values
    high252 = hs.shift(1).rolling(252, min_periods=180).max().values
    prev_c = np.roll(c, 1); prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev_c), np.abs(l - prev_c)))
    atr14 = pd.Series(tr).rolling(14).mean().values
    v20 = pd.Series(v).shift(1).rolling(20).mean().values
    return o, h, l, c, v, tenkan, kijun, span_a, span_b, fut_a, fut_b, ema20, ema50, ema200, high252, atr14, v20

def _detect_kumo_at_bar(prep, t: int, nifty_arr=None, allow_developing: bool = False, enforce_nifty: bool = True) -> dict | None:
    o, h, l, c, v, tenkan, kijun, span_a, span_b, fut_a, fut_b, ema20, ema50, ema200, high252, atr14, v20 = prep
    if t < 205 or np.isnan(span_a[t]) or np.isnan(span_b[t]) or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0:
        return None

    px = float(c[t])
    atr_v = float(atr14[t])
    if px < MIN_PRICE_INR or (px * float(v20[t])) < MIN_TURNOVER_INR or (atr_v / px) > 0.032:
        return None

    if enforce_nifty and nifty_arr is not None:
        nc, nsma50 = nifty_arr
        if t < len(nc) and np.isfinite(nc[t]) and np.isfinite(nsma50[t]):
            if nc[t] < nsma50[t] * 0.995:
                return None

    r63 = (px / float(c[t - 63])) - 1.0 if c[t - 63] > 0 else 0.0
    if r63 < 0.20:
        return None

    if not np.isnan(high252[t]) and high252[t] > 0 and px < float(high252[t]) * 0.90:
        return None

    k_top = float(max(span_a[t], span_b[t]))
    k_bot = float(min(span_a[t], span_b[t]))
    k_thick_pct = ((k_top - k_bot) / max(px, 1e-6)) * 100.0
    tk, kj, fa, fb = float(tenkan[t]), float(kijun[t]), float(fut_a[t]), float(fut_b[t])

    # Stage-2 Kumo Leadership: price & cloud established above EMA50/200, bullish Future Kumo, Chikou clear
    if not (fa > fb and tk > kj and px > k_top and px > float(ema20[t]) and px > float(ema50[t]) and px > float(ema200[t]) and px > float(c[t - 26])):
        return None

    # Sustained Kumo Breakout Hold (above Kumo Top for 4-15 bars, pulling back to Kijun/Kumo support on dry volume)
    above_cloud_run = all(float(c[t - m]) > float(max(span_a[t - m], span_b[t - m])) for m in range(1, 7))
    if not above_cloud_run:
        return None

    vol_ratio = float(v[t]) / max(float(v20[t]), 1.0)
    rng = max(float(h[t]) - float(l[t]), 1e-6)
    close_pos = (px - float(l[t])) / rng

    touched_kj = float(l[t]) <= max(kj, k_top) * 1.008 and px >= max(kj, k_top) * 0.998
    green_bounce = px > float(o[t]) and close_pos >= 0.60 and vol_ratio <= 0.75

    if touched_kj and green_bounce:
        stage = "CONFIRMED"
        entry = round(px, 2)
    elif allow_developing and (px <= max(kj, k_top) * 1.022) and vol_ratio <= 0.82:
        stage = "DEVELOPING"
        entry = round(max(px, tk), 2)
    else:
        return None

    raw_stop = min(k_bot - 0.25 * atr_v, entry - 1.75 * atr_v)
    stop = round(float(np.clip(raw_stop, entry * 0.935, entry * 0.968)), 2)
    risk = entry - stop
    if risk <= 0:
        return None
    risk_pct = round((risk / entry) * 100.0, 2)
    target = round(entry + 2.15 * risk, 2)
    reward_pct = round(((target - entry) / entry) * 100.0, 2)
    rr_ratio = round((reward_pct - ROUND_TRIP_COST * 100.0) / max(risk_pct + ROUND_TRIP_COST * 100.0, 0.1), 2)
    if rr_ratio < 1.65:
        return None

    score = 58.0
    score += min(16.0, max(0.0, r63 * 45.0))
    score += min(12.0, max(0.0, (1.0 - vol_ratio) * 28.0))
    score += min(8.0, ((fa - fb) / max(px, 1e-6)) * 350.0)
    score += 4.0 if stage == "CONFIRMED" else 0.0
    sig_score = int(round(min(98.0, score)))
    if sig_score < 68:
        return None

    present = [
        f"Above Kumo Cloud: Top Rs.{k_top:,.2f} (Base Rs.{k_bot:,.2f}, thickness {k_thick_pct:.1f}%)",
        f"Kijun-sen Support ({kj:,.2f}) defended with dry-up volume ({vol_ratio:.2f}x 20D avg)",
        f"Future Kumo Bullish: Span A ({fa:,.2f}) > Span B ({fb:,.2f})",
        f"Stage-2 Leader: 63D Return +{r63*100:.1f}% within 10% of 52W High (Tenkan > Kijun)",
    ]
    missing = (
        ["All Bullish Kumo Breakout & Kijun Support triggers confirmed"]
        if stage == "CONFIRMED"
        else [f"Awaiting bullish green bounce candle above Tenkan Rs.{tk:,.2f}"]
    )

    return {
        "pattern": "Bullish Kumo Breakout",
        "stage": stage,
        "signal_score": sig_score,
        "quality_score": sig_score,
        "tier": "HIGH" if sig_score >= 80 else "MODERATE",
        "kumo_top": round(k_top, 2),
        "kumo_bottom": round(k_bot, 2),
        "kumo_thick_pct": round(k_thick_pct, 2),
        "tenkan": round(tk, 2),
        "kijun": round(kj, 2),
        "future_span_a": round(fa, 2),
        "future_span_b": round(fb, 2),
        "vol_ratio": round(vol_ratio, 2),
        "close": round(px, 2),
        "entry": entry,
        "mid_stop": stop,
        "target": target,
        "risk_pct": risk_pct,
        "reward_pct": reward_pct,
        "rr_ratio": rr_ratio,
        "present_confirmations": present,
        "missing_confirmations": missing,
        "invalidation": f"Daily close below Kumo Base stop Rs.{stop:,.2f} (-{risk_pct:.1f}%) invalidates Kumo trend.",
    }

def _run_kumo_backtest(raw_map: dict[str, pd.DataFrame]) -> dict:
    trades = []
    nifty_df = raw_map.get("^NSEI")
    for sym, df in raw_map.items():
        if sym.startswith("^") or df is None or len(df) < 220:
            continue
        prep = _prep_ichimoku(df)
        if prep is None:
            continue
        o, h, l, c = prep[0], prep[1], prep[2], prep[3]
        n_arr = _align_nifty(df, nifty_df)
        n = len(c)
        t = max(205, n - 504)
        while t < n - 15:
            sig = _detect_kumo_at_bar(prep, t, nifty_arr=n_arr, allow_developing=False, enforce_nifty=True)
            if sig is None:
                t += 1
                continue
            entry_open = float(o[t + 1])
            if not np.isfinite(entry_open) or entry_open <= 0 or entry_open > sig["entry"] * 1.022 or entry_open <= sig["mid_stop"]:
                t += 1
                continue
            stop = sig["mid_stop"]
            target = sig["target"]
            part_px = entry_open * 1.038
            booked_half = False
            cur_stop = stop
            exit_px = float(c[min(n - 1, t + 20)])
            for j in range(t + 1, min(n, t + 21)):
                if float(l[j]) <= cur_stop:
                    exit_px = min(float(o[j]), cur_stop)
                    break
                if not booked_half and float(h[j]) >= part_px:
                    booked_half = True
                    cur_stop = max(cur_stop, entry_open * 1.006)
                if float(h[j]) >= target:
                    exit_px = max(float(o[j]), target) if float(o[j]) >= target else target
                    break
            if booked_half:
                gross = 0.5 * ((part_px - entry_open) / entry_open) + 0.5 * ((exit_px - entry_open) / entry_open)
            else:
                gross = (exit_px - entry_open) / entry_open
            trades.append((gross - ROUND_TRIP_COST) * 100.0)
            t += 12

    if not trades:
        return {"trades": 0, "win_rate": 0.0, "avg_net_pct": 0.0, "profit_factor": 0.0}
    arr = np.array(trades, dtype=float)
    wins = arr[arr > 0]
    losses = arr[arr <= 0]
    gp = float(np.sum(wins)) if len(wins) else 0.0
    gl = abs(float(np.sum(losses))) if len(losses) else 1e-6
    return {
        "trades": int(len(arr)),
"win_rate": round(float(np.mean(arr > 0) * 100.0), 1),
"avg_net_pct": round(float(np.mean(arr)), 2),
"profit_factor": round(gp / max(gl, 1e-6), 2),
}
def build_kumo_breakout_report(raw_map: dict[str, pd.DataFrame], fund_map: dict, sector_map: dict, updated_ist: str, session_mode: str) -> dict:
    ret63 = {}
    for sym, df in raw_map.items():
        if sym.startswith("^") or df is None or "Close" not in df.columns:
            continue
        c = pd.to_numeric(df["Close"], errors="coerce").dropna().values
        if len(c) >= 65 and c[-64] > 0:
            ret63[sym] = (c[-1] / c[-64]) - 1.0
    sorted_syms = sorted(ret63.keys(), key=lambda k: ret63[k])
    rs_ranks = {s: int(round(((i + 1) / max(len(sorted_syms), 1)) * 100)) for i, s in enumerate(sorted_syms)}

    nifty_df = raw_map.get("^NSEI")
    setups = []
    for sym, df in raw_map.items():
        if sym.startswith("^") or df is None or len(df) < 220:
            continue
        prep = _prep_ichimoku(df)
        if prep is None:
            continue
        sig = _detect_kumo_at_bar(prep, len(df) - 1, nifty_arr=_align_nifty(df, nifty_df), allow_developing=True, enforce_nifty=False)
        if sig is None:
            continue
        tkr = sym.replace(".NS", "").replace(".BO", "")
        finfo = fund_map.get(sym, {}) if isinstance(fund_map, dict) else {}
        if finfo.get("passed") is False:
            continue
        bar_date = str(df.index[-1])[:10]
        gap_pct = round(((float(prep[0][-1]) / float(prep[3][-2])) - 1.0) * 100.0, 2) if len(prep[3]) >= 2 and prep[3][-2] > 0 else 0.0
        sig.update({
            "ticker": tkr,
            "exchange": "BSE" if sym.endswith(".BO") else "NSE",
            "sector": DISPLAY_SECTORS.get(tkr, sector_map.get(sym, "OTHER")),
            "rs_rank": rs_ranks.get(sym, 50),
            "roe": round(float(finfo.get("roe", 0.0) or 0.0), 1),
            "box_end_date": bar_date,
            "gap_open_pct": gap_pct,
        })
        setups.append(sig)

    setups.sort(key=lambda x: (0 if x["stage"] == "CONFIRMED" else 1, -x["signal_score"], -x["rs_rank"]))
    study = _run_kumo_backtest(raw_map)
    conf_n = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    dev_n = sum(1 for x in setups if x["stage"] == "DEVELOPING")

    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Ichimoku Cloud",
        "subcategory": "Bullish Kumo Cloud Breakout",
        "summary": {
            "total": len(setups),
            "confirmed": conf_n,
            "developing": dev_n,
            "fresh_breakout": conf_n,
            "near_breakout": dev_n,
            "rejected": 0,
        },
        "study": study,
        "setups": setups,
    }
    os.makedirs("public", exist_ok=True)
    with open(KUMO_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
