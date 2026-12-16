import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

FLAT_BASE_PATH = os.path.join("public", "flat_base.json")
ROUND_TRIP_COST = 0.0045
MIN_BASE_DAYS = 25
MAX_BASE_DAYS = 65
MAX_DEPTH_PCT = 15.0
NEAR_TOP_PCT = 3.0
FRESH_BREAK_PCT = 3.0


def _volume_series(df: pd.DataFrame) -> tuple[str | None, np.ndarray]:
    col = next((c for c in ("volume", "Volume", "vol", "vol_ratio") if c in df.columns), None)
    vals = df[col].astype(float).values if col else np.ones(len(df), dtype=float)
    return col, vals


def find_latest_flat_base(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < 95:
        return None
    highs = df["high"].astype(float).values
    lows = df["low"].astype(float).values
    closes = df["close"].astype(float).values
    vcol, vols = _volume_series(df)

    n = len(df)
    last_close = float(closes[-1])
    if last_close < MIN_PRICE_INR:
        return None
    if vcol in ("volume", "Volume", "vol"):
        if float(np.mean(closes[-20:] * vols[-20:])) < MIN_TURNOVER_INR:
            return None

    sma50_now = float(np.mean(closes[-50:]))
    sma50_prev = float(np.mean(closes[-55:-5]))
    if last_close < sma50_now or sma50_now <= sma50_prev:
        return None

    avg_v20 = float(np.mean(vols[-21:-1])) if n > 21 else float(np.mean(vols[:-1]))
    vol_ratio = float(vols[-1] / avg_v20) if avg_v20 > 0 else 1.0

    best = None
    for win in range(MIN_BASE_DAYS, min(MAX_BASE_DAYS, n - 2) + 1):
        base_top = float(np.max(highs[n - 1 - win : n - 1]))
        base_floor = float(np.min(lows[n - 1 - win : n - 1]))
        if base_top <= 0 or base_floor <= 0:
            continue
        depth = base_top - base_floor
        depth_pct = (depth / base_top) * 100.0
        if depth_pct < 4.0 or depth_pct > MAX_DEPTH_PCT:
            continue

        gap_pct = ((last_close - base_top) / base_top) * 100.0
        if -NEAR_TOP_PCT <= gap_pct < 0.0:
            stage = "NEAR BREAKOUT"
            entry = round(base_top * 1.001, 2)
        elif 0.0 <= gap_pct <= FRESH_BREAK_PCT and vol_ratio >= 1.15:
            stage = "FRESH BREAKOUT"
            entry = round(last_close, 2)
        else:
            continue

        stop = round(base_floor * 0.995, 2)
        target = round(base_top + depth, 2)
        risk_pct = ((entry - stop) / entry) * 100.0
        reward_pct = ((target - entry) / entry) * 100.0
        if risk_pct <= 0.5 or reward_pct < 5.0:
            continue

        best = {
            "stage": stage,
            "box_days": int(win),
            "close": round(last_close, 2),
            "box_top": round(base_top, 2),
            "box_floor": round(base_floor, 2),
            "mid_stop": stop,
            "entry": entry,
            "target": target,
            "box_height_pct": round(depth_pct, 2),
            "gap_to_top_pct": round(gap_pct, 2),
            "risk_pct": round(risk_pct, 2),
            "reward_pct": round(reward_pct, 2),
            "rr_ratio": round(reward_pct / risk_pct, 2),
            "vol_ratio": round(vol_ratio, 2),
        }
    return best


def backtest_flat_base_history(processed: dict[str, pd.DataFrame], max_hold: int = 30) -> dict:
    rets = []
    for df in processed.values():
        if df is None or len(df) < 120:
            continue
        highs = df["high"].astype(float).values
        lows = df["low"].astype(float).values
        closes = df["close"].astype(float).values
        opens = df["open"].astype(float).values
        _, vols = _volume_series(df)
        last_sig = -999

        for i in range(60, len(df) - 2):
            if i - last_sig < max_hold:
                continue
            top = float(np.max(highs[i - 30 : i]))
            flr = float(np.min(lows[i - 30 : i]))
            if top <= 0 or flr <= 0:
                continue
            depth = top - flr
            depth_pct = (depth / top) * 100.0
            if depth_pct < 4.0 or depth_pct > MAX_DEPTH_PCT:
                continue
            avg_v = float(np.mean(vols[i - 20 : i]))
            if closes[i] > top and closes[i - 1] <= top and avg_v > 0 and vols[i] >= 1.2 * avg_v:
                entry = float(opens[i + 1])
                if entry <= 0 or (entry - closes[i]) / closes[i] > 0.025:
                    continue
                stop = flr * 0.995
                tgt = top + depth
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
                rets.append(raw_ret - ROUND_TRIP_COST)

    if not rets:
        return {"trades": 0, "win_rate": 0.0, "avg_return_pct": 0.0, "cost_pct": 0.45}
    arr = np.array(rets, dtype=float)
    return {
        "trades": int(len(arr)),
        "win_rate": round(float(np.mean(arr > 0) * 100.0), 1),
        "avg_return_pct": round(float(np.mean(arr) * 100.0), 2),
        "cost_pct": 0.45,
    }


def build_flat_base_report(
    processed: dict[str, pd.DataFrame],
    fundamentals: dict[str, dict],
    sector_map: dict[str, str],
    updated_ist: str,
    session_mode: str,
) -> dict:
    r63 = {
        s: float(d["ret63"].iloc[-1])
        for s, d in processed.items()
        if d is not None and not d.empty and "ret63" in d.columns
    }
    ranks = pd.Series(r63).rank(pct=True) * 100.0 if r63 else pd.Series(dtype=float)
    rows = []
    for sym, df in processed.items():
        fund = fundamentals.get(sym, {"pass": True, "roe": 0.0})
        if not fund.get("pass", True):
            continue
        setup = find_latest_flat_base(df)
        if setup:
            rows.append({
                "ticker": sym.replace(".NS", "").replace(".BO", ""),
                "exchange": "BSE" if sym.endswith(".BO") else "NSE",
                "sector": sector_map.get(sym, "OTHER"),
                "rs_rank": int(round(float(ranks.get(sym, 50.0)))),
                "roe": round(float(fund.get("roe", 0.0)), 1),
                **setup,
            })

    rows.sort(key=lambda r: (0 if r["stage"] == "NEAR BREAKOUT" else 1, abs(r["gap_to_top_pct"]), -r["rs_rank"]))
    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Chart Patterns",
        "subcategory": "Flat Base",
        "summary": {
            "total": len(rows),
            "near_breakout": sum(1 for r in rows if r["stage"] == "NEAR BREAKOUT"),
            "fresh_breakout": sum(1 for r in rows if r["stage"] == "FRESH BREAKOUT"),
        },
        "study": backtest_flat_base_history(processed),
        "setups": rows,
    }
    os.makedirs("public", exist_ok=True)
    with open(FLAT_BASE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
