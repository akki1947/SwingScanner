import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

DARVAS_PATH = os.path.join("public", "darvas_box.json")
ROUND_TRIP_COST = 0.0045
MIN_BOX_DAYS = 15
MAX_BOX_DAYS = 65
CONFIRM_BARS = 3
NEAR_TOP_PCT = 3.5
FRESH_BREAK_PCT = 3.0


def find_latest_darvas_box(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < 90:
        return None

    highs = df["high"].astype(float).values
    lows = df["low"].astype(float).values
    closes = df["close"].astype(float).values
    vcol = next((c for c in ("volume", "Volume", "vol", "vol_ratio") if c in df.columns), None); vols = df[vcol].astype(float).values if vcol else np.ones(len(df), dtype=float)

    n = len(df)
    last_close = closes[-1]
    if last_close < MIN_PRICE_INR:
        return None

    avg_turnover_20 = float(np.mean(closes[-20:] * vols[-20:]))
    if vcol in ('volume', 'Volume', 'vol') and avg_turnover_20 < MIN_TURNOVER_INR:
        return None

    sma50_now = float(np.mean(closes[-50:]))
    sma50_prev = float(np.mean(closes[-55:-5]))
    if last_close < sma50_now or sma50_now <= sma50_prev:
        return None

    win_start = max(20, n - MAX_BOX_DAYS - 1)
    win_end = n - CONFIRM_BARS - 1
    if win_end <= win_start:
        return None

    top_idx = None
    top_val = -1.0
    for i in range(win_start, win_end):
        cand = highs[i]
        if cand <= top_val:
            continue
        post_highs = highs[i + 1 : n - 1]
        if len(post_highs) >= CONFIRM_BARS and float(np.max(post_highs)) <= cand * 1.002:
            top_val = cand
            top_idx = i

    if top_idx is None:
        return None

    box_len = (n - 1) - top_idx
    if box_len < MIN_BOX_DAYS:
        return None

    floor_slice = lows[top_idx : n - 1]
    floor_rel = int(np.argmin(floor_slice))
    floor_idx = top_idx + floor_rel
    if (n - 1) - floor_idx < CONFIRM_BARS:
        return None

    floor_val = float(floor_slice[floor_rel])
    box_height = top_val - floor_val
    if floor_val <= 0 or box_height <= 0:
        return None

    box_height_pct = (box_height / floor_val) * 100.0
    if box_height_pct < 6.0 or box_height_pct > 24.0:
        return None

    prior_closes = closes[top_idx : n - 1]
    if float(np.min(prior_closes)) < floor_val * 0.995:
        return None
    if float(np.max(prior_closes)) > top_val * 1.005:
        return None

    gap_to_top_pct = ((last_close - top_val) / top_val) * 100.0
    avg_vol_20 = float(np.mean(vols[-21:-1])) if n > 21 else float(np.mean(vols[:-1]))
    vol_ratio = float(vols[-1] / avg_vol_20) if avg_vol_20 > 0 else 1.0

    if -NEAR_TOP_PCT <= gap_to_top_pct < 0.0:
        stage = "NEAR BREAKOUT"
        entry = round(top_val * 1.001, 2)
    elif 0.0 <= gap_to_top_pct <= FRESH_BREAK_PCT and vol_ratio >= 1.15:
        stage = "FRESH BREAKOUT"
        entry = round(last_close, 2)
    else:
        return None

    mid_stop = round(floor_val + 0.50 * box_height, 2)
    target = round(top_val + box_height, 2)
    risk_pct = ((entry - mid_stop) / entry) * 100.0
    reward_pct = ((target - entry) / entry) * 100.0
    if risk_pct <= 0.5 or reward_pct < 6.0:
        return None

    return {
        "stage": stage,
        "box_days": int(box_len),
        "close": round(float(last_close), 2),
        "box_top": round(float(top_val), 2),
        "box_floor": round(float(floor_val), 2),
        "mid_stop": mid_stop,
        "entry": entry,
        "target": target,
        "box_height_pct": round(float(box_height_pct), 2),
        "gap_to_top_pct": round(float(gap_to_top_pct), 2),
        "risk_pct": round(float(risk_pct), 2),
        "reward_pct": round(float(reward_pct), 2),
        "rr_ratio": round(float(reward_pct / risk_pct), 2),
        "vol_ratio": round(float(vol_ratio), 2),
        "box_start_date": str(df.index[top_idx])[:10],
        "box_end_date": str(df.index[-1])[:10],
    }


def backtest_darvas_history(processed: dict[str, pd.DataFrame], max_hold: int = 25) -> dict:
    returns = []
    for df in processed.values():
        if df is None or len(df) < 120:
            continue
        highs = df["high"].astype(float).values
        lows = df["low"].astype(float).values
        closes = df["close"].astype(float).values
        opens = df["open"].astype(float).values
        vcol = next((c for c in ("volume", "Volume", "vol", "vol_ratio") if c in df.columns), None); vols = df[vcol].astype(float).values if vcol else np.ones(len(df), dtype=float)
        last_sig = -999

        for i in range(60, len(df) - 2):
            if i - last_sig < max_hold:
                continue
            top_val = float(np.max(highs[i - 25 : i - 2]))
            floor_val = float(np.min(lows[i - 25 : i - 2]))
            height = top_val - floor_val
            if floor_val <= 0 or height <= 0:
                continue
            h_pct = (height / floor_val) * 100.0
            if h_pct < 6.0 or h_pct > 24.0:
                continue
            avg_v = float(np.mean(vols[i - 20 : i]))
            if closes[i] > top_val and closes[i - 1] <= top_val and avg_v > 0 and vols[i] >= 1.2 * avg_v:
                entry = opens[i + 1]
                if entry <= 0 or (entry - closes[i]) / closes[i] > 0.025:
                    continue
                stop = floor_val + 0.50 * height
                tgt = top_val + height
                last_sig = i
                end_j = min(i + 1 + max_hold, len(df) - 1)
                raw_ret = (closes[end_j] - entry) / entry
                for j in range(i + 1, end_j + 1):
                    if lows[j] <= stop:
                        raw_ret = (stop - entry) / entry
                        break
                    if highs[j] >= tgt:
                        raw_ret = (tgt - entry) / entry
                        break
                returns.append(raw_ret - ROUND_TRIP_COST)

    if not returns:
        return {"trades": 0, "win_rate": 0.0, "avg_return_pct": 0.0, "cost_pct": 0.45}
    arr = np.array(returns, dtype=float)
    return {
        "trades": int(len(arr)),
        "win_rate": round(float(np.mean(arr > 0) * 100.0), 1),
        "avg_return_pct": round(float(np.mean(arr) * 100.0), 2),
        "cost_pct": 0.45,
    }


def build_darvas_report(
    processed: dict[str, pd.DataFrame],
    fundamentals: dict[str, dict],
    sector_map: dict[str, str],
    updated_ist: str,
    session_mode: str,
) -> dict:
    rows = []
    ret63_map = {}
    for sym, df in processed.items():
        if df is not None and not df.empty and "ret63" in df.columns:
            ret63_map[sym] = float(df["ret63"].iloc[-1])
    rank_series = pd.Series(ret63_map).rank(pct=True) * 100.0 if ret63_map else pd.Series(dtype=float)

    for sym, df in processed.items():
        fund = fundamentals.get(sym, {"pass": True, "roe": 0.0, "mcap_cr": 0.0})
        if not fund.get("pass", True):
            continue
        setup = find_latest_darvas_box(df)
        if not setup:
            continue
        clean = sym.replace(".NS", "").replace(".BO", "")
        exchange = "BSE" if sym.endswith(".BO") else "NSE"
        rs_rank = int(round(float(rank_series.get(sym, 50.0))))
        rows.append({
            "ticker": clean,
            "exchange": exchange,
            "sector": sector_map.get(sym, "OTHER"),
            "rs_rank": rs_rank,
            "roe": round(float(fund.get("roe", 0.0)), 1),
            **setup,
        })

    rows.sort(key=lambda r: (0 if r["stage"] == "NEAR BREAKOUT" else 1, abs(r["gap_to_top_pct"]), -r["rs_rank"]))
    near_list = [r for r in rows if r["stage"] == "NEAR BREAKOUT"]
    fresh_list = [r for r in rows if r["stage"] == "FRESH BREAKOUT"]
    study = backtest_darvas_history(processed)

    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Chart Patterns",
        "subcategory": "Darvas Box",
        "summary": {
            "total": len(rows),
            "near_breakout": len(near_list),
            "fresh_breakout": len(fresh_list),
        },
        "study": study,
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(DARVAS_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
