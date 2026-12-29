import socket
socket.setdefaulttimeout(20)

import csv
import io
import json
import os
import pickle
import random
import time
from datetime import datetime, timezone, timedelta

import numpy as np
import pandas as pd
import requests
import logging
import yfinance as yf
logging.getLogger('yfinance').setLevel(logging.CRITICAL)

IST = timezone(timedelta(hours=5, minutes=30))

ROUND_TRIP_COST = 0.0045
MIN_PRICE_INR = 100.0
MIN_TURNOVER_INR = 20000000.0
MIN_MCAP_CR = 3000.0
MAX_OPEN_GAP = 0.025
HOLD_DAYS = 25
STOP_LOSS_PCT = 0.055
TARGET_MULT = 2.0

NSE_HOME_URL = "https://www.nseindia.com/"
NSE_EQUITY_LIST_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
LISTING_CACHE_FILE = "nse_ipo_listings_cache.json"
OHLCV_2Y_CACHE = "ohlcv_cache.pkl"
OHLCV_5Y_CACHE = "ohlcv_5y_cache.pkl"
FUND_CACHE_FILE = "fund_cache.json"
SECTOR_CACHE_FILE = "nifty500_sector_cache.json"
OUTPUT_JSON_FILE = os.path.join("public", "ipo_base_data.json")


def load_json_safe(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json_ascii(path, payload):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=True, indent=2)


def parse_equity_csv_text(csv_text):
    parsed = {}
    reader = csv.DictReader(io.StringIO(csv_text))
    for row in reader:
        sym = (row.get("SYMBOL") or "").strip().upper()
        series = (row.get(" SERIES") or row.get("SERIES") or "").strip().upper()
        dt_str = (row.get(" DATE OF LISTING") or row.get("DATE OF LISTING") or "").strip()
        if sym and (series == "EQ" or sym in IPO_2026_ISSUE_PRICES) and dt_str:
            for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y"):
                try:
                    dt = datetime.strptime(dt_str, fmt)
                    parsed[sym] = dt.strftime("%Y-%m-%d")
                    break
                except ValueError:
                    continue
    return parsed

def fetch_nse_listing_dates(force_refresh=False):
    cached = load_json_safe(LISTING_CACHE_FILE, {})
    now_ts = time.time()

    if os.path.exists("EQUITY_L.csv"):
        csv_age = now_ts - os.path.getmtime("EQUITY_L.csv")
        if csv_age < 86400 or not force_refresh:
            try:
                with open("EQUITY_L.csv", "r", encoding="utf-8", errors="ignore") as f:
                    local_parsed = parse_equity_csv_text(f.read())
                if local_parsed:
                    save_json_ascii(LISTING_CACHE_FILE, {"_fetched_at": now_ts, "listings": local_parsed})
                    return local_parsed
            except Exception:
                pass

    host_main = "www." + "nseindia" + ".com"
    host_arch = "nsearchives." + "nseindia" + ".com"
    prime_url = "https://" + host_main + "/market-data/new-listings"
    csv_url = "https://" + host_arch + "/content/equities/EQUITY_L.csv"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": prime_url,
    }
    listings = cached.get("listings", {})
    try:
        sess = requests.Session()
        sess.get(prime_url, headers=headers, timeout=10)
        resp = sess.get(csv_url, headers=headers, timeout=15)
        if resp.status_code == 200 and "SYMBOL" in resp.text:
            parsed = parse_equity_csv_text(resp.text)
            if parsed:
                listings = parsed
                with open("EQUITY_L.csv", "w", encoding="utf-8") as cf:
                    cf.write(resp.text)
                save_json_ascii(LISTING_CACHE_FILE, {"_fetched_at": now_ts, "listings": listings})
    except Exception:
        pass
    return listings

def load_pickle_cache(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "rb") as f:
            return pickle.load(f)
    except Exception:
        return {}


def normalize_df(df):
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return None
    cols = {c.lower(): c for c in df.columns}
    req = ["open", "high", "low", "close", "volume"]
    if not all(k in cols for k in req):
        return None
    out = df[[cols["open"], cols["high"], cols["low"], cols["close"], cols["volume"]]].copy()
    out.columns = ["Open", "High", "Low", "Close", "Volume"]
    out = out.dropna()
    return out if len(out) >= 3 else None


