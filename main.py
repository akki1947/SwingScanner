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
    print(f"Fetching Nifty 50 benchmark + {len(tickers)} NSE/BSE symbols...")
    raw_map = fetch_batches(["^NSEI"] + tickers, period="2y")
    nifty_df = raw_map.pop("^NSEI", None)

    processed = {
        sym: compute_indicators(df, MIN_PRICE_INR, MIN_TURNOVER_INR)
        for sym, df in raw_map.items()
    }

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")

    payload = {
        "updated_ist": now_ist,
        "scanned": len(processed),
        "regime_bullish": bool(nifty_df["Close"].iloc[-1] > nifty_df["Close"].rolling(50).mean().iloc[-1]) if nifty_df is not None else True,
        "backtest": run_backtest(processed, nifty_df),
        "signals": scan_signals(processed, nifty_df),
    }

    os.makedirs("public", exist_ok=True)
    with open("public/results.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"BUILD SUCCESS | Scanned: {payload['scanned']} | Regime Bullish: {payload['regime_bullish']} | Setups: {len(payload['signals'])}")

if __name__ == "__main__":
    main()
