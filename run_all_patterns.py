import socket; socket.setdefaulttimeout(20)
#!/usr/bin/env python3
import argparse
import os
import pickle
import time
from datetime import datetime, timezone, timedelta
from config import MIN_PRICE_INR, MIN_TURNOVER_INR
from universe import get_nifty500_map
from fetcher import fetch_batches
from fundamentals import fetch_fundamentals
from indicators import compute_indicators
from darvas_box import build_darvas_report
from flat_base import build_flat_base_report
from ascending_triangle import build_ascending_triangle_report
from multiple_bottom import build_multiple_bottom_report
from multiple_top import build_multiple_top_report
from ascending_channel import build_ascending_channel_report
from descending_channel import build_descending_channel_report
from horizontal_channel import build_horizontal_channel_report
from symmetrical_triangle import build_symmetrical_triangle_report
from descending_triangle import build_descending_triangle_report
from confluence_screener import build_confluence_report
from tweezer_bottom import build_tweezer_bottom_report
from vcp_screener import build_vcp_report
from multi_year_flat_base import build_my_flat_base_report
from multi_year_asc_base import build_my_asc_base_report
from decade_cup_handle import build_decade_cup_report
from smallcap_turnaround_base import build_smallcap_tb_report
from ichimoku_kumo_breakout import build_kumo_breakout_report
from ichimoku_tk_cross import build_tk_cross_report
from ichimoku_kijun_bounce import build_kijun_bounce_report
from golden_cross_swing import build_golden_cross_report
from fresh_golden_cross import build_fresh_golden_cross_report
from smc_ema_9_21 import build_smc_ema_report
from pattern_tracker import build_pattern_ledger
from ipo_base_scanner import run_ipo_base_scan

def main():
    parser = argparse.ArgumentParser(description="Single-Fetch Runner for All 10 Chart, Channel & Triangle Scanners")
    parser.add_argument("--limit", type=int, default=0, help="Limit stock count for quick local check")
    args = parser.parse_args()

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    updated_ist = now_ist.strftime("%d %b %Y, %I:%M %p IST")

    sector_map = get_nifty500_map()
    all_symbols = list(sector_map.keys())
    symbols = all_symbols[: args.limit] if args.limit > 0 else all_symbols

    if args.limit == 0 and os.path.exists("ohlcv_cache.pkl") and (time.time() - os.path.getmtime("ohlcv_cache.pkl")) < 6 * 3600:
        print("Loading shared ohlcv_cache.pkl for all 10 pattern scanners...", flush=True)
        with open("ohlcv_cache.pkl", "rb") as f:
            cached = pickle.load(f)
        raw_map = {k: v for k, v in cached.items() if k in sector_map or k == "^NSEI"}
    else:
        raw_map = fetch_batches(symbols + ["^NSEI"], period="2y")
    processed = {
        sym: compute_indicators(df, MIN_PRICE_INR, MIN_TURNOVER_INR, vol_scale=1.0)
        for sym, df in raw_map.items()
    }
    fund_map = fetch_fundamentals(list(processed.keys()))

    builders = [
        ("Darvas Box", build_darvas_report),
        ("Flat Base", build_flat_base_report),
        ("Ascending Triangle", build_ascending_triangle_report),
        ("Multiple Bottom", build_multiple_bottom_report),
        ("Multiple Top", build_multiple_top_report),
        ("Ascending Channel", build_ascending_channel_report),
        ("Descending Channel", build_descending_channel_report),
        ("Horizontal Channel", build_horizontal_channel_report),
        ("Symmetrical Triangle", build_symmetrical_triangle_report),
        ("Descending Triangle", build_descending_triangle_report),
        ("Multi-Layer Confluence", build_confluence_report),
        ("Tweezers Bottom", build_tweezer_bottom_report),
        ("VCP Tightening Pivot", build_vcp_report),
        ("Multi-Year Flat Base", build_my_flat_base_report),
        ("Multi-Year Ascending Base", build_my_asc_base_report),
        ("Decade Cup & Handle", build_decade_cup_report),
        ("Small-Cap Turnaround Base", build_smallcap_tb_report),
        ("Bullish Kumo Breakout", build_kumo_breakout_report),
        ("Bullish TK Cross (Strong Buy)", build_tk_cross_report),
        ("Kijun-sen Bounce", build_kijun_bounce_report),
        ("Golden Cross Pullback", build_golden_cross_report),
        ("Fresh Golden Cross", build_fresh_golden_cross_report),
        ("9 & 21 EMA Crossover (SMC)", build_smc_ema_report),
    ]
    import glob, json
    prev_studies = {}
    for p_json in glob.glob("public/*.json"):
        try:
            d_old = json.loads(open(p_json, encoding="utf-8").read())
            if isinstance(d_old, dict) and d_old.get("subcategory") and isinstance(d_old.get("study"), dict) and d_old["study"].get("trades", 0) > 0:
                prev_studies[d_old["subcategory"]] = (p_json, d_old["study"])
        except Exception:
            pass

    for label, fn in builders:
        rep = fn(raw_map, fund_map, sector_map, updated_ist, "EOD FINAL")
        subc = rep.get("subcategory", "")
        if isinstance(rep.get("study"), dict) and rep["study"].get("trades", 0) == 0 and subc in prev_studies:
            p_path, saved_st = prev_studies[subc]
            rep["study"] = saved_st
            with open(p_path, "w", encoding="utf-8") as f_out:
                json.dump(rep, f_out, indent=2)
        s = rep["summary"]
        print(f"{label:22s} | Total: {s['total']:3d} | Near: {s['near_breakout']:3d} | Fresh: {s['fresh_breakout']:3d}")

    build_pattern_ledger(raw_map, updated_ist)
    print("PATTERN LEDGER UPDATED")
    run_ipo_base_scan(ohlcv_2y=raw_map, fund_cache=fund_map, sector_cache=sector_map)

if __name__ == "__main__":
    main()