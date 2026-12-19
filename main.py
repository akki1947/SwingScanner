import socket; socket.setdefaulttimeout(20)
#!/usr/bin/env python3
import argparse
import json
import os
import pickle
from datetime import datetime, timezone, timedelta
from config import MIN_PRICE_INR, MIN_TURNOVER_INR
from universe import get_nifty500_map
from fetcher import fetch_batches
from fundamentals import fetch_fundamentals
from indicators import compute_indicators
from sectors import SECTOR_INDICES, compute_sector_heatmap
from engine import get_market_pulse, scan_multi_horizon, run_multi_backtest
from notifier import dispatch_alerts
from tracker import update_ledger
from breadth import compute_breadth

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
    parser.add_argument("--notify", action="store_true", help="Send Telegram & Resend email alerts")
    args = parser.parse_args()

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    vol_scale, session_mode = get_session_guard(now_ist)

    sector_map = get_nifty500_map()
    full_universe = list(sector_map.keys())
    tickers = full_universe[: args.limit] if args.limit > 0 else full_universe
    benchmarks = ["^NSEI"] + list(SECTOR_INDICES.keys())

    print(f"Step 1/3: Fetching Nifty 50 + 9 NSE Sectors + {len(tickers)}/{len(full_universe)} stocks [{session_mode}]...")
    raw_map = fetch_batches(benchmarks + tickers, period="2y")
    if args.limit == 0 and raw_map:
        with open("ohlcv_cache.pkl", "wb") as f:
            pickle.dump(raw_map, f)
    nifty_df = raw_map.pop("^NSEI", None)
    sector_heatmap = compute_sector_heatmap(raw_map, nifty_df)

    print(f"Step 2/3: Computing indicators (Volume Scale: {vol_scale}x)...")
    processed = {
        sym: compute_indicators(df, MIN_PRICE_INR, MIN_TURNOVER_INR, vol_scale=vol_scale, nifty_df=nifty_df)
        for sym, df in raw_map.items()
    }

    print("Step 3/3: Evaluating cached fundamentals & ranking 10%+ setups...")
    fund_map = fetch_fundamentals(list(processed.keys()))
    pulse = get_market_pulse(nifty_df)
    signals_by_horizon = scan_multi_horizon(processed, fund_map, nifty_df, sector_map)
    backtest_by_horizon = run_multi_backtest(processed, nifty_df)

    payload = {
        "updated_ist": now_ist.strftime("%d %b %Y, %I:%M %p IST"),
        "session_mode": session_mode,
        "scanned": len(processed),
        "pulse": pulse,
        "sectors": sector_heatmap,
        "backtest": backtest_by_horizon,
        "signals": signals_by_horizon,
    }

    os.makedirs("public", exist_ok=True)
    with open("public/results.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    ledger = update_ledger(payload, raw_map)
    breadth = compute_breadth(raw_map, sector_map, payload["updated_ist"], session_mode)
    print(f"BREADTH UPDATED | Evaluated: {breadth['total_evaluated']} | Nifty 500 > SMA50: {breadth['rows'][0]['pct']['sma50'] if breadth['rows'] else 0}%")
    print(f"LEDGER UPDATED | Total Tracked: {ledger['summary']['ALL']['total']} | Open: {ledger['summary']['ALL']['open']} | Closed: {ledger['summary']['ALL']['closed']}")

    s_cnt = len(signals_by_horizon["SWING"])
    m_cnt = len(signals_by_horizon["MONTHLY"])
    p_cnt = len(signals_by_horizon["POSITIONAL"])
    print(f"BUILD SUCCESS | Sectors: {len(sector_heatmap)} | Scanned: {payload['scanned']} | Swing: {s_cnt} | 1M: {m_cnt} | 3M: {p_cnt}")

if __name__ == "__main__":
    main()
