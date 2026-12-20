import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

ASCENDING_CHANNEL_PATH = os.path.join("public", "ascending_channel.json")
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
MIN_WIDTH_PCT = 5.5
MAX_WIDTH_PCT = 22.0
MIN_R2 = 0.62


def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return pd.to_numeric(df[name], errors="coerce").to_numpy(dtype=float)
    return None


def _count_rail_touches(vals: np.ndarray, rail: np.ndarray, tol: np.ndarray, is_upper: bool, min_gap: int = 5) -> int:
    hits = 0
    last = -min_gap
    for i in range(len(vals)):
        if not np.isfinite(vals[i]):
            continue
        cond = (vals[i] >= rail[i] - tol[i]) if is_upper else (vals[i] <= rail[i] + tol[i])
        if cond and (i - last) >= min_gap:
            hits += 1
            last = i
    return hits


def _detect_ascending_channel(df: pd.DataFrame) -> dict | None:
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

        x = np.arange(win, dtype=float)
        # Fit slope on prior bars up to -2 so breakout candle doesn't distort rail angle
        x_fit = x[:-1]
        c_fit = seg_c[:-1]
        slope, intercept = np.polyfit(x_fit, c_fit, 1)
        mean_px = float(np.mean(c_fit))
        if mean_px <= 0:
            continue

        slope_pct_per_bar = (slope / mean_px) * 100.0
        if slope_pct_per_bar < 0.08 or slope_pct_per_bar > 0.70:
            continue

        fitted = slope * x_fit + intercept
        ss_res = float(np.sum((c_fit - fitted) ** 2))
        ss_tot = float(np.sum((c_fit - mean_px) ** 2))
        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
        if r2 < MIN_R2:
            continue

        hi_res = seg_h[:-1] - fitted
        lo_res = seg_l[:-1] - fitted
        upper_off = float(np.percentile(hi_res, 95))
        lower_off = float(np.percentile(lo_res, 5))
        width = upper_off - lower_off
        if width <= 0:
            continue

        upper_rail = slope * x + intercept + upper_off
        lower_rail = slope * x + intercept + lower_off
        curr_upper = float(upper_rail[-1])
        curr_lower = float(lower_rail[-1])
        width_pct = (width / curr_upper) * 100.0 if curr_upper > 0 else 0.0
        if width_pct < MIN_WIDTH_PCT or width_pct > MAX_WIDTH_PCT:
            continue

        tol = np.full(win, width * 0.14)
        hi_touches = _count_rail_touches(seg_h[:-1], upper_rail[:-1], tol[:-1], is_upper=True, min_gap=5)
        lo_touches = _count_rail_touches(seg_l[:-1], lower_rail[:-1], tol[:-1], is_upper=False, min_gap=5)
        if hi_touches < 2 or lo_touches < 2:
            continue

        # Reject broken lower support rails
        if curr_close < curr_lower * 0.992:
            continue

        gap_to_upper_pct = ((curr_close - curr_upper) / curr_upper) * 100.0
        vol_ratio = float(vols[-1]) / avg_vol20

        if gap_to_upper_pct > 4.5:
            stage = "EXTENDED"
        elif curr_close > curr_upper and vol_ratio >= 1.15:
            stage = "CONFIRMED"
        elif curr_close <= curr_upper * 1.002:
            stage = "DEVELOPING"
        else:
            continue

        pos_in_channel = (curr_close - curr_lower) / width
        entry = curr_close if stage == "CONFIRMED" else curr_upper * 1.001
        stop = curr_lower * 0.992
        target = entry + width
        risk_pct = round(((entry - stop) / entry) * 100.0, 2) if entry > 0 else 0.0
        reward_pct = round(((target - entry) / entry) * 100.0, 2) if entry > 0 else 0.0
        if risk_pct <= 0.5:
            continue

        score_key = (r2 * 0.6 + min(1.0, (hi_touches + lo_touches) / 6.0) * 0.4)
        cand = (score_key, {
            "touches": hi_touches + lo_touches,
            "upper_touches": hi_touches,
            "lower_touches": lo_touches,
            "r_squared": round(r2, 3),
            "slope_pct_day": round(slope_pct_per_bar, 3),
            "channel_pos_pct": round(pos_in_channel * 100.0, 1),
            "box_days": win,
            "close": round(curr_close, 2),
            "box_top": round(curr_upper, 2),
            "box_floor": round(curr_lower, 2),
            "mid_stop": round(stop, 2),
            "entry": round(entry, 2),
            "target": round(target, 2),
            "box_height_pct": round(width_pct, 2),
            "gap_to_top_pct": round(gap_to_upper_pct, 2),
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
        det = _detect_ascending_channel(sub)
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


def build_ascending_channel_report(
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
        det = _detect_ascending_channel(df)
        if not det:
            continue
        frec = fundamentals.get(sym) if isinstance(fundamentals, dict) else None
        roe = float(frec.get("roe", 0.0)) if isinstance(frec, dict) and frec.get("roe") is not None else 0.0
        rs_rank = rs_rank_map.get(sym, 50)
        fit_pts = min(35.0, det["r_squared"] * 38.0)
        touch_pts = min(25.0, det["touches"] * 5.0)
        rs_pts = (rs_rank / 100.0) * 25.0
        vol_pts = min(15.0, max(0.0, det["vol_ratio"] * 6.0))
        q_score = int(round(min(100.0, fit_pts + touch_pts + rs_pts + vol_pts)))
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
    setups.sort(key=lambda x: (stage_order.get(x["stage"], 9), -x["quality_score"], -x["r_squared"]))

    confirmed = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    developing = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    near_brk = sum(1 for x in setups if x["stage"] == "DEVELOPING" and x["gap_to_top_pct"] >= -3.5)

    report = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Chart Patterns",
        "subcategory": "Ascending Channel",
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
    os.makedirs(os.path.dirname(ASCENDING_CHANNEL_PATH), exist_ok=True)
    with open(ASCENDING_CHANNEL_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report
