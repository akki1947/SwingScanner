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
from sectors import SECTOR_INDICES, compute_sector_heatmap, compute_sector_race, compute_sector_inflection
from engine import get_market_pulse, scan_multi_horizon, run_multi_backtest
from notifier import dispatch_alerts
from tracker import update_ledger
from breadth import compute_breadth
from industry_pulse import compute_industry_pulse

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

def build_market_bubbles(nifty_df, raw_map: dict) -> list[dict]:
    import math
    fx_df = raw_map.pop("USDINR=X", None)
    fx_c = None
    if fx_df is not None and "Close" in fx_df.columns:
        s_fx = fx_df["Close"].dropna()
        if len(s_fx) >= 12:
            s_fx.index = s_fx.index.normalize()
            fx_c = s_fx[~s_fx.index.duplicated(keep="last")]
    oz_to_g = 31.1034768 / 1.0918

    specs = [
        ("^NSEI", "NIFTY 50", "INDEX", "Rs ", "", False, 1.0),
        ("^BSESN", "SENSEX", "INDEX", "Rs ", "", False, 1.0),
        ("^INDIAVIX", "INDIA VIX", "VOLATILITY", "", "", True, 1.0),
        ("GC=F", "GOLD (10g)", "COMMODITY", "Rs ", "/10g", False, 10.0 / oz_to_g),
        ("SI=F", "SILVER (1kg)", "COMMODITY", "Rs ", "/kg", False, 1000.0 / oz_to_g),
        ("^CNX100", "NIFTY 100", "BROAD", "Rs ", "", False, 1.0),
        ("^CNX200", "NIFTY 200", "BROAD", "Rs ", "", False, 1.0),
        ("^CRSLDX", "NIFTY 500", "BROAD", "Rs ", "", False, 1.0),
        ("^NSEMDCP50", "NIFTY Mid 50", "BROAD", "Rs ", "", False, 1.0),
        ("^NSMIDCP", "NIFTY Mid 100", "BROAD", "Rs ", "", False, 1.0),
        ("^CNXCONSUM", "NIFTY Consump", "SECTOR", "Rs ", "", False, 1.0),
        ("^NSEBANK", "NIFTY Bank", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXIT", "NIFTY IT", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXPHARMA", "NIFTY Pharma", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXAUTO", "NIFTY Auto", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXFMCG", "NIFTY FMCG", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXMETAL", "NIFTY Metal", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXENERGY", "NIFTY Energy", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXREALTY", "NIFTY Realty", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXINFRA", "NIFTY Infra", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXPSUBANK", "NIFTY PSU Bk", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXPSE", "NIFTY PSE", "SECTOR", "Rs ", "", False, 1.0),
        ("^CNXMNC", "NIFTY MNC", "SECTOR", "Rs ", "", False, 1.0),
    ]
    out = []
    for sym, label, cat, prefix, unit, inv, factor in specs:
        df = nifty_df if sym == "^NSEI" else raw_map.get(sym)
        if df is None or len(df) < 12 or "Close" not in df.columns:
            continue
        c = df["Close"].dropna()
        if len(c) < 12:
            continue
        if sym in ("GC=F", "SI=F"):
            if fx_c is not None:
                c_norm = c.copy()
                c_norm.index = c_norm.index.normalize()
                aligned_fx = fx_c.reindex(c_norm.index).ffill().bfill()
                if aligned_fx.isna().any():
                    aligned_fx = float(fx_c.iloc[-1])
                c = c_norm * aligned_fx * factor
            else:
                c = c * 85.0 * factor
        last = float(c.iloc[-1])
        prev1 = float(c.iloc[-2])
        prev10 = float(c.iloc[-11])
        if not (math.isfinite(last) and math.isfinite(prev1) and prev1 > 0):
            continue
        d1 = ((last / prev1) - 1.0) * 100.0
        d10 = ((last / prev10) - 1.0) * 100.0 if (math.isfinite(prev10) and prev10 > 0) else d1
        out.append({
            "symbol": sym,
            "name": label,
            "category": cat,
            "prefix": prefix,
            "unit": unit,
            "invert": inv,
            "price": round(last, 2),
            "pct_1d": round(d1, 2),
            "pct_10d": round(d10, 2),
        })
    for sym in ("^BSESN", "^INDIAVIX", "GC=F", "SI=F", "^CNX100", "^CNX200", "^CRSLDX", "^NSEMDCP50", "^NSMIDCP", "^CNXCONSUM"):
        raw_map.pop(sym, None)
    return out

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
    macro_syms = ["^BSESN", "^INDIAVIX", "GC=F", "SI=F", "USDINR=X", "^CNX100", "^CNX200", "^CRSLDX", "^NSEMDCP50", "^NSMIDCP", "^CNXCONSUM"]
    benchmarks = ["^NSEI"] + macro_syms + list(SECTOR_INDICES.keys())

    print(f"Step 1/3: Fetching Nifty 50 + 9 NSE Sectors + {len(tickers)}/{len(full_universe)} stocks [{session_mode}]...")
    raw_map = fetch_batches(benchmarks + tickers, period="2y")
    if args.limit == 0 and raw_map:
        with open("ohlcv_cache.pkl", "wb") as f:
            pickle.dump(raw_map, f)
    nifty_df = raw_map.pop("^NSEI", None)
    market_bubbles = build_market_bubbles(nifty_df, raw_map)
    compute_sector_race(raw_map, nifty_df, now_ist.strftime("%d %b %Y, %I:%M %p IST"), session_mode)
    compute_sector_inflection(raw_map, nifty_df, now_ist.strftime("%d %b %Y, %I:%M %p IST"), session_mode)
    sector_heatmap = compute_sector_heatmap(raw_map, nifty_df)

    print(f"Step 2/3: Computing indicators (Volume Scale: {vol_scale}x)...")
    processed = {
        sym: compute_indicators(df, MIN_PRICE_INR, MIN_TURNOVER_INR, vol_scale=vol_scale, nifty_df=nifty_df)
        for sym, df in raw_map.items()
    }

    print("Step 3/3: Evaluating cached fundamentals & ranking 10%+ setups...")
    fund_map = fetch_fundamentals(list(processed.keys()))
    pulse = get_market_pulse(nifty_df)
    signals_by_horizon = scan_multi_horizon(processed, fund_map, nifty_df, sector_map, sector_heatmap)
    bt_processed = processed
    bt_nifty = nifty_df
    if os.path.exists("ohlcv_5y_cache.pkl"):
        try:
            rm5 = pickle.load(open("ohlcv_5y_cache.pkl", "rb"))
            bt_nifty = rm5.pop("^NSEI", nifty_df)
            bt_processed = {
                s: compute_indicators(d, MIN_PRICE_INR, MIN_TURNOVER_INR, vol_scale=1.0, nifty_df=bt_nifty)
                for s, d in rm5.items()
                if not s.startswith("^") and d is not None and len(d) >= 260
            }
        except Exception:
            bt_processed = processed
    backtest_by_horizon = run_multi_backtest(bt_processed, bt_nifty, fund_map=fund_map)

    payload = {
        "updated_ist": now_ist.strftime("%d %b %Y, %I:%M %p IST"),
        "session_mode": session_mode,
        "scanned": len(processed),
        "pulse": pulse,
        "market_bubbles": market_bubbles,
        "sectors": sector_heatmap,
        "backtest": backtest_by_horizon,
        "signals": signals_by_horizon,
    }

    os.makedirs("public", exist_ok=True)
    with open("public/results.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    ledger = update_ledger(payload, raw_map)
    breadth = compute_breadth(raw_map, sector_map, payload["updated_ist"], session_mode)
    ind_pulse = compute_industry_pulse(raw_map, sector_map, payload["updated_ist"], session_mode)
    print(f"BREADTH UPDATED | Evaluated: {breadth['total_evaluated']} | Nifty 500 > SMA50: {breadth['rows'][0]['pct']['sma50'] if breadth['rows'] else 0}%")
    print(f"LEDGER UPDATED | Total Tracked: {ledger['summary']['ALL']['total']} | Open: {ledger['summary']['ALL']['open']} | Closed: {ledger['summary']['ALL']['closed']}")

    s_cnt = len(signals_by_horizon["SWING"])
    m_cnt = len(signals_by_horizon["MONTHLY"])
    p_cnt = len(signals_by_horizon["POSITIONAL"])
    print(f"BUILD SUCCESS | Sectors: {len(sector_heatmap)} | Scanned: {payload['scanned']} | Swing: {s_cnt} | 1M: {m_cnt} | 3M: {p_cnt}")

if __name__ == "__main__":
    main()

