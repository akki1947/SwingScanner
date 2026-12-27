import os, json, time, pickle, importlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
import pandas as pd
from universe import get_nifty500_map
from fundamentals import fetch_fundamentals
import pattern_tracker as pt

MODULES = [
    ("Darvas Box", "darvas_box", "build_darvas_report"),
    ("Flat Base", "flat_base", "build_flat_base_report"),
    ("Ascending Triangle", "ascending_triangle", "build_ascending_triangle_report"),
    ("Multiple Bottom", "multiple_bottom", "build_multiple_bottom_report"),
    ("Multiple Top", "multiple_top", "build_multiple_top_report"),
    ("Ascending Channel", "ascending_channel", "build_ascending_channel_report"),
    ("Descending Channel", "descending_channel", "build_descending_channel_report"),
    ("Horizontal Channel", "horizontal_channel", "build_horizontal_channel_report"),
    ("Symmetrical Triangle", "symmetrical_triangle", "build_symmetrical_triangle_report"),
    ("Descending Triangle", "descending_triangle", "build_descending_triangle_report"),
    ("Multi-Layer Confluence", "confluence_screener", "build_confluence_report"),
    ("Tweezers Bottom", "tweezer_bottom", "build_tweezer_bottom_report"),
    ("VCP Tightening Pivot", "vcp_screener", "build_vcp_report"),
    ("Multi-Year Flat Base", "multi_year_flat_base", "build_my_flat_base_report"),
    ("Multi-Year Ascending Base", "multi_year_asc_base", "build_my_asc_base_report"),
    ("Decade Cup & Handle", "decade_cup_handle", "build_decade_cup_report"),
    ("Small-Cap Turnaround Base", "smallcap_turnaround_base", "build_smallcap_tb_report"),
    ("Bullish Kumo Breakout", "ichimoku_kumo_breakout", "build_kumo_breakout_report"),
    ("Bullish TK Cross (Strong Buy)", "ichimoku_tk_cross", "build_tk_cross_report"),
    ("Kijun-sen Bounce", "ichimoku_kijun_bounce", "build_kijun_bounce_report"),
    ("Golden Cross Pullback", "golden_cross_swing", "build_golden_cross_report"),
    ("Fresh Golden Cross", "fresh_golden_cross", "build_fresh_golden_cross_report"),
    ("EMA(20x50) Crossover", "ema_crossover", "build_ema_crossover_report"),
]

