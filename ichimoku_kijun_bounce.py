import json, os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR
from ichimoku_kumo_breakout import _prep_ichimoku, _align_nifty, DISPLAY_SECTORS, ROUND_TRIP_COST

KIJUN_BOUNCE_PATH = os.path.join("public", "ichimoku_kijun_bounce.json")

def _detect_kijun_bounce_at_bar(prep, t: int, nifty_arr=None, allow_developing: bool = False, enforce_nifty: bool = True) -> dict | None:
    o, h, l, c, v, tenkan, kijun, span_a, span_b, fut_a, fut_b, ema20, ema50, ema200, high252, atr14, v20 = prep
    if t < 205 or np.isnan(span_a[t]) or np.isnan(span_b[t]) or np.isnan(atr14[t]) or atr14[t] <= 0 or np.isnan(v20[t]) or v20[t] <= 0:
        return None

    px = float(c[t])
    atr_v = float(atr14[t])
    if px < MIN_PRICE_INR or (px * float(v20[t])) < MIN_TURNOVER_INR or (atr_v / px) > 0.033:
        return None

    if enforce_nifty and nifty_arr is not None:
        nc, nsma50 = nifty_arr
        if t < len(nc) and np.isfinite(nc[t]) and np.isfinite(nsma50[t]):
            if nc[t] < nsma50[t] * 0.995:
                return None

    r63 = (px / float(c[t - 63])) - 1.0 if c[t - 63] > 0 else 0.0
    if r63 < 0.22:
        return None

    if not np.isnan(high252[t]) and high252[t] > 0 and px < float(high252[t]) * 0.92:
        return None

    ktop = float(max(span_a[t], span_b[t]))
    kbot = float(min(span_a[t], span_b[t]))
    k_thick_pct = ((ktop - kbot) / max(px, 1e-6)) * 100.0
    tk, kj, fa, fb = float(tenkan[t]), float(kijun[t]), float(fut_a[t]), float(fut_b[t])
    kj_rising = kj > float(kijun[t - 5])

    if not (px > ktop and kj > ktop and kj_rising and tk > kj and fa > fb and px > float(c[t - 26]) and px > float(ema50[t]) and px > float(ema200[t])):
        return None

    vol_r = float(v[t]) / max(float(v20[t]), 1.0)
    prev_vol_r = float(v[t - 1]) / max(float(v20[t]), 1.0)
    rng = max(float(h[t]) - float(l[t]), 1e-6)
    close_pos = (px - float(l[t])) / rng

    touched_kj = (float(l[t]) <= kj * 1.005 or float(l[t - 1]) <= float(kijun[t - 1]) * 1.005) and float(l[t]) >= kbot
    bounced = (px > float(o[t])) and (px > kj) and (px >= tk) and (close_pos >= 0.62) and (min(vol_r, prev_vol_r) <= 0.68)
    near_kj = (kj * 0.994 <= px <= kj * 1.015) and (min(vol_r, prev_vol_r) <= 0.76)

    if touched_kj and bounced:
        stage = "CONFIRMED"
        entry = round(px, 2)
    elif allow_developing and near_kj:
        stage = "DEVELOPING"
        entry = round(max(px, tk * 1.001), 2)
    else:
        return None

    raw_stop = min(kj - 0.40 * atr_v, entry - 1.80 * atr_v)
    stop = round(float(np.clip(raw_stop, entry * 0.952, entry * 0.972)), 2)
    risk = entry - stop
    if risk <= 0:
        return None
    risk_pct = round((risk / entry) * 100.0, 2)
    target = round(entry + 2.40 * risk, 2)
    reward_pct = round(((target - entry) / entry) * 100.0, 2)
    rr_ratio = round((reward_pct - ROUND_TRIP_COST * 100.0) / max(risk_pct + ROUND_TRIP_COST * 100.0, 0.1), 2)
    if rr_ratio < 1.75:
        return None

    kj_dist_pct = round(((px - kj) / max(kj, 1e-6)) * 100.0, 2)
    score = 58.0
    score += min(16.0, max(0.0, r63 * 45.0))
    score += min(12.0, max(0.0, (1.0 - min(vol_r, prev_vol_r)) * 28.0))
    score += min(8.0, ((fa - fb) / max(px, 1e-6)) * 350.0)
    score += 4.0 if stage == "CONFIRMED" else 0.0
    sig_score = int(round(min(98.0, score)))
    if sig_score < 68:
        return None

    present = [
        f"Kijun-sen (26) Support Defense: Rs.{kj:,.2f} (Close {kj_dist_pct:+.2f}% above rising Kijun)",
        f"Tenkan-sen (9) Reclaim: Close Rs.{px:,.2f} >= Tenkan Rs.{tk:,.2f} above Kumo Top Rs.{ktop:,.2f}",
        f"Volume Dry-Up on Pullback: {min(vol_r, prev_vol_r):.2f}x 20D avg | Future Kumo Bullish",
        f"Stage-2 Leader: 63D Return +{r63*100:.1f}% within 8% of 52W High (Tenkan > Kijun)",
    ]
    missing = (
        ["All Kijun-sen Support Bounce triggers confirmed"]
        if stage == "CONFIRMED"
        else [f"Awaiting bullish green bounce candle closing above Tenkan Rs.{tk:,.2f}"]
    )

    return {
        "pattern": "Kijun-sen Bounce",
        "stage": stage,
        "signal_score": sig_score,
        "quality_score": sig_score,
        "tier": "HIGH" if sig_score >= 80 else "MODERATE",
        "kumo_top": round(ktop, 2),
        "kumo_bottom": round(kbot, 2),
        "kumo_thick_pct": round(k_thick_pct, 2),
        "tenkan": round(tk, 2),
        "kijun": round(kj, 2),
        "kj_dist_pct": kj_dist_pct,
        "future_span_a": round(fa, 2),
        "future_span_b": round(fb, 2),
        "vol_ratio": round(vol_r, 2),
        "close": round(px, 2),
        "entry": entry,
        "mid_stop": stop,
        "target": target,
        "risk_pct": risk_pct,
        "reward_pct": reward_pct,
        "rr_ratio": rr_ratio,
        "present_confirmations": present,
        "missing_confirmations": missing,
        "invalidation": f"Daily close below Kijun/ATR stop Rs.{stop:,.2f} (-{risk_pct:.1f}%) invalidates bounce.",
    }

def _run_kijun_backtest(raw_map: dict[str, pd.DataFrame]) -> dict:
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
            sig = _detect_kijun_bounce_at_bar(prep, t, nifty_arr=n_arr, allow_developing=False, enforce_nifty=True)
            if sig is None:
                t += 1
                continue
            entry_open = float(o[t + 1])
            if not np.isfinite(entry_open) or entry_open <= 0 or entry_open > sig["entry"] * 1.022 or entry_open <= sig["mid_stop"]:
                t += 1
                continue
            stop = sig["mid_stop"]
            target = sig["target"]
            part_px = entry_open * 1.050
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

def build_kijun_bounce_report(raw_map: dict[str, pd.DataFrame], fund_map: dict, sector_map: dict, updated_ist: str, session_mode: str) -> dict:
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
        sig = _detect_kijun_bounce_at_bar(prep, len(df) - 1, nifty_arr=_align_nifty(df, nifty_df), allow_developing=True, enforce_nifty=False)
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
    study = _run_kijun_backtest(raw_map)
    conf_n = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    dev_n = sum(1 for x in setups if x["stage"] == "DEVELOPING")

    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Ichimoku Cloud",
        "subcategory": "Kijun-sen Bounce",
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
    with open(KIJUN_BOUNCE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
