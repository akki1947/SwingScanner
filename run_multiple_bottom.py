#!/usr/bin/env python3
import argparse
from datetime import datetime, timezone, timedelta
from config import MIN_PRICE_INR, MIN_TURNOVER_INR
from universe import get_nifty500_map
from fetcher import fetch_batches
from fundamentals import fetch_fundamentals
from indicators import compute_indicators
from multiple_bottom import build_multiple_bottom_report


def main():
    parser = argparse.ArgumentParser(description="Isolated Multiple Bottom End-of-Day Scanner")
    parser.add_argument("--limit", type=int, default=0, help="Limit stock count for quick local check")
    args = parser.parse_args()

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    sector_map = get_nifty500_map()
    all_symbols = list(sector_map.keys())
    symbols = all_symbols[: args.limit] if args.limit > 0 else all_symbols

    raw_map = fetch_batches(symbols, period="2y")
    processed = {
        sym: compute_indicators(df, MIN_PRICE_INR, MIN_TURNOVER_INR, vol_scale=1.0)
        for sym, df in raw_map.items()
    }
    fund_map = fetch_fundamentals(list(processed.keys()))
    report = build_multiple_bottom_report(
        processed,
        fund_map,
        sector_map,
        now_ist.strftime("%d %b %Y, %I:%M %p IST"),
        "EOD FINAL",
    )
    s = report["summary"]
    print(f"MULTIPLE BOTTOM UPDATED | Total: {s['total']} | Near Breakout: {s['near_breakout']} | Fresh Breakout: {s['fresh_breakout']}")


if __name__ == "__main__":
    main()