def check_institutional_gates(sym, df, fund_map, apply_strict=True):
    close = float(df["Close"].iloc[-1])
    if apply_strict and close < MIN_PRICE_INR:
        return False, "Price < Rs 100"

    lookback = min(len(df), 10)
    avg_turnover = float((df["Close"].iloc[-lookback:] * df["Volume"].iloc[-lookback:]).mean())
    if apply_strict and avg_turnover < MIN_TURNOVER_INR:
        return False, "Turnover < Rs 2 Cr"

    finfo = fund_map.get(sym) or fund_map.get(f"{sym}.NS") or {}
    mcap = float(finfo.get("market_cap_cr", finfo.get("mcap_cr", 0)) or 0)
    passed_flag = finfo.get("passed")
    verdict = str(finfo.get("verdict", finfo.get("status", "PASS"))).upper()

    if apply_strict and mcap > 0 and mcap < MIN_MCAP_CR:
        return False, "MCap < Rs 3000 Cr"
    if apply_strict and finfo:
        if passed_flag is False or verdict not in ("PASS", "STRONG", "OK", ""):
            return False, f"Fund {verdict}"

    return True, "OK"


IPO_2026_ISSUE_PRICES = {
    "ANJALILAB": 539.0, "APPLCONTNR": 819.0, "HOTELPOLO": 268.0, "CARLINDIA": 425.0,
    "UJINPHARMA": 153.0, "SILLVERTON": 72.0, "SVATANTRA": 110.0, "ATOMBERG": 127.0,
    "PRISMOYO": 13.0, "LALBABA": 422.0, "FIBE": 179.0, "INCRDFIN": 130.0,
    "VERITASFIN": 351.0, "MILEGEARS": 222.0, "MEHTAHITEC": 240.0, "GUJVICTORY": 152.0,
    "TMCINDIA": 642.0, "INTEGRIS": 473.0, "TRAVELPLUS": 175.0, "ENCUBE": 657.0,
    "SWARA": 111.0, "MONOMARK": 65.0, "MATANGI": 172.0, "FOODLINK": 191.0,
    "MAHACOAL": 136.0, "CRYSTALCP": 272.0, "MKJEWELS": 162.0, "SFCTECH": 330.0,
    "BLSPOLY": 150.0, "EDELALTS": 1665.0, "JPL": 1119.0, "PARASHLTH": 693.0,
    "ZETWERK": 151.0, "BONFIG": 586.0, "SMT": 344.0, "TONBO": 700.0,
    "FUSIONCX": 289.0, "HDFIRE": 271.0, "VNL": 220.0, "SHAHINVEST": 167.0,
    "SRIT": 130.0, "GERMAN": 139.0, "RUNWALENTR": 305.0, "ORIENTCABL": 272.0,
    "ACEVECTOR": 32.0, "AONESTEELS": 405.0, "MONEYVIEW": 34.0, "ADROITIND": 134.0,
    "ELEVATE": 362.0, "ARMEE": 375.0, "SWASTIKAIN": 185.0, "VARMORA": 148.0,
    "SONA": 99.0, "JSIPL": 93.0, "HEROMOTORS": 84.0, "SSRETAIL": 424.0,
    "MANIKA": 43.0, "VEEGALAND": 140.0, "RENTOMOJO": 404.0, "STEAMHOUSE": 81.0,
    "LCCPROJECT": 146.0, "KARAMTARA": 254.0, "ARCIL": 139.0, "MPIMANIPAL": 339.0,
    "GLASSWALL": 182.0, "KANOHAR": 632.0, "PRASOLCHEM": 676.0, "PRANAV": 124.0,
    "DEEPA": 177.0, "PERNIASPOP": 575.0, "ESDS": 429.0, "PRIORITY": 200.0,
    "LUMINO": 82.0, "ANNU": 99.0, "SYMBIOTEC": 988.0, "SKYWAYS": 138.0,
    "HTEL": 53.0, "AUGMONT": 788.0, "TEMPSENS": 300.0, "GAJA": 160.0,
    "SUNSHINE": 360.0, "SHANKESH": 93.0, "LALITHAA": 201.0, "HORIZONIND": 60.0,
    "BLEL": 285.0, "SHIPROCKET": 97.0, "MILKYMIST": 140.0, "DHOOTTRANS": 871.0,
    "MOLBIO": 807.0, "TECHNOCRAF": 212.0, "LEAP": 159.0, "ARDEE": 53.0,
    "JNPR": 225.0, "MVELECTRO": 425.0, "MANIPALHOS": 590.0, "LCL": 425.0,
    "INDOMIM": 485.0, "XTRANET": 127.0, "CMLL": 424.0, "ALPINETEX": 105.0,
    "SBIFUNDS": 574.0, "LASERPOWER": 214.0, "KUSUMGAR": 419.0, "KNACK": 170.0,
    "AASTHA": 136.0, "CSM": 113.0, "RAMBHAJO": 138.0, "CORDELIA": 808.0,
    "TURTLEMINT": 152.0, "HEXAGON": 45.0, "CMRGREEN": 192.0, "KISSHT": 171.0,
    "OMPOWER": 175.0, "SAIPARENT": 392.0, "AMIRCHAND": 212.0, "POWERICA": 395.0,
    "CMPDI": 172.0, "GSPCROP": 320.0, "INNOVISION": 519.0, "RSL": 122.0,
    "SEDEMAC": 1352.0, "OMNI": 227.0, "PNGSREVA": 386.0, "SRTL": 104.0,
    "CLEANMAX": 1053.0, "GAUDIUMIVF": 79.0, "AYE": 129.0, "FRACTAL": 900.0,
    "SHADOWFAX": 124.0, "AMAGI": 361.0, "BHARATCOAL": 23.0
}

