import json
import os
import numpy as np
import pandas as pd
from config import MIN_PRICE_INR, MIN_TURNOVER_INR

SYMMETRICAL_TRIANGLE_PATH = os.path.join("public", "symmetrical_triangle.json")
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
WINDOWS = (25, 35, 45, 55, 70)
MIN_BASE_PCT = 6.0
MAX_BASE_PCT = 28.0

def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return pd.to_numeric(df[name], errors="coerce").to_numpy(dtype=float)
    return None

def _swing_points(vals: np.ndarray, is_high: bool, order: int = 3, min_gap: int = 4) -> list[int]:
    n = len(vals)
    pts = []
    for i in range(order, n - order):
        v = vals[i]
        if not np.isfinite(v):
            continue
        left = vals[i - order : i]
        right = vals[i + 1 : i + order + 1]
        ok = (v >= np.nanmax(left) and v >= np.nanmax(right)) if is_high else (v <= np.nanmin(left) and v <= np.nanmin(right))
        if ok and (not pts or (i - pts[-1]) >= min_gap):
            pts.append(i)
    return pts

def _detect_symmetrical_triangle(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < 100:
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

        h_fit = seg_h[:-1]
        l_fit = seg_l[:-1]
        hi_pts = _swing_points(h_fit, is_high=True, order=3, min_gap=4)
        lo_pts = _swing_points(l_fit, is_high=False, order=3, min_gap=4)
        if len(hi_pts) < 2 or len(lo_pts) < 2:
            continue

        m_hi, b_hi = np.polyfit(np.array(hi_pts, dtype=float), h_fit[hi_pts], 1)
        m_lo, b_lo = np.polyfit(np.array(lo_pts, dtype=float), l_fit[lo_pts], 1)
        mean_px = float(np.mean(seg_c[:-1]))
        if mean_px <= 0:
            continue

        slope_hi_pct = (m_hi / mean_px) * 100.0
        slope_lo_pct = (m_lo / mean_px) * 100.0
        if slope_hi_pct > -0.05 or slope_lo_pct < 0.05:
            continue

        x_all = np.arange(win, dtype=float)
        upper_rail = m_hi * x_all + b_hi
        lower_rail = m_lo * x_all + b_lo
        w_start = float(upper_rail[0] - lower_rail[0])
        w_end = float(upper_rail[-1] - lower_rail[-1])
        if w_start <= 0 or w_end <= 0:
            continue

        conv_ratio = w_end / w_start
        if conv_ratio < 0.25 or conv_ratio > 0.68:
            continue

        base_pct = (w_start / float(upper_rail[0])) * 100.0 if upper_rail[0] > 0 else 0.0
        if base_pct < MIN_BASE_PCT or base_pct > MAX_BASE_PCT:
            continue

        tol = w_start * 0.06
        if np.any(h_fit > upper_rail[:-1] + tol) or np.any(l_fit < lower_rail[:-1] - tol):
            continue

        curr_upper = float(upper_rail[-1])
        curr_lower = float(lower_rail[-1])
        if curr_close < curr_lower * 0.992:
            continue

        gap_to_upper_pct = ((curr_close - curr_upper) / curr_upper) * 100.0
        vol_ratio = float(vols[-1]) / avg_vol20

        if gap_to_upper_pct > 4.5:
            stage = "EXTENDED"
        elif curr_close > curr_upper and vol_ratio >= 1.20:
            stage = "CONFIRMED"
        elif gap_to_upper_pct >= -7.0 and curr_close <= curr_upper * 1.002:
            stage = "DEVELOPING"
        else:
            continue

        entry = curr_close if stage == "CONFIRMED" else curr_upper * 1.001
        stop = curr_lower * 0.992
        target = entry + w_start
        risk_pct = round(((entry - stop) / entry) * 100.0, 2) if entry > 0 else 0.0
        reward_pct = round(((target - entry) / entry) * 100.0, 2) if entry > 0 else 0.0
        if risk_pct <= 0.5:
            continue

        tight_score = max(0.0, 1.0 - abs(conv_ratio - 0.45) / 0.30)
        score_key = tight_score * 0.55 + min(1.0, (len(hi_pts) + len(lo_pts)) / 6.0) * 0.45
        cand = (score_key, {
            "touches": len(hi_pts) + len(lo_pts),
            "upper_touches": len(hi_pts),
            "lower_touches": len(lo_pts),
            "convergence_pct": round((1.0 - conv_ratio) * 100.0, 1),
            "box_days": win,
            "close": round(curr_close, 2),
            "box_top": round(curr_upper, 2),
            "box_floor": round(curr_lower, 2),
            "mid_stop": round(stop, 2),
            "entry": round(entry, 2),
            "target": round(target, 2),
            "box_height_pct": round(base_pct, 2),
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
        if df is None or len(df) < 125:
            continue
        sub = df.iloc[:-25]
        det = _detect_symmetrical_triangle(sub)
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

def build_symmetrical_triangle_report(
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
        det = _detect_symmetrical_triangle(df)
        if not det:
            continue
        frec = fundamentals.get(sym) if isinstance(fundamentals, dict) else None
        roe = float(frec.get("roe", 0.0)) if isinstance(frec, dict) and frec.get("roe") is not None else 0.0
        rs_rank = rs_rank_map.get(sym, 50)
        conv_pts = min(35.0, det["convergence_pct"] * 0.45)
        touch_pts = min(25.0, det["touches"] * 5.0)
        rs_pts = (rs_rank / 100.0) * 25.0
        vol_pts = min(15.0, max(0.0, det["vol_ratio"] * 6.0))
        q_score = int(round(min(100.0, conv_pts + touch_pts + rs_pts + vol_pts)))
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
    setups.sort(key=lambda x: (stage_order.get(x["stage"], 9), -x["quality_score"], -x["convergence_pct"]))

    confirmed = sum(1 for x in setups if x["stage"] == "CONFIRMED")
    developing = sum(1 for x in setups if x["stage"] == "DEVELOPING")
    near_brk = sum(1 for x in setups if x["stage"] == "DEVELOPING" and x["gap_to_top_pct"] >= -3.0)

    report = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "category": "Chart Patterns",
        "subcategory": "Symmetrical Triangle",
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
    os.makedirs(os.path.dirname(SYMMETRICAL_TRIANGLE_PATH), exist_ok=True)
    with open(SYMMETRICAL_TRIANGLE_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report
