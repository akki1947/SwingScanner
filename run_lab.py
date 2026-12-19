import socket; socket.setdefaulttimeout(20)
﻿import os
import pickle
import time
from datetime import datetime, timezone, timedelta
from config import MIN_PRICE_INR, MIN_TURNOVER_INR
from universe import get_nifty500_map
from fetcher import fetch_batches
from fundamentals import fetch_fundamentals
from indicators import compute_indicators
from sector_lab import run_sector_lab

CACHE_PKL = "ohlcv_cache.pkl"
now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
sector_map = get_nifty500_map()
tickers = list(sector_map.keys())

if os.path.exists(CACHE_PKL) and (time.time() - os.path.getmtime(CACHE_PKL)) < 6 * 3600:
    print("Step 1/3: Loading cached 2y OHLCV bundle...", flush=True)
    with open(CACHE_PKL, "rb") as f:
        raw_map = pickle.load(f)
else:
    print(f"Step 1/3: Fetching ^NSEI + {len(tickers)} NSE stocks (~2-3 mins)...", flush=True)
    raw_map = fetch_batches(["^NSEI"] + tickers, period="2y")
    with open(CACHE_PKL, "wb") as f:
        pickle.dump(raw_map, f)

nifty_df = raw_map.get("^NSEI")
stocks_only = {k: v for k, v in raw_map.items() if k != "^NSEI"}

print(f"Step 2/3: Computing indicators across {len(stocks_only)} stocks...", flush=True)
processed = {s: compute_indicators(df, MIN_PRICE_INR, MIN_TURNOVER_INR) for s, df in stocks_only.items()}
fund_map = fetch_fundamentals(list(processed.keys()))

print("Step 3/3: Running walk-forward 12M IS vs 12M OOS sector lab...", flush=True)
lab = run_sector_lab(processed, fund_map, nifty_df, sector_map, now_ist.strftime("%d %b %Y, %I:%M %p IST"), "EOD FINAL")
print(f"LAB_OK | Sectors: {len(lab['sectors'])} | Qualified: {lab['qualified_sectors']} | Setups: {len(lab['signals'])}", flush=True)
