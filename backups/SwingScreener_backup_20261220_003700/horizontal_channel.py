import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

HORIZONTAL_CHANNEL_PATH = os.path.join("public", "horizontal_channel.json")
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
WINDOWS = (30, 40, 50, 65, 80)
MIN_WIDTH_PCT = 12.0
MAX_WIDTH_PCT = 30.0
MAX_ABS_SLOPE_PCT = 0.065


def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return pd.to_numeric(df[name], errors="coerce").to_numpy(dtype=float)
    return None


def _count_flat_touches(vals: np.ndarray, level: float, tol: float, is_upper: bool, min_gap: int = 5) -> int:
    hits = 0
    last = -min_gap
    for i in range(len(vals)):
        if not np.isfinite(vals[i]):
            continue
        cond = (vals[i] >= level - tol) if is_upper else (vals[i] <= level + tol)
        if cond and (i - last) >= min_gap:
            hits += 1
            last = i
    return hits


def _detect_horizontal_channel(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < 110:
        return None
    closes = _col(df, ("Close", "close"))
    highs = _col(df, ("High", "high"))
    lows = _col(df, ("Low", "low"))
    opens = _col(df, ("Open", "open"))
    vols = _col(df, ("Volume", "volume"))
    if closes is None or highs is None or lows is None or vols is None:
        return None

    curr_close = float(closes[-1])
    prev_close = float(closes[-2])
    curr_open = float(opens[-1]) if opens is not None and np.isfinite(opens[-1]) else prev_close
    if curr_close < MIN_PRICE_INR:
        return None

    avg_vol20 = float(np.nanmean(vols[-21:-1])) if len(vols) >= 21 else float(np.nanmean(vols))
    if avg_vol20 <= 0 or (curr_close * avg_vol20) < MIN_TURNOVER_INR:
        return None

    best = None
    for win in WINDOWS:
        if len(closes) < win + 20:
            continue
        seg_c = closes[-win:]
        seg_h = highs[-win:]
        seg_l = lows[-win:]
        if not (np.all(np.isfinite(seg_c)) and np.all(np.isfinite(seg_h)) and np.all(np.isfinite(seg_l))):
            continue

        x = np.arange(win - 1, dtype=float)
        c_fit = seg_c[:-1]
        h_fit = seg_h[:-1]
        l_fit = seg_l[:-1]
        mean_px = float(np.mean(c_fit))
        if mean_px <= 0:
            continue

        slope, _ = np.polyfit(x, c_fit, 1)
        slope_pct_per_bar = (slope / mean_px) * 100.0
        if abs(slope_pct_per_bar) > MAX_ABS_SLOPE_PCT:
            continue

        ceil_val = float(np.percentile(h_fit, 95))
        floor_val = float(np.percentile(l_fit, 5))
        height = ceil_val - floor_val
        if height <= 0 or ceil_val <= 0:
            continue

        height_pct = (height / ceil_val) * 100.0
        if height_pct < MIN_WIDTH_PCT or height_pct > MAX_WIDTH_PCT:
            continue

        inside = np.mean((c_fit >= floor_val * 0.992) & (c_fit <= ceil_val * 1.008))
        if inside < 0.88:
            continue

        tol = height * 0.14
        hi_touches = _count_flat_touches(h_fit, ceil_val, tol, is_upper=True, min_gap=5)
        lo_touches = _count_flat_touches(l_fit, floor_val, tol, is_upper=False, min_gap=5)
        if hi_touches < 2 or lo_touches < 2:
            continue

        if curr_close < floor_val * 0.992:
            continue

        gap_to_ceil_pct = ((curr_close - ceil_val) / ceil_val) * 100.0
        vol_ratio = float(vols[-1]) / avg_vol20

        if gap_to_ceil_pct > 4.5:
            stage = "EXTENDED"
        elif curr_close > ceil_val and vol_ratio >= 1.20:
            stage = "CONFIRMED"
        elif gap_to_ceil_pct >= -10.0 and curr_close <= ceil_val * 1.002:
            stage = "DEVELOPING"
        else:
            continue

        flatness = max(0.0, 1.0 - (abs(slope_pct_per_bar) / MAX_ABS_SLOPE_PCT))
        entry = curr_close if stage == "CONFIRMED" else ceil_val * 1.001
        stop = floor_val + (height * 0.50)
        target = entry + height
        risk_pct = round(((entry - stop) / entry) * 100.0, 2) if entry > 0 else 0.0
        reward_pct = round(((target - entry) / entry) * 100.0, 2) if entry > 0 else 0.0
        if risk_pct <= 0.5:
            continue

        score_key = (flatness * 0.45 + min(1.0, (hi_touches + lo_touches) / 6.0) * 0.55)
        cand = (score_key, {
            "touches": hi_touches + lo_touches,
            "upper_touches": hi_touches,
            "lower_touches": lo_touches,
            "flatness_pct": round(flatness * 100.0, 1),
            "slope_pct_day": round(slope_pct_per_bar, 4),
            "box_days": win,
            "close": round(curr_close, 2),
            "box_top": round(ceil_val, 2),
            "box_floor": round(floor_val, 2),
            "mid_stop": round(stop, 2),
            "entry": round(entry, 2),
            "target": round(target, 2),
            "box_height_pct": round(height_pct, 2),
            "gap_to_top_pct": round(gap_to_ceil_pct, 2),
            "risk_pct": risk_pct,
            "reward_pct": reward_pct,
            "rr_ratio": round(reward_pct / risk_pct, 2),
            "vol_ratio": round(vol_ratio, 2),
            "gap_open_pct": round(((curr_open - prev_close) / prev_close) * 100.0, 2) if prev_close > 0 else 0.0,
            "stage": stage,
            "box_start_date": str(df.index[-win])[:10],
            "box_end_date": str(df.index[-1])[:10],
        })
        if best is None or cand[0] > best[0]:
            best = cand

    return best[1] if best is not None else None


def _backtest_study(processed: dict) -> dict:
    rets = []
    wins = 0
    for df in processed.values():
        if df is None or len(df) < 135:
            continue
        sub = df.iloc[:-25]
        det = _detect_horizontal_channel(sub)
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
            if lo <= stop:
                exit_px = stop
                break
            if hi >= target:
                exit_px = target
                break
        net = ((exit_px - entry) / entry) - ROUND_TRIP_COST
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


def build_horizontal_channel_report(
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
        det = _detect_horizontal_channel(df)
        if not det:
            continue
        frec = fundamentals.get(sym) if isinstance(fundamentals, dict) else None
        roe = float(frec.get("roe", 0.0)) if isinstance(frec, dict) and frec.get("roe") is not None else 0.0
        rs_rank = rs_rank_map.get(sym, 50)
        flat_pts = min(30.0, det["flatness_pct"] * 0.30)
        touch_pts = min(30.0, det["touches"] * 5.0)
        rs_pts = (rs_rank / 100.0) * 25.0
        vol_pts = min(15.0, max(0.0, det["vol_ratio"] * 6.0))
        q_score = int(round(min(100.0, flat_pts + touch_pts + rs_pts + vol_pts)))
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
    setups.sort(key=lambda x: (stage_order.get(x["stage"], 9), -x["quality_score"], -x["touches"]))

    confirmed = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    developing = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    near_brk = sum(1 for x in setups if x["stage"] == "DEVELOPING" and x["gap_to_top_pct"] >= -3.5)

    report = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Chart Patterns",
        "subcategory": "Horizontal Channel",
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
    os.makedirs(os.path.dirname(HORIZONTAL_CHANNEL_PATH), exist_ok=True)
    with open(HORIZONTAL_CHANNEL_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report