#!/usr/bin/env python3
import argparse
import json
import os
from datetime import datetime, timezone, timedelta
from config import NSE_UNIVERSE, MIN_PRICE_INR, MIN_TURNOVER_INR
from fetcher import fetch_batches
from fundamentals import fetch_fundamentals
from indicators import compute_indicators
from engine import get_market_pulse, scan_multi_horizon, run_multi_backtest

def main():
    parser = argparse.ArgumentParser(description="NSE/BSE Multi-Horizon Swing & Positional Screener")
    parser.add_argument("--limit", type=int, default=0, help="Limit tickers for fast local test")
    args = parser.parse_args()

    tickers = NSE_UNIVERSE[: args.limit] if args.limit > 0 else NSE_UNIVERSE
    print(f"Step 1/3: Fetching Nifty 50 pulse + {len(tickers)} NSE/BSE stocks...")
    raw_map = fetch_batches(["^NSEI"] + tickers, period="2y")
    nifty_df = raw_map.pop("^NSEI", None)

    print("Step 2/3: Computing multi-horizon price-volume indicators...")
    processed = {
        sym: compute_indicators(df, MIN_PRICE_INR, MIN_TURNOVER_INR)
        for sym, df in raw_map.items()
    }

    print("Step 3/3: Evaluating cached fundamental quality & ranking 10%+ setups...")
    fund_map = fetch_fundamentals(list(processed.keys()))
    pulse = get_market_pulse(nifty_df)
    signals_by_horizon = scan_multi_horizon(processed, fund_map, nifty_df)
    backtest_by_horizon = run_multi_backtest(processed, nifty_df)

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")

    payload = {
        "updated_ist": now_ist,
        "scanned": len(processed),
        "pulse": pulse,
        "backtest": backtest_by_horizon,
        "signals": signals_by_horizon,
    }

    os.makedirs("public", exist_ok=True)
    with open("public/results.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    s_cnt = len(signals_by_horizon["SWING"])
    m_cnt = len(signals_by_horizon["MONTHLY"])
    p_cnt = len(signals_by_horizon["POSITIONAL"])
    print(f"BUILD SUCCESS | Scanned: {payload['scanned']} | Pulse: {pulse['status']} | Swing: {s_cnt} | 1M: {m_cnt} | 3M: {p_cnt}")

if __name__ == "__main__":
    main()
