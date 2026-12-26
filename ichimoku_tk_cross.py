import json, os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR
from ichimoku_kumo_breakout import _prep_ichimoku, _align_nifty, DISPLAY_SECTORS, ROUND_TRIP_COST

TK_CROSS_PATH = os.path.join("public", "ichimoku_tk_cross.json")

def _detect_tk_cross_at_bar(prep, t: int, nifty_arr=None, allow_developing: bool = False, enforce_nifty: bool = True) -> dict | None:
    o, h, l, c, v, tenkan, kijun, span_a, span_b, fut_a, fut_b, ema20, ema50, ema200, high252, atr14, v20 = prep
    if t < 205 or np.isnan(span_a[t]) or np.isnan(span_b[t]) or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0:
        return None

    px = float(c[t])
    atr_v = float(atr14[t])
    if px < MIN_PRICE_INR or (px * float(v20[t])) < MIN_TURNOVER_INR or (atr_v / px) > 0.036:
        return None

    if enforce_nifty and nifty_arr is not None:
        nc, nsma50 = nifty_arr
        if t < len(nc) and np.isfinite(nc[t]) and np.isfinite(nsma50[t]):
            if nc[t] < nsma50[t] * 0.99:
                return None

    r63 = (px / float(c[t - 63])) - 1.0 if c[t - 63] > 0 else 0.0
    if r63 < 0.14:
        return None

    ktop = float(max(span_a[t], span_b[t]))
    kbot = float(min(span_a[t], span_b[t]))
    k_thick_pct = ((ktop - kbot) / max(px, 1e-6)) * 100.0
    tk, kj = float(tenkan[t]), float(kijun[t])
    tk_prev, kj_prev = float(tenkan[t - 1]), float(kijun[t - 1])
    fa, fb = float(fut_a[t]), float(fut_b[t])

    # Strong Buy Zone: Price and TK lines strictly ABOVE the Kumo Cloud
    above_cloud = (px > ktop) and (min(tk, kj) > ktop) and (((px - ktop) / max(ktop, 1e-6)) <= 0.12)
    align_ok = (fa > fb) and (px > float(c[t - 26])) and (px > float(ema50[t])) and (px > float(ema200[t]))
    if not (above_cloud and align_ok):
        return None

    vol_ratio = float(v[t]) / max(float(v20[t]), 1.0)
    rng = max(float(h[t]) - float(l[t]), 1e-6)
    close_pos = (px - float(l[t])) / rng

    fresh_cross = (tk > kj) and (tk_prev <= kj_prev * 1.0005)
    pre_cross_coil = (tk <= kj) and (((kj - tk) / max(kj, 1e-6)) <= 0.0045) and (tk >= tk_prev) and (px > kj)

    if fresh_cross and vol_ratio >= 1.25 and close_pos >= 0.55:
        stage = "CONFIRMED"
        entry = round(px, 2)
    elif allow_developing and pre_cross_coil and close_pos >= 0.50:
        stage = "DEVELOPING"
        entry = round(max(px, float(h[t]) * 1.001), 2)
    else:
        return None

    raw_stop = min(kj - 0.35 * atr_v, entry - 1.80 * atr_v)
    stop = round(float(np.clip(raw_stop, entry * 0.935, entry * 0.968)), 2)
    risk = entry - stop
    if risk <= 0:
        return None
    risk_pct = round((risk / entry) * 100.0, 2)
    target = round(entry + 2.35 * risk, 2)
    reward_pct = round(((target - entry) / entry) * 100.0, 2)
    rr_ratio = round((reward_pct - ROUND_TRIP_COST * 100.0) / max(risk_pct + ROUND_TRIP_COST * 100.0, 0.1), 2)
    if rr_ratio < 1.65:
        return None

    score = 58.0
    score += min(16.0, max(0.0, (vol_ratio - 1.0) * 14.0))
    score += min(14.0, max(0.0, r63 * 45.0))
    score += min(8.0, ((fa - fb) / max(px, 1e-6)) * 350.0)
    score += 4.0 if stage == "CONFIRMED" else 0.0
    sig_score = int(round(min(98.0, score)))
    if sig_score < 68:
        return None

    tk_spread_pct = round(((tk - kj) / max(kj, 1e-6)) * 100.0, 2)
    present = [
        f"Bullish TK Cross Above Cloud: Tenkan Rs.{tk:,.2f} vs Kijun Rs.{kj:,.2f} ({tk_spread_pct:+.2f}%)",
        f"Strong Buy Location: Crossover & Close strictly above Kumo Top Rs.{ktop:,.2f}",
        f"Future Kumo Bullish: Span A ({fa:,.2f}) > Span B ({fb:,.2f}) | Chikou clear",
        f"Stage-2 Momentum Leader: 63D Return +{r63*100:.1f}% above EMA-50 & EMA-200",
    ]
    missing = (
        ["All Bullish TK Cross Strong Buy triggers confirmed"]
        if stage == "CONFIRMED"
        else [f"Awaiting Tenkan (9) cross above Kijun (26) Rs.{kj:,.2f} on >=1.25x volume"]
    )

    return {
        "pattern": "Bullish TK Cross (Strong Buy)",
        "stage": stage,
        "signal_score": sig_score,
        "quality_score": sig_score,
        "tier": "HIGH" if sig_score >= 80 else "MODERATE",
        "kumo_top": round(ktop, 2),
        "kumo_bottom": round(kbot, 2),
        "kumo_thick_pct": round(k_thick_pct, 2),
        "tenkan": round(tk, 2),
        "kijun": round(kj, 2),
        "tk_spread_pct": tk_spread_pct,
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
        "invalidation": f"Daily close below Kijun/ATR stop Rs.{stop:,.2f} (-{risk_pct:.1f}%) invalidates TK cross.",
    }

def _run_tk_backtest(raw_map: dict[str, pd.DataFrame]) -> dict:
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
            sig = _detect_tk_cross_at_bar(prep, t, nifty_arr=n_arr, allow_developing=False, enforce_nifty=True)
            if sig is None:
                t += 1
                continue
            entry_open = float(o[t + 1])
            if not np.isfinite(entry_open) or entry_open <= 0 or entry_open > sig["entry"] * 1.022 or entry_open <= sig["mid_stop"]:
                t += 1
                continue
            stop = sig["mid_stop"]
            target = sig["target"]
            part_px = entry_open * 1.042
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

def build_tk_cross_report(raw_map: dict[str, pd.DataFrame], fund_map: dict, sector_map: dict, updated_ist: str, session_mode: str) -> dict:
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
        sig = _detect_tk_cross_at_bar(prep, len(df) - 1, nifty_arr=_align_nifty(df, nifty_df), allow_developing=True, enforce_nifty=False)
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
    study = _run_tk_backtest(raw_map)
    conf_n = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    dev_n = sum(1 for x in setups if x["stage"] == "DEVELOPING")

    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Ichimoku Cloud",
        "subcategory": "Bullish TK Cross (Strong Buy)",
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
    with open(TK_CROSS_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
