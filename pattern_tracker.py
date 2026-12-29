import re, json, os, pickle
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd

LEDGER_PATH = os.path.join("public", "pattern_ledger.json")
ROUND_TRIP_COST = 0.0045
MAX_HOLD_BARS = 20
MAX_TRIGGER_WAIT = 10
SHORT_PATTERNS = {"Descending Triangle", "Multiple Top", "Descending Channel"}
FEEDS = (
    ("Darvas Box", os.path.join("public", "darvas_box.json")),
    ("Flat Base", os.path.join("public", "flat_base.json")),
    ("Ascending Triangle", os.path.join("public", "ascending_triangle.json")),
    ("Multiple Bottom", os.path.join("public", "multiple_bottom.json")),
    ("Multiple Top", os.path.join("public", "multiple_top.json")),
    ("Ascending Channel", os.path.join("public", "ascending_channel.json")),
    ("Descending Channel", os.path.join("public", "descending_channel.json")),
    ("Horizontal Channel", os.path.join("public", "horizontal_channel.json")),
    ("Symmetrical Triangle", os.path.join("public", "symmetrical_triangle.json")),
    ("Descending Triangle", os.path.join("public", "descending_triangle.json")),
    ("Multi-Layer Confluence", os.path.join("public", "confluence.json")),
    ("Tweezers Bottom", os.path.join("public", "tweezer_bottom.json")),
    ("VCP Tightening Pivot", os.path.join("public", "vcp.json")),
    ("Multi-Year Flat Base", os.path.join("public", "multi_year_flat_base.json")),
    ("Multi-Year Ascending Base", os.path.join("public", "multi_year_asc_base.json")),
    ("Decade Cup & Handle", os.path.join("public", "decade_cup_handle.json")),
    ("Small-Cap Turnaround Base", os.path.join("public", "smallcap_turnaround_base.json")),
    ("Bullish Kumo Breakout", os.path.join("public", "ichimoku_kumo_breakout.json")),
    ("Bullish TK Cross (Strong Buy)", os.path.join("public", "ichimoku_tk_cross.json")),
    ("Kijun-sen Bounce", os.path.join("public", "ichimoku_kijun_bounce.json")),
    ("Golden Cross Pullback", os.path.join("public", "golden_cross_swing.json")),
    ("Fresh Golden Cross", os.path.join("public", "fresh_golden_cross.json")),
    ("EMA(20x50) Crossover", os.path.join("public", "ema_crossover.json")),`n    ("9 & 21 EMA Crossover (SMC)", os.path.join("public", "smc_ema_9_21.json")),
)

def _col(df: pd.DataFrame, names: tuple[str, ...]) -> np.ndarray | None:
    for name in names:
        if name in df.columns:
            return df[name].astype(float).values
    return None

def _load_existing() -> list[dict]:
    if not os.path.exists(LEDGER_PATH):
        return list()
    try:
        data = json.loads(open(LEDGER_PATH, encoding="utf-8").read())
        return data.get("trades", list()) if isinstance(data, dict) else list()
    except Exception:
        return list()

def _calc_net(fill_px: float, exit_px: float, part_px: float, booked_half: bool, is_short: bool) -> float:
    if booked_half:
        leg1 = ((fill_px - part_px) / fill_px) if is_short else ((part_px - fill_px) / fill_px)
        leg2 = ((fill_px - exit_px) / fill_px) if is_short else ((exit_px - fill_px) / fill_px)
        gross = 0.5 * leg1 + 0.5 * leg2
    else:
        gross = ((fill_px - exit_px) / fill_px) if is_short else ((exit_px - fill_px) / fill_px)
    return gross - ROUND_TRIP_COST

def _resolve_trade(row: dict, cache: dict[str, pd.DataFrame]) -> dict:
    row.setdefault("follow_through", "PENDING")
    if row.get("status") != "OPEN" or row.get("outcome") == "EXPIRED":
        return row
    sym = row["ticker"] + (".BO" if row.get("exchange") == "BSE" else ".NS")
    df = cache.get(sym)
    if df is None or df.empty:
        return row
    o, h, l, c = _col(df, ("open", "Open")), _col(df, ("high", "High")), _col(df, ("low", "Low")), _col(df, ("close", "Close"))
    if o is None or h is None or l is None or c is None:
        return row
    trig_px, stop, target = float(row["entry"]), float(row["stop"]), float(row["target"])
    is_short = (row.get("pattern") in SHORT_PATTERNS) or (stop > trig_px)
    is_dev = (row.get("stage") == "DEVELOPING")
    dates = [str(idx)[:10] for idx in df.index]
    after = [i for i, d in enumerate(dates) if d > row["signal_date"]]
    if not after:
        row["last_close"], row["bars_held"] = round(float(c[-1]), 2), 0
        row["follow_through"] = "AWAITING_TRIGGER" if is_dev else row["follow_through"]
        row["unrealized_pct"] = 0.0 if is_dev else round(_calc_net(trig_px, float(c[-1]), trig_px, False, is_short) * 100.0, 2)
        return row
    fill_bar = None
    fill_px = trig_px
    if is_dev:
        wait_win = after[:MAX_TRIGGER_WAIT]
        for idx_i in wait_win:
            if is_short:
                if l[idx_i] <= trig_px:
                    cand_px = float(min(o[idx_i], trig_px)) if np.isfinite(o[idx_i]) else trig_px
                    if ((trig_px - cand_px) / max(trig_px, 1e-6)) <= 0.025 and cand_px < stop:
                        fill_bar, fill_px = idx_i, cand_px
                        break
            else:
                if h[idx_i] >= trig_px:
                    cand_px = float(max(o[idx_i], trig_px)) if np.isfinite(o[idx_i]) else trig_px
                    if ((cand_px - trig_px) / max(trig_px, 1e-6)) <= 0.025 and cand_px > stop:
                        fill_bar, fill_px = idx_i, cand_px
                        break
        if fill_bar is None:
            row["last_close"] = round(float(c[after[-1]]), 2)
            row["bars_held"] = 0
            row["unrealized_pct"] = 0.0
            if len(after) >= MAX_TRIGGER_WAIT:
                row.update({"status": "CLOSED", "outcome": "EXPIRED", "follow_through": "NOT_TRIGGERED", "exit_date": dates[wait_win[-1]], "exit_price": round(float(c[wait_win[-1]]), 2), "net_return_pct": 0.0})
            else:
                row["follow_through"] = "AWAITING_TRIGGER"
            return row
        active_bars = [i for i in after if i >= fill_bar]
    else:
        first_i = after[0]
        cand_px = float(o[first_i]) if (np.isfinite(o[first_i]) and o[first_i] > 0) else trig_px
        bad_gap = (cand_px > trig_px * 1.002 or ((trig_px - cand_px) / max(trig_px, 1e-6)) > 0.025 or cand_px >= stop) if is_short else (cand_px < trig_px * 0.998 or ((cand_px - trig_px) / max(trig_px, 1e-6)) > 0.025 or cand_px <= stop)
        if bad_gap:
            row.update({"status": "CLOSED", "outcome": "EXPIRED", "follow_through": "GAP_INVALIDATED", "exit_date": dates[first_i], "exit_price": round(cand_px, 2), "net_return_pct": 0.0})
            return row
        fill_px = cand_px
        active_bars = after
    window = active_bars[:MAX_HOLD_BARS]
    row["bars_held"] = len(window)
    row["last_close"] = round(float(c[window[-1]]), 2)
    ft_bars = window[:3]
    if len(ft_bars) < 2:
        row["follow_through"] = "PENDING"
    elif is_short:
        row["follow_through"] = "HOLDING" if float(c[ft_bars[-1]]) <= fill_px * 1.005 else "SLIPPED_BACK"
    else:
        row["follow_through"] = "HOLDING" if float(c[ft_bars[-1]]) >= fill_px * 0.995 else "SLIPPED_BACK"
    cur_stp = stop
    booked_half = False
    part_px = fill_px * (0.96 if is_short else 1.04)
    for j in window:
        same_fill_day = (is_dev and j == fill_bar)
        if not same_fill_day:
            if (h[j] >= cur_stp) if is_short else (l[j] <= cur_stp):
                exit_px = float(max(o[j], cur_stp)) if is_short else float(min(o[j], cur_stp))
                net = _calc_net(fill_px, exit_px, part_px, booked_half, is_short)
                row.update({"status": "CLOSED", "outcome": "BE_TRAIL" if booked_half else "STOP", "exit_date": dates[j], "exit_price": round(exit_px, 2), "net_return_pct": round(net * 100.0, 2)})
                return row
        if not booked_half:
            if (l[j] <= part_px) if is_short else (h[j] >= part_px):
                booked_half = True
                cur_stp = min(cur_stp, fill_px * 0.994) if is_short else max(cur_stp, fill_px * 1.006)
                row["follow_through"] = "PARTIAL_BE_TRAIL"
        if (l[j] <= target) if is_short else (h[j] >= target):
            exit_px = (float(min(o[j], target)) if o[j] <= target else target) if is_short else (float(max(o[j], target)) if o[j] >= target else target)
            net = _calc_net(fill_px, exit_px, part_px, booked_half, is_short)
            row.update({"status": "CLOSED", "outcome": "TARGET", "exit_date": dates[j], "exit_price": round(exit_px, 2), "net_return_pct": round(net * 100.0, 2)})
            return row
    if len(active_bars) >= MAX_HOLD_BARS:
        last_j = window[-1]
        exit_px = float(c[last_j])
        net = _calc_net(fill_px, exit_px, part_px, booked_half, is_short)
        row.update({"status": "CLOSED", "outcome": "TIME_EXIT", "exit_date": dates[last_j], "exit_price": round(exit_px, 2), "net_return_pct": round(net * 100.0, 2)})
        return row
    last_w = float(c[window[-1]])
    row["unrealized_pct"] = round(_calc_net(fill_px, last_w, part_px, booked_half, is_short) * 100.0, 2)
    return row

def _enrich_ma_metrics(row: dict, df: pd.DataFrame) -> dict:
    if df is None or "Close" not in df.columns or len(df) == 0:
        return row
    cs = pd.to_numeric(df["Close"], errors="coerce").dropna()
    if len(cs) == 0:
        return row
    cmp_px = float(cs.iloc[-1])
    row["last_close"] = round(cmp_px, 2)
    sig_d = str(row.get("signal_date") or "")[:10]
    if not row.get("signal_price"):
        idx_s = pd.to_datetime(cs.index).strftime("%Y-%m-%d")
        m = cs[idx_s == sig_d]
        row["signal_price"] = round(float(m.iloc[-1]) if len(m) else cmp_px, 2)
    sp = float(row.get("signal_price") or cmp_px)
    row["pct_change_till_date"] = round(((cmp_px - sp) / max(sp, 1e-6)) * 100.0, 2)
    tgt_px = float(row.get("target") or 0.0)
    achieved = (row.get("outcome") == "TARGET")
    if not achieved and tgt_px > 0 and "High" in df.columns:
        idx_all = pd.to_datetime(df.index).strftime("%Y-%m-%d")
        post_hi = pd.to_numeric(df.loc[idx_all > sig_d, "High"], errors="coerce").dropna()
        if len(post_hi) and float(post_hi.max()) >= tgt_px:
            achieved = True
    row["target_achieved"] = bool(achieved)
    row["target_gap_pct"] = round(((tgt_px - cmp_px) / max(cmp_px, 1e-6)) * 100.0, 2) if tgt_px > 0 else None
    for w, key in ((20, "pct_vs_sma20"), (50, "pct_vs_sma50"), (200, "pct_vs_sma200")):
        if len(cs) >= w:
            ma = float(cs.iloc[-w:].mean())
            row[key] = round(((cmp_px - ma) / max(ma, 1e-6)) * 100.0, 2)
        else:
            row[key] = None
    return row

def _stats(rows: list[dict]) -> dict:
    valid = [r for r in rows if r.get("outcome") != "EXPIRED"]
    closed = [r for r in valid if r.get("status") == "CLOSED"]
    rets = [float(r["net_return_pct"]) for r in closed]
    wins = sum(1 for x in rets if x > 0)
    return {"total": len(valid), "open": len(valid) - len(closed), "closed": len(closed), "win_rate": round((wins / len(closed)) * 100.0, 1) if closed else 0.0, "avg_return_pct": round(float(np.mean(rets)), 2) if closed else 0.0}

def build_pattern_ledger(cache: dict[str, pd.DataFrame], updated_ist: str) -> dict:
    existing = _load_existing()
    by_id = {r["id"]: r for r in existing if "id" in r and not str(r.get("ticker", "")).startswith("^")}
    for pattern_name, path in FEEDS:
        if not os.path.exists(path):
            continue
        feed = json.loads(open(path, encoding="utf-8").read())
        for s in feed.get("setups", list()):
            tkr = str(s.get("ticker", ""))
            if not tkr or tkr.startswith("^"):
                continue
            stage = s.get("stage", "")
            if stage not in ("CONFIRMED", "DEVELOPING"):
                continue
            raw_d = str(s.get("box_end_date") or "")[:10]
            sym_k = tkr + (".BO" if s.get("exchange") == "BSE" else ".NS")
            cdf = cache.get(sym_k)
            fallback_d = str(cdf.index[-1])[:10] if (cdf is not None and not cdf.empty) else datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
            sig_date = raw_d if re.match(r"^\d{4}-\d{2}-\d{2}$", raw_d) else fallback_d
            open_match = next((k for k, v in by_id.items() if v.get("pattern") == pattern_name and v.get("ticker") == tkr and v.get("outcome") not in ("TARGET", "STOP", "TIME_EXIT")), None)
            if open_match is not None:
                by_id[open_match]["stage"] = stage
                continue
            rid = f"{pattern_name}|{tkr}|{sig_date}"
            if rid not in by_id:
                by_id[rid] = {"id": rid, "pattern": pattern_name, "ticker": tkr, "exchange": s.get("exchange", "NSE"), "sector": s.get("sector", "OTHER"), "stage": stage, "signal_date": sig_date, "entry": float(s["entry"]), "stop": float(s["mid_stop"]), "target": float(s["target"]), "status": "OPEN", "outcome": "OPEN", "bars_held": 0, "follow_through": "AWAITING_TRIGGER" if stage == "DEVELOPING" else "PENDING", "signal_price": float(s["close"]), "last_close": float(s["close"]), "quality_score": s.get("quality_score"), "gap_open_pct": s.get("gap_open_pct"), "unrealized_pct": 0.0}
    trades = [_enrich_ma_metrics(_resolve_trade(r, cache), cache.get(str(r.get('ticker', '')) + ('.BO' if r.get('exchange') == 'BSE' else '.NS'))) for r in by_id.values()]
    trades.sort(key=lambda r: (0 if r["status"] == "OPEN" else 1, r["signal_date"], r["pattern"], r["ticker"]), reverse=False)
    by_pattern = {name: _stats([r for r in trades if r["pattern"] == name]) for name, _ in FEEDS}
    payload = {"updated_ist": updated_ist, "cost_pct": 0.45, "max_hold_bars": MAX_HOLD_BARS, "summary": _stats(trades), "by_pattern": by_pattern, "trades": trades}
    os.makedirs("public", exist_ok=True)
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload

def run_from_cache() -> dict:
    cache = pickle.load(open("ohlcv_cache.pkl", "rb")) if os.path.exists("ohlcv_cache.pkl") else {}
    now_ist = datetime.now(timezone(timedelta(hours=4))) + timedelta(hours=1, minutes=30)
    return build_pattern_ledger(cache, now_ist.strftime("%d %b %Y, %I:%M %p IST"))
