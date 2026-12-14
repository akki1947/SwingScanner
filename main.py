#!/usr/bin/env python3
import argparse
import json
import os
from datetime import datetime, timezone, timedelta
from config import MIN_PRICE_INR, MIN_TURNOVER_INR
from universe import get_nifty500_universe
from fetcher import fetch_batches
from fundamentals import fetch_fundamentals
from indicators import compute_indicators
from engine import get_market_pulse, scan_multi_horizon, run_multi_backtest

def get_session_guard(now_ist: datetime) -> tuple[float, str]:
    if now_ist.weekday() >= 5:
        return 1.0, "EOD FINAL"
    mins = now_ist.hour * 60 + now_ist.minute
    open_m, close_m = 9 * 60 + 15, 15 * 60 + 30
    if open_m <= mins < close_m:
        elapsed = max(mins - open_m, 15)
        fraction = max(elapsed / (close_m - open_m), 0.25)
        return round(1.0 / fraction, 2), f"INTRADAY PRO-RATA ({int(fraction * 100)}% session)"
    return 1.0, "EOD FINAL"

def main():
    parser = argparse.ArgumentParser(description="NSE/BSE Nifty 500 Multi-Horizon Screener")
    parser.add_argument("--limit", type=int, default=0, help="Limit tickers for fast local test")
    args = parser.parse_args()

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    vol_scale, session_mode = get_session_guard(now_ist)

    full_universe = get_nifty500_universe()
    tickers = full_universe[: args.limit] if args.limit > 0 else full_universe

    print(f"Step 1/3: Fetching Nifty 50 + {len(tickers)}/{len(full_universe)} NSE stocks [{session_mode}]...")
    raw_map = fetch_batches(["^NSEI"] + tickers, period="2y")
    nifty_df = raw_map.pop("^NSEI", None)

    print(f"Step 2/3: Computing indicators (Volume Scale: {vol_scale}x)...")
    processed = {
        sym: compute_indicators(df, MIN_PRICE_INR, MIN_TURNOVER_INR, vol_scale=vol_scale)
        for sym, df in raw_map.items()
    }

    print("Step 3/3: Evaluating cached fundamentals & ranking 10%+ setups...")
    fund_map = fetch_fundamentals(list(processed.keys()))
    pulse = get_market_pulse(nifty_df)
    signals_by_horizon = scan_multi_horizon(processed, fund_map, nifty_df)
    backtest_by_horizon = run_multi_backtest(processed, nifty_df)

    payload = {
        "updated_ist": now_ist.strftime("%d %b %Y, %I:%M %p IST"),
        "session_mode": session_mode,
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
    print(f"BUILD SUCCESS | Mode: {session_mode} | Universe: {len(full_universe)} | Scanned: {payload['scanned']} | Swing: {s_cnt} | 1M: {m_cnt} | 3M: {p_cnt}")

if __name__ == "__main__":
    main()