def _norm_df(df):
    if df is None or df.empty:
        return df
    d = df.copy()
    idx = pd.to_datetime(d.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_convert(None)
    d.index = idx.normalize()
    return d[~d.index.duplicated(keep="last")].sort_index()

_G_CACHE5 = None
_G_FUND = None
_G_SEC = None
_G_BUILDERS = None

def _init_worker(p5_path):
    global _G_CACHE5, _G_FUND, _G_SEC, _G_BUILDERS
    raw5 = pickle.load(open(p5_path, "rb"))
    _G_CACHE5 = {sym: _norm_df(df) for sym, df in raw5.items() if df is not None and len(df) > 0}
    _G_SEC = get_nifty500_map()
    _G_FUND = fetch_fundamentals(list(_G_CACHE5.keys()))
    _G_BUILDERS = []
    for label, mod_name, fn_name in MODULES:
        mod = importlib.import_module(mod_name)
        for attr in dir(mod):
            if "backtest" in attr.lower() and callable(getattr(mod, attr)):
                setattr(mod, attr, lambda *a, **kw: {})
        _G_BUILDERS.append((label, getattr(mod, fn_name)))

def _eval_cutoff(cut_date):
    cut_ts = pd.Timestamp(cut_date)
    sub_map = {sym: df.loc[:cut_ts] for sym, df in _G_CACHE5.items()}
    sub_map = {sym: s for sym, s in sub_map.items() if len(s) >= 220}
    out = []
    for pattern_name, fn in _G_BUILDERS:
        try:
            rep = fn(sub_map, _G_FUND, _G_SEC, cut_date, "EOD FINAL")
        except Exception:
            continue
        for s in rep.get("setups", []):
            tkr = str(s.get("ticker", ""))
            stage = s.get("stage", "")
            if not tkr or tkr.startswith("^") or stage not in ("CONFIRMED", "DEVELOPING"):
                continue
            sig_date = str(s.get("box_end_date") or cut_date)[:10]
            out.append((pattern_name, tkr, sig_date, s.get("exchange", "NSE"), s.get("sector", "OTHER"), stage, float(s["entry"]), float(s["mid_stop"]), float(s["target"]), float(s["close"]), s.get("quality_score"), s.get("gap_open_pct")))
    return cut_date, out

def seed_all_backtests_5y():
    t0 = time.time()
    p5 = "ohlcv_5y_cache.pkl" if os.path.exists("ohlcv_5y_cache.pkl") else "ohlcv_cache.pkl"
    raw5 = pickle.load(open(p5, "rb"))
    cache5 = {sym: _norm_df(df) for sym, df in raw5.items() if df is not None and len(df) > 0}
    live_cache = pickle.load(open("ohlcv_cache.pkl", "rb")) if os.path.exists("ohlcv_cache.pkl") else cache5

    existing = pt._load_existing()
    for r in existing:
        r.setdefault("source", "LIVE")
    by_id = {r["id"]: r for r in existing if "id" in r and r.get("source") == "LIVE"}

    saved_feeds = {}
    for _, path in pt.FEEDS:
        if os.path.exists(path):
            saved_feeds[path] = open(path, encoding="utf-8").read()

    nifty_df = cache5.get("^NSEI")
    n_len = len(nifty_df) if nifty_df is not None else 1200
    cut_dates = [str(nifty_df.index[c])[:10] for c in range(260, n_len - 22, 45)]
    workers = min(8, os.cpu_count() or 4)
    print(f"Parallel 5Y Replay: {len(cut_dates)} cutoffs across 23 scanners on {workers} workers...", flush=True)

    try:
        with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker, initargs=(p5,)) as ex:
            futs = [ex.submit(_eval_cutoff, cd) for cd in cut_dates]
            for done_i, fut in enumerate(as_completed(futs), 1):
                cd, items = fut.result()
                for pattern_name, tkr, sig_date, exch, sec, stage, ent, stp, tgt, cl, qscore, gap in items:
                    dup = any(v.get("pattern") == pattern_name and v.get("ticker") == tkr and abs((datetime.strptime(sig_date, "%Y-%m-%d") - datetime.strptime(v["signal_date"], "%Y-%m-%d")).days) <= 15 for v in by_id.values())
                    if dup:
                        continue
                    rid = f"{pattern_name}|{tkr}|{sig_date}"
                    by_id[rid] = {
                        "id": rid, "source": "BACKTEST", "pattern": pattern_name, "ticker": tkr,
                        "exchange": exch, "sector": sec, "stage": stage, "signal_date": sig_date,
                        "entry": ent, "stop": stp, "target": tgt, "status": "OPEN", "outcome": "OPEN",
                        "bars_held": 0, "follow_through": "AWAITING_TRIGGER" if stage == "DEVELOPING" else "PENDING",
                        "signal_price": cl, "last_close": cl, "quality_score": qscore,
                        "gap_open_pct": gap, "unrealized_pct": 0.0
                    }
                print(f"  [{time.time()-t0:4.1f}s] {done_i}/{len(cut_dates)} ({cd}) | Setups: {len(by_id)}", flush=True)
    finally:
        for path, raw_txt in saved_feeds.items():
            with open(path, "w", encoding="utf-8") as f:
                f.write(raw_txt)

    trades = []
    for r in by_id.values():
        sym_k = str(r.get("ticker", "")) + (".BO" if r.get("exchange") == "BSE" else ".NS")
        res_cache = cache5 if r.get("source") == "BACKTEST" else live_cache
        r = pt._resolve_trade(r, res_cache)
        if r.get("source") == "BACKTEST" and r.get("outcome") == "EXPIRED":
            continue
        r = pt._enrich_ma_metrics(r, live_cache.get(sym_k, cache5.get(sym_k)))
        trades.append(r)

    trades.sort(key=lambda r: (0 if r["status"] == "OPEN" else 1, r["signal_date"], r["pattern"], r["ticker"]), reverse=False)
    by_pattern = {name: pt._stats([r for r in trades if r["pattern"] == name]) for name, _ in pt.FEEDS}
    now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p IST")
    payload = {"updated_ist": now_ist, "cost_pct": 0.45, "max_hold_bars": pt.MAX_HOLD_BARS, "summary": pt._stats(trades), "by_pattern": by_pattern, "trades": trades}
    with open(pt.LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"\nDONE in {time.time()-t0:.1f}s | 5Y ALL-23 LEDGER SUMMARY:", payload["summary"])
    for k, st in by_pattern.items():
        if st["total"] > 0:
            print("  {:30s} | Total:{:3d} | Open:{:2d} | Closed:{:3d} | Win:{:5.1f}% | AvgRet:{:+6.2f}%".format(k, st["total"], st["open"], st["closed"], st["win_rate"], st["avg_return_pct"]))

if __name__ == "__main__":
    seed_all_backtests_5y()