def evaluate_ipo_base(df, listing_days, timeframe="1D", allow_deep=False):
    n = len(df)
    if n < 1:
        return None
    if not allow_deep and n < 5:
        return None

    highs = df["High"].values
    lows = df["Low"].values
    closes = df["Close"].values
    volumes = df["Volume"].values

    curr_close = float(closes[-1])
    curr_vol = float(volumes[-1])
    prior_ath = float(np.max(highs[:-1])) if n > 1 else float(highs[-1])
    base_low = float(np.min(lows[1:])) if n > 1 else float(lows[-1])

    if prior_ath <= 0:
        return None

    base_depth_pct = ((curr_close - prior_ath) / prior_ath) * 100.0
    max_drawdown_pct = ((base_low - prior_ath) / prior_ath) * 100.0

    if not allow_deep and max_drawdown_pct < -15.0:
        return None

    init_vol = float(np.mean(volumes[:min(3, n)]))
    dry_vol = float(np.mean(volumes[-min(4, n):-1])) if n > 3 else float(np.mean(volumes))
    vol_ratio = (dry_vol / init_vol) if init_vol > 0 else 1.0
    avg_vol_10 = float(np.mean(volumes[-min(10, n):]))
    breakout_vol_mult = (curr_vol / avg_vol_10) if avg_vol_10 > 0 else 1.0

    ema10 = float(pd.Series(closes).ewm(span=10, adjust=False).mean().iloc[-1])
    dist_to_pivot_pct = ((curr_close - prior_ath) / prior_ath) * 100.0

    if n < 5 and allow_deep:
        status = "NEW_LISTING"
    elif curr_close < base_low * 0.985:
        status = "FAILED"
    elif (
        n >= 10
        and curr_close > prior_ath
        and curr_close > ema10
        and vol_ratio <= 0.65
        and breakout_vol_mult >= 1.50
    ):
        status = "BREAKING_OUT"
    elif dist_to_pivot_pct >= -3.5 and vol_ratio <= 0.75 and curr_close >= ema10 * 0.99:
        status = "READY"
    elif n >= 5 and (base_depth_pct >= -15.0 if allow_deep else max_drawdown_pct >= -15.0):
        status = "FORMING"
    elif allow_deep:
        status = "WATCHLIST"
    else:
        return None

    stop_price = round(max(base_low * 0.99, curr_close * (1.0 - STOP_LOSS_PCT)), 2)
    risk = max(curr_close - stop_price, curr_close * 0.03)
    target_price = round(curr_close + risk * TARGET_MULT, 2)

    return {
        "status": status, "action_flag": ("BUY" if status in ("BREAKING_OUT", "READY") else ("WATCH" if status in ("FORMING", "NEW_LISTING") else "AVOID")),
        "timeframe": timeframe,
        "listing_days": int(listing_days),
        "close": round(curr_close, 2),
        "pivot": round(prior_ath, 2),
        "base_depth_pct": round(base_depth_pct, 1),
        "max_dd_pct": round(max_drawdown_pct, 1),
        "vol_contraction": round(vol_ratio, 2),
        "vol_mult": round(breakout_vol_mult, 2),
        "stop": stop_price,
        "target": target_price,
    }

