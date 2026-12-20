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
MIN_SPAN_DAYS = 25
CEIL_TOL_PCT = 3.5
MIN_DEPTH_PCT = 5.0
MAX_DEPTH_PCT = 40.0


def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return pd.to_numeric(df[name], errors="coerce").to_numpy(dtype=float)
    return None


def _find_swing_highs(highs: np.ndarray, order: int = 3) -> list[int]:
    n = len(highs)
    idxs = []
    for i in range(order, n - order):
        val = highs[i]
        if not np.isfinite(val):
            continue
        left = highs[i - order : i]
        right = highs[i + 1 : i + order + 1]
        if val >= np.nanmax(left) and val >= np.nanmax(right):
            if not idxs or (i - idxs[-1]) >= 6:
                idxs.append(i)
    return idxs


def _detect_multiple_top(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < LOOKBACK_DAYS + 20:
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
    win_v = vols[-LOOKBACK_DAYS:]
    win_dates = df.index[-LOOKBACK_DAYS:]

    curr_close = float(win_c[-1])
    prev_close = float(win_c[-2])
    curr_open = float(opens[-1]) if opens is not None and np.isfinite(opens[-1]) else prev_close
    if curr_close < MIN_PRICE_INR:
        return None

    avg_vol20 = float(np.nanmean(win_v[-21:-1])) if len(win_v) >= 21 else float(np.nanmean(win_v))
    if avg_vol20 <= 0 or (curr_close * avg_vol20) < MIN_TURNOVER_INR:
        return None

    swing_idx = _find_swing_highs(win_h, order=3)
    if len(swing_idx) < 2:
        return None

    best = None
    for anchor_pos in range(len(swing_idx) - 1):
        i0 = swing_idx[anchor_pos]
        if (LOOKBACK_DAYS - 1 - i0) < MIN_SPAN_DAYS:
            continue
        base_high = float(win_h[i0])
        band_hi = base_high * (1.0 + CEIL_TOL_PCT / 100.0)
        band_lo = base_high * (1.0 - CEIL_TOL_PCT / 100.0)
        cluster = [idx for idx in swing_idx[anchor_pos:] if band_lo <= float(win_h[idx]) <= band_hi]
        if len(cluster) < 2:
            continue
        span_days = int(cluster[-1] - cluster[0])
        if span_days < MIN_SPAN_DAYS or (LOOKBACK_DAYS - 1 - cluster[-1]) > 55:
            continue

        seg_h = win_h[cluster[0] :]
        ceil_val = float(np.nanmax(seg_h))
        inter_l = win_l[cluster[0] : cluster[-1] + 1]
        if len(inter_l) < 5:
            continue
        neckline = float(np.nanmin(inter_l))
        depth_pct = ((ceil_val - neckline) / ceil_val) * 100.0 if ceil_val > 0 else 0.0
        if depth_pct < MIN_DEPTH_PCT or depth_pct > MAX_DEPTH_PCT:
            continue
        if curr_close > ceil_val * 1.01:
            continue

        gap_to_neck_pct = ((curr_close - neckline) / neckline) * 100.0
        if gap_to_neck_pct < -5.0:
            stage = "EXTENDED"
        elif curr_close < neckline:
            stage = "CONFIRMED"
        elif gap_to_neck_pct <= 34.0:
            stage = "DEVELOPING"
        else:
            continue

        cand = (len(cluster), -abs(gap_to_neck_pct), {
            "touches": len(cluster),
            "box_days": span_days,
            "close": round(curr_close, 2),
            "box_top": round(ceil_val, 2),
            "box_floor": round(neckline, 2),
            "mid_stop": round(ceil_val * 1.005, 2),
            "entry": round(curr_close if stage == "CONFIRMED" else neckline * 0.999, 2),
            "target": round(max(1.0, neckline - (ceil_val - neckline)), 2),
            "box_height_pct": round(depth_pct, 2),
            "gap_to_top_pct": round(gap_to_neck_pct, 2),
            "vol_ratio": round(float(win_v[-1]) / avg_vol20, 2),
            "gap_open_pct": round(((curr_open - prev_close) / prev_close) * 100.0, 2) if prev_close > 0 else 0.0,
            "stage": stage,
            "box_start_date": str(win_dates[cluster[0]])[:10],
            "box_end_date": str(win_dates[-1])[:10],
        })
        if best is None or cand[:2] > best[:2]:
            best = cand

    if best is None:
        return None
    det = best[2]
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
    rets = []
    wins = 0
    for df in processed.values():
        if df is None or len(df) < LOOKBACK_DAYS + 30:
            continue
        sub = df.iloc[:-25]
        det = _detect_multiple_top(sub)
        if not det or det["stage"] != "CONFIRMED":
            continue
        fwd = df.iloc[-25:]
        closes = _col(fwd, ("Close", "close"))
        lows = _col(fwd, ("Low", "low"))
        highs = _col(fwd, ("High", "high"))
        if closes is None or lows is None or highs is None:
            continue
        entry = det["entry"]
        stop = det["mid_stop"]
        target = det["target"]
        exit_px = float(closes[-1])
        for lo, hi in zip(lows, highs):
            if hi >= stop:
                exit_px = stop
                break
            if lo <= target:
                exit_px = target
                break
        net = ((entry - exit_px) / entry) - ROUND_TRIP_COST
        rets.append(net * 100.0)
        if net > 0:
            wins += 1
    n = len(rets)
    return {
        "trades": n,
        "win_rate": round((wins / n) * 100.0, 1) if n else 0.0,
        "avg_return_pct": round(float(np.mean(rets)), 2) if n else 0.0,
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
        if df is not None and len(df) >= 65:
            c = _col(df, ("Close", "close"))
            if c is not None and c[-64] > 0:
                rs_scores[sym] = (c[-1] - c[-64]) / c[-64]
    sorted_syms = sorted(rs_scores, key=rs_scores.get)
    rs_rank_map = {
        sym: int(round((idx / max(1, len(sorted_syms) - 1)) * 99)) + 1
        for idx, sym in enumerate(sorted_syms)
    }

    setups = []
    for sym, df in processed.items():
        det = _detect_multiple_top(df)
        if not det:
            continue
        frec = fundamentals.get(sym) if isinstance(fundamentals, dict) else None
        roe = float(frec.get("roe", 0.0)) if isinstance(frec, dict) and frec.get("roe") is not None else 0.0
        rs_rank = rs_rank_map.get(sym, 50)
        touch_pts = min(35.0, det["touches"] * 12.0)
        weak_rs_pts = ((100.0 - rs_rank) / 100.0) * 35.0
        vol_pts = min(30.0, max(0.0, det["vol_ratio"] * 12.0))
        q_score = int(round(min(100.0, touch_pts + weak_rs_pts + vol_pts)))
        row = {
            "ticker": sym,
            "exchange": "NSE",
            "sector": DISPLAY_SECTORS.get(sym, sector_map.get(sym, "OTHER")),
            "rs_rank": rs_rank,
            "roe": round(roe, 1),
            "quality_score": q_score,
            **det,
        }
        setups.append(row)

    stage_order = {"CONFIRMED": 0, "DEVELOPING": 1, "EXTENDED": 2}
    setups.sort(key=lambda x: (stage_order.get(x["stage"], 9), -x["touches"], -x["quality_score"]))

    confirmed = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    developing = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    near_brk = sum(1 for x in setups if x["stage"] == "DEVELOPING" and x["gap_to_top_pct"] <= 4.0)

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