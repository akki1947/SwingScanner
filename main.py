#!/usr/bin/env python3
import argparse
import json
import os
from datetime import datetime, timezone, timedelta
from config import NSE_UNIVERSE, MIN_PRICE_INR, MIN_TURNOVER_INR
from fetcher import fetch_batches
from indicators import compute_indicators
from engine import scan_signals, run_backtest


def main():
    parser = argparse.ArgumentParser(description="NSE/BSE Swing Screener")
    parser.add_argument("--limit", type=int, default=0, help="Limit tickers for fast local build check")
    args = parser.parse_args()

    tickers = NSE_UNIVERSE[: args.limit] if args.limit > 0 else NSE_UNIVERSE
    print(f"Fetching {len(tickers)} NSE/BSE symbols in rate-limited batches...")
    raw_map = fetch_batches(tickers, period="2y")

    processed = {
        sym: compute_indicators(df, MIN_PRICE_INR, MIN_TURNOVER_INR)
        for sym, df in raw_map.items()
    }

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")

    payload = {
        "updated_ist": now_ist,
        "scanned": len(processed),
        "backtest": run_backtest(processed),
        "signals": scan_signals(processed),
    }

    os.makedirs("public", exist_ok=True)
    with open("public/results.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"BUILD SUCCESS | Scanned: {payload['scanned']} | Qualifying Setups: {len(payload['signals'])}")


if __name__ == "__main__":
    main()