def fetch_bars_chunked(symbols, period="3mo", interval="1d", chunk_size=25):
    out = {}
    if not symbols:
        return out
    unique_syms = list(dict.fromkeys(symbols))
    for sym in unique_syms:
        try:
            tkr = yf.Ticker(f"{sym}.NS")
            raw = tkr.history(period=period, interval=interval, timeout=5)
            df = normalize_df(raw)
            if df is not None:
                out[sym] = df
        except BaseException:
            continue
    return out

def run_ipo_base_scan(ohlcv_2y=None, ohlcv_5y=None, fund_cache=None, sector_cache=None):
    now_ist = datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")
    listings = fetch_nse_listing_dates()
    cache_2y = ohlcv_2y if ohlcv_2y is not None else load_pickle_cache(OHLCV_2Y_CACHE)
    cache_5y = ohlcv_5y if ohlcv_5y is not None else load_pickle_cache(OHLCV_5Y_CACHE)
    fund_map = fund_cache if fund_cache is not None else load_json_safe(FUND_CACHE_FILE, {})
    sector_map = sector_cache if sector_cache is not None else load_json_safe(SECTOR_CACHE_FILE, {})

    existing_payload = load_json_safe(OUTPUT_JSON_FILE, {})
    today_dt = datetime.now(IST).date()

    sym_dfs = {}
    for raw_key, raw_df in cache_2y.items():
        if raw_key == "^NSEI":
            continue
        sym = raw_key.replace(".NS", "").upper()
        df = normalize_df(raw_df)
        if df is not None:
            sym_dfs[sym] = df

    candidate_dates = {}
    for sym, list_str in listings.items():
        try:
            ld = datetime.strptime(list_str, "%Y-%m-%d").date()
            cd = (today_dt - ld).days
            if 0 <= cd <= 365:
                candidate_dates[sym] = (list_str, cd)
        except ValueError:
            continue

    for sym, df in sym_dfs.items():
        if sym not in candidate_dates and len(df) < 250:
            list_str = str(df.index[0])[:10]
            try:
                ld = datetime.strptime(list_str, "%Y-%m-%d").date()
                cd = (today_dt - ld).days
                if 0 <= cd <= 365:
                    candidate_dates[sym] = (list_str, cd)
            except ValueError:
                continue

    ipo_cache_file = "ipo_new_ohlcv_cache.pkl"
    ipo_disk = {}
    if os.path.exists(ipo_cache_file) and (time.time() - os.path.getmtime(ipo_cache_file) < 14400):
        ipo_disk = load_pickle_cache(ipo_cache_file)
    sym_dfs.update(ipo_disk)

    missing_recent = [s for s, (_, cd) in candidate_dates.items() if cd <= 62 and s not in sym_dfs and (s in IPO_2026_ISSUE_PRICES or s in sector_map)]
    missing_young = [s for s, (_, cd) in candidate_dates.items() if cd > 62 and s not in sym_dfs and (s in IPO_2026_ISSUE_PRICES or s in sector_map)]
    to_fetch_1d = missing_recent + missing_young
    if to_fetch_1d:
        print(f"[IPO Base] Indexed {len(listings)} NSE stocks | Fetching {len(to_fetch_1d)} new IPOs...")
        fetched_new = fetch_bars_chunked(to_fetch_1d, period="1y", interval="1d", chunk_size=25)
        sym_dfs.update(fetched_new)
        ipo_disk.update(fetched_new)
        try:
            with open(ipo_cache_file, "wb") as pf:
                pickle.dump(ipo_disk, pf)
        except Exception:
            pass

    recent_1d = []
    young_ipos = []
    recent_syms_for_1h = []

    for sym, (list_str, cal_days) in candidate_dates.items():
        df = sym_dfs.get(sym)
        post_df = df[df.index.strftime("%Y-%m-%d") >= list_str] if df is not None else None
        issue_px = float(IPO_2026_ISSUE_PRICES.get(sym, 0.0))

        sector = sector_map.get(sym) or sector_map.get(f"{sym}.NS") or "NSE Mainboard"
        if isinstance(sector, dict):
            sector = sector.get("sector", "NSE Mainboard")

        if post_df is None or len(post_df) < 1:
            if issue_px <= 0:
                continue
            est_days = max(1, int(round(cal_days * 5.0 / 7.0)))
            record = {
                "symbol": sym,
                "sector": sector,
                "listing_date": list_str,
                "listing_days": est_days,
                "calendar_days": cal_days,
                "close": round(issue_px, 2),
                "institutional_pass": issue_px >= MIN_PRICE_INR,
                "gate_note": "NSE Issue Price",
                "status": "NEW_LISTING",
                "action_flag": "WATCH",
                "base_depth_pct": 0.0,
                "pivot": round(issue_px, 2),
                "stop": round(issue_px * (1.0 - STOP_LOSS_PCT), 2),
                "target": round(issue_px * (1.0 + STOP_LOSS_PCT * TARGET_MULT), 2),
                "vol_contraction": 1.0,
                "issue_price": round(issue_px, 2),
                "issue_gain_pct": 0.0,
            }
            if cal_days <= 62:
                recent_1d.append(record)
            else:
                young_ipos.append(record)
            continue

        trading_days = len(post_df)
        ok_strict, gate_msg = check_institutional_gates(sym, post_df, fund_map, apply_strict=True)
        setup = evaluate_ipo_base(post_df, listing_days=trading_days, timeframe="1D", allow_deep=True)
        if not setup:
            continue

        curr_c = round(float(post_df["Close"].iloc[-1]), 2)
        gain_pct = round(((curr_c - issue_px) / issue_px) * 100.0, 1) if issue_px > 0 else None
        act_flag = "AVOID" if (not ok_strict and setup["status"] in ("FAILED", "WATCHLIST")) else setup.get("action_flag", "WATCH")

        record = {
            "symbol": sym,
            "sector": sector,
            "listing_date": list_str,
            "listing_days": trading_days,
            "calendar_days": cal_days,
            "close": curr_c,
            "institutional_pass": ok_strict,
            "gate_note": gate_msg,
            "status": setup["status"],
            "action_flag": act_flag,
            "base_depth_pct": setup["base_depth_pct"],
            "pivot": setup["pivot"],
            "stop": setup["stop"],
            "target": setup["target"],
            "vol_contraction": setup["vol_contraction"],
            "issue_price": round(issue_px, 2),
            "issue_gain_pct": gain_pct,
        }

        if cal_days <= 62:
            recent_syms_for_1h.append(sym)
            recent_1d.append(record)
        else:
            young_ipos.append(record)
    bars_1h = fetch_bars_chunked(recent_syms_for_1h, period="1mo", interval="60m")
    recent_1h = []
    for item in recent_1d:
        sym = item["symbol"]
        df_1h = bars_1h.get(sym)
        if df_1h is not None:
            s1h = evaluate_ipo_base(df_1h, listing_days=item["listing_days"], timeframe="1H")
            if s1h:
                copy_item = dict(item)
                copy_item.update({
                    "status": s1h["status"],
                    "base_depth_pct": s1h["base_depth_pct"],
                    "pivot": s1h["pivot"],
                    "stop": s1h["stop"],
                    "target": s1h["target"],
                    "vol_contraction": s1h["vol_contraction"],
                })
                recent_1h.append(copy_item)

    status_rank = {"BREAKING_OUT": 0, "READY": 1, "FORMING": 2, "FAILED": 3}
    recent_1d.sort(key=lambda x: (status_rank.get(x["status"], 9), x["listing_days"]))
    recent_1h.sort(key=lambda x: (status_rank.get(x["status"], 9), x["listing_days"]))
    young_ipos.sort(key=lambda x: (status_rank.get(x["status"], 9), x["listing_days"]))

    payload = {
        "updated_at": now_ist,
        "source": "NSE EQUITY_L.csv + SwingScreener OHLCV",
        "universe_counts": {
            "total_listings_indexed": len(listings),
            "recent_ipo_2m": len(recent_1d),
            "young_ipo_12m": len(young_ipos),
        },
        "recent_1d": recent_1d,
        "recent_1h": recent_1h,
        "young_ipos": young_ipos,
        "backtest": {},
    }
    save_json_ascii(OUTPUT_JSON_FILE, payload)
    print(
        f"[IPO Base] Updated {now_ist} | Indexed: {len(listings)} | Recent 1D: {len(recent_1d)} | "
        f"Recent 1H: {len(recent_1h)} | Young IPOs: {len(young_ipos)} | "
        f"BUY: {sum(1 for x in recent_1d + young_ipos if x.get('action_flag') == 'BUY')} | "
        f"WATCH: {sum(1 for x in recent_1d + young_ipos if x.get('action_flag') == 'WATCH')}"
    )
    return payload

if __name__ == "__main__":
    run_ipo_base_scan()
