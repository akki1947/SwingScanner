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


def parse_equity_csv_text(csv_text, default_type="Main Board"):
    parsed = {}
    reader = csv.DictReader(io.StringIO(csv_text))
    for row in reader:
        sym = (row.get("SYMBOL") or "").strip().upper()
        series = (row.get(" SERIES") or row.get("SERIES") or "").strip().upper()
        dt_str = (row.get(" DATE OF LISTING") or row.get("DATE OF LISTING") or "").strip()
        if sym and (series in ("EQ", "BE", "SM", "ST") or sym in IPO_2026_ISSUE_PRICES) and dt_str:
            ipo_type = "SME" if (default_type == "SME" or series in ("SM", "ST")) else "Main Board"
            for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y"):
                try:
                    dt = datetime.strptime(dt_str, fmt)
                    parsed[sym] = {"date": dt.strftime("%Y-%m-%d"), "ipo_type": ipo_type}
                    break
                except ValueError:
                    continue
    return parsed
def fetch_nse_listing_dates(force_refresh=False):
    cached = load_json_safe(LISTING_CACHE_FILE, {})
    now_ts = time.time()
    if cached and cached.get("listings") and not force_refresh and (now_ts - cached.get("_fetched_at", 0) < 28800):
        sample = next(iter(cached["listings"].values()), {})
        if isinstance(sample, dict) and any(v.get("ipo_type") == "SME" for v in cached["listings"].values()):
            return cached["listings"]

    host_main = "www." + "nseindia" + ".com"
    host_arch = "nsearchives." + "nseindia" + ".com"
    prime_url = "https://" + host_main + "/market-data/new-listings"
    main_csv_url = "https://" + host_arch + "/content/equities/EQUITY_L.csv"
    sme_csv_url = "https://" + host_arch + "/content/equities/SME_EQUITY_L.csv"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": prime_url,
    }
    listings = {}
    if os.path.exists("EQUITY_L.csv"):
        try:
            with open("EQUITY_L.csv", "r", encoding="utf-8", errors="ignore") as f:
                listings.update(parse_equity_csv_text(f.read(), default_type="Main Board"))
        except Exception:
            pass
    if os.path.exists("SME_EQUITY_L.csv"):
        try:
            with open("SME_EQUITY_L.csv", "r", encoding="utf-8", errors="ignore") as f:
                listings.update(parse_equity_csv_text(f.read(), default_type="SME"))
        except Exception:
            pass

    try:
        sess = requests.Session()
        sess.get(prime_url, headers=headers, timeout=10)
        r_main = sess.get(main_csv_url, headers=headers, timeout=15)
        if r_main.status_code == 200 and "SYMBOL" in r_main.text:
            p_main = parse_equity_csv_text(r_main.text, default_type="Main Board")
            if p_main:
                listings.update(p_main)
                with open("EQUITY_L.csv", "w", encoding="utf-8") as cf:
                    cf.write(r_main.text)
        r_sme = sess.get(sme_csv_url, headers=headers, timeout=15)
        if r_sme.status_code == 200 and "SYMBOL" in r_sme.text:
            p_sme = parse_equity_csv_text(r_sme.text, default_type="SME")
            if p_sme:
                listings.update(p_sme)
                with open("SME_EQUITY_L.csv", "w", encoding="utf-8") as sf:
                    sf.write(r_sme.text)
    except Exception:
        pass

    if listings:
        save_json_ascii(LISTING_CACHE_FILE, {"_fetched_at": now_ts, "listings": listings})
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


IPO_SECTOR_OVERRIDES = {
    "ANJALILAB": "Healthcare & Pharma", "UJINPHARMA": "Healthcare & Pharma", "INTEGRIS": "Healthcare & Pharma",
    "ENCUBE": "Healthcare & Pharma", "PARASHLTH": "Healthcare & Pharma", "SMT": "Healthcare & Pharma",
    "SYMBIOTEC": "Healthcare & Pharma", "MOLBIO": "Healthcare & Pharma", "MANIPALHOS": "Healthcare & Pharma",
    "SAIPARENT": "Healthcare & Pharma", "GAUDIUMIVF": "Healthcare & Pharma", "CONCORDBIO": "Healthcare & Pharma",
    "MANKIND": "Healthcare & Pharma", "YATHARTH": "Healthcare & Pharma",
    "SVATANTRA": "Financials", "FIBE": "Financials", "INCRDFIN": "Financials", "VERITASFIN": "Financials",
    "EDELALTS": "Financials", "SHAHINVEST": "Financials", "MONEYVIEW": "Financials", "ARCIL": "Financials",
    "MPIMANIPAL": "Financials", "GAJA": "Financials", "SBIFUNDS": "Financials", "KISSHT": "Financials",
    "AYE": "Financials", "MUTHOOTFIN": "Financials",
    "TRAVELPLUS": "IT & Digital", "PRISMOYO": "IT & Digital", "FUSIONCX": "IT & Digital", "SRIT": "IT & Digital",
    "ACEVECTOR": "IT & Digital", "ARMEE": "IT & Digital", "RENTOMOJO": "IT & Digital", "ESDS": "IT & Digital",
    "SHIPROCKET": "IT & Digital", "XTRANET": "IT & Digital", "CSM": "IT & Digital", "TURTLEMINT": "IT & Digital",
    "FRACTAL": "IT & Digital", "SHADOWFAX": "IT & Digital", "AMAGI": "IT & Digital",
    "APPLCONTNR": "Industrials & Auto", "ATOMBERG": "Industrials & Auto", "LALBABA": "Industrials & Auto",
    "MILEGEARS": "Industrials & Auto", "MEHTAHITEC": "Industrials & Auto", "GUJVICTORY": "Industrials & Auto",
    "TMCINDIA": "Industrials & Auto", "MONOMARK": "Industrials & Auto", "ZETWERK": "Industrials & Auto",
    "BONFIG": "Industrials & Auto", "TONBO": "Industrials & Auto", "HDFIRE": "Industrials & Auto",
    "VNL": "Industrials & Auto", "ADROITIND": "Industrials & Auto", "SWASTIKAIN": "Industrials & Auto",
    "VARMORA": "Industrials & Auto", "JSIPL": "Industrials & Auto", "HEROMOTORS": "Industrials & Auto",
    "MANIKA": "Industrials & Auto", "GLASSWALL": "Industrials & Auto", "KANOHAR": "Industrials & Auto",
    "TEMPSENS": "Industrials & Auto", "BLEL": "Industrials & Auto", "DHOOTTRANS": "Industrials & Auto",
    "TECHNOCRAF": "Industrials & Auto", "LEAP": "Industrials & Auto", "ARDEE": "Industrials & Auto",
    "MVELECTRO": "Industrials & Auto", "LCL": "Industrials & Auto", "INDOMIM": "Industrials & Auto",
    "CMLL": "Industrials & Auto", "LASERPOWER": "Industrials & Auto", "KNACK": "Industrials & Auto",
    "OMPOWER": "Industrials & Auto", "POWERICA": "Industrials & Auto", "INNOVISION": "Industrials & Auto",
    "SEDEMAC": "Industrials & Auto", "OMNI": "Industrials & Auto", "SRTL": "Industrials & Auto",
    "TVSSCS": "Industrials & Auto", "BAHETI": "Industrials & Auto",
    "HOTELPOLO": "Consumer & Retail", "CARLINDIA": "Consumer & Retail", "SWARA": "Consumer & Retail",
    "FOODLINK": "Consumer & Retail", "MKJEWELS": "Consumer & Retail", "SSRETAIL": "Consumer & Retail",
    "DEEPA": "Consumer & Retail", "PERNIASPOP": "Consumer & Retail", "PRIORITY": "Consumer & Retail",
    "SUNSHINE": "Consumer & Retail", "SHANKESH": "Consumer & Retail", "LALITHAA": "Consumer & Retail",
    "MILKYMIST": "Consumer & Retail", "AASTHA": "Consumer & Retail", "RAMBHAJO": "Consumer & Retail",
    "CORDELIA": "Consumer & Retail", "HEXAGON": "Consumer & Retail", "AMIRCHAND": "Consumer & Retail",
    "PNGSREVA": "Consumer & Retail", "DOMS": "Consumer & Retail", "CELLO": "Consumer & Retail",
    "THELEELA": "Consumer & Retail", "VEEGALAND": "Consumer & Retail",
    "SILLVERTON": "Materials & Chemicals", "MATANGI": "Materials & Chemicals", "CRYSTALCP": "Materials & Chemicals",
    "SFCTECH": "Materials & Chemicals", "BLSPOLY": "Materials & Chemicals", "GERMAN": "Materials & Chemicals",
    "AONESTEELS": "Materials & Chemicals", "PRASOLCHEM": "Materials & Chemicals", "LUMINO": "Materials & Chemicals",
    "ALPINETEX": "Materials & Chemicals", "KUSUMGAR": "Materials & Chemicals", "CMRGREEN": "Materials & Chemicals",
    "GSPCROP": "Materials & Chemicals", "RSL": "Materials & Chemicals",
    "MAHACOAL": "Energy, Realty & Infra", "RUNWALENTR": "Energy, Realty & Infra", "ORIENTCABL": "Energy, Realty & Infra",
    "ELEVATE": "Energy, Realty & Infra", "STEAMHOUSE": "Energy, Realty & Infra", "LCCPROJECT": "Energy, Realty & Infra",
    "KARAMTARA": "Energy, Realty & Infra", "PRANAV": "Energy, Realty & Infra", "ANNU": "Energy, Realty & Infra",
    "SKYWAYS": "Energy, Realty & Infra", "AUGMONT": "Energy, Realty & Infra", "HORIZONIND": "Energy, Realty & Infra",
    "JNPR": "Energy, Realty & Infra", "CMPDI": "Energy, Realty & Infra", "CLEANMAX": "Energy, Realty & Infra",
    "BHARATCOAL": "Energy, Realty & Infra", "JPL": "IT & Digital"
}

def resolve_ipo_sector(sym, sector_map):
    s_raw = sector_map.get(sym) or sector_map.get(f"{sym}.NS")
    if isinstance(s_raw, dict):
        s_raw = s_raw.get("sector")
    if s_raw and str(s_raw).strip() not in ("", "Other", "NSE Mainboard"):
        return str(s_raw).strip()
    if sym in IPO_SECTOR_OVERRIDES:
        return IPO_SECTOR_OVERRIDES[sym]
    return "Industrials & Other"

def resolve_cap_category(sym, fund_map, ipo_type, close_px=0.0, avg_turnover=0.0):
    if ipo_type == "SME":
        return "Small Cap"
    finfo = fund_map.get(sym) or fund_map.get(f"{sym}.NS") or {}
    mcap = float(finfo.get("market_cap_cr", finfo.get("mcap_cr", 0)) or 0)
    if mcap >= 20000.0:
        return "Large Cap"
    if mcap >= 5000.0:
        return "Mid Cap"
    if mcap > 0:
        return "Small Cap"
    if avg_turnover >= 500000000.0 or close_px >= 1200.0:
        return "Large Cap"
    if avg_turnover >= 100000000.0 or close_px >= 400.0:
        return "Mid Cap"
    return "Small Cap"

def resolve_cap_category(sym, fund_map, ipo_type, close_px=0.0, avg_turnover=0.0):
    if ipo_type == "SME":
        return "Small Cap"
    finfo = fund_map.get(sym) or fund_map.get(f"{sym}.NS") or {}
    mcap = float(finfo.get("market_cap_cr", finfo.get("mcap_cr", 0)) or 0)
    if mcap >= 20000.0:
        return "Large Cap"
    if mcap >= 5000.0:
        return "Mid Cap"
    if mcap > 0:
        return "Small Cap"
    if avg_turnover >= 500000000.0 or close_px >= 1200.0:
        return "Large Cap"
    if avg_turnover >= 100000000.0 or close_px >= 400.0:
        return "Mid Cap"
    return "Small Cap"

IPO_2026_ISSUE_PRICES = {
    "SAGARDEF": 98.0, "SUPREET": 142.0, "ANJALILAB": 539.0, "APPLCONTNR": 819.0, "HOTELPOLO": 268.0, "CARLINDIA": 425.0,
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

    if listing_days < 5 and allow_deep:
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
    elif n >= 5 and dist_to_pivot_pct >= -3.5 and vol_ratio <= 0.75 and curr_close >= ema10 * 0.99 and curr_close >= float(df["Open"].iloc[-1]):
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

def fetch_bars_chunked(symbols, period="3mo", interval="1d", chunk_size=35):
    out = {}
    if not symbols:
        return out
    unique_syms = list(dict.fromkeys(symbols))
    for idx in range(0, len(unique_syms), chunk_size):
        batch = unique_syms[idx : idx + chunk_size]
        tickers = [f"{s}.NS" for s in batch]
        try:
            raw = yf.download(
                tickers=tickers,
                period=period,
                interval=interval,
                group_by="ticker",
                progress=False,
                threads=True,
                timeout=10,
            )
            if raw is not None and not raw.empty:
                if not isinstance(raw.columns, pd.MultiIndex):
                    df = normalize_df(raw)
                    if df is not None and len(batch) == 1:
                        out[batch[0]] = df
                else:
                    lvl0 = set(raw.columns.get_level_values(0))
                    lvl1 = set(raw.columns.get_level_values(1))
                    for sym in batch:
                        t = f"{sym}.NS"
                        sub_df = raw[t] if t in lvl0 else (raw.xs(t, level=1, axis=1) if t in lvl1 else None)
                        df = normalize_df(sub_df)
                        if df is not None:
                            out[sym] = df
        except BaseException:
            pass
    return out

def fetch_nse_historical_bars(symbols, days_back=None):
    if days_back is None: days_back = 45 if os.getenv("GITHUB_ACTIONS") == "true" else 365
    out = {}
    if not symbols:
        return out
    from concurrent.futures import ThreadPoolExecutor, as_completed
    target_set = set(symbols)
    host_main = "www." + "nseindia" + ".com"
    host_arch = "nsearchives." + "nseindia" + ".com"
    prime_url = "https://" + host_main + "/market-data/new-listings"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Referer": prime_url,
    }
    now_ist_dt = datetime.now(IST)
    dates_to_fetch = []
    for back in range(0, days_back):
        dt = now_ist_dt - timedelta(days=back)
        if dt.weekday() < 5:
            dates_to_fetch.append((dt.strftime("%d%m%Y"), dt.strftime("%Y-%m-%d")))

    def fetch_one_day(tag_iso):
        tag, iso_d = tag_iso
        bhav_url = "https://" + host_arch + f"/products/content/sec_bhavdata_full_{tag}.csv"
        day_hits = {}
        try:
            r = requests.get(bhav_url, headers=headers, timeout=8)
            if r.status_code == 200 and "SYMBOL" in r.text:
                for rw in csv.DictReader(io.StringIO(r.text)):
                    s = (rw.get("SYMBOL") or "").strip().upper()
                    if s in target_set:
                        ser = (rw.get(" SERIES") or rw.get("SERIES") or "").strip().upper()
                        if ser in ("EQ", "BE", "SM", "ST"):
                            try:
                                cl = float((rw.get(" CLOSE_PRICE") or rw.get("CLOSE_PRICE") or 0).strip())
                                ls = float((rw.get(" LAST_PRICE") or rw.get("LAST_PRICE") or 0).strip())
                                px = cl if cl > 0 else ls
                                if px > 0:
                                    op = float((rw.get(" OPEN_PRICE") or rw.get("OPEN_PRICE") or px).strip() or px)
                                    hi = float((rw.get(" HIGH_PRICE") or rw.get("HIGH_PRICE") or px).strip() or px)
                                    lo = float((rw.get(" LOW_PRICE") or rw.get("LOW_PRICE") or px).strip() or px)
                                    vl = float((rw.get(" TTL_TRD_QNTY") or rw.get("TTL_TRD_QNTY") or 0).strip() or 0)
                                    day_hits[s] = {"Open": op, "High": hi, "Low": lo, "Close": px, "Volume": vl}
                            except ValueError:
                                continue
        except Exception:
            pass
        return iso_d, day_hits

    sym_rows = {s: {} for s in target_set}
    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(fetch_one_day, d_pair) for d_pair in dates_to_fetch]
        for fut in as_completed(futs):
            iso_d, hits = fut.result()
            for s, bar in hits.items():
                sym_rows[s][iso_d] = bar

    for s, d_map in sym_rows.items():
        if d_map:
            sorted_dates = sorted(d_map.keys())
            recs = [d_map[d] for d in sorted_dates]
            out[s] = pd.DataFrame(recs, index=pd.to_datetime(sorted_dates))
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

    def fetch_nse_emerge_1y():
        e_cache = "nse_emerge_1y_cache.json"
        if os.path.exists(e_cache) and (time.time() - os.path.getmtime(e_cache) < 900):
            cached_e = load_json_safe(e_cache, {})
            if cached_e.get("rows"):
                return cached_e.get("rows", {})
        host_main = "www." + "nseindia" + ".com"
        prime_url = "https://" + host_main + "/market-data/sme-market"
        api_url = "https://" + host_main + "/api/live-analysis-emerge"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json,*/*",
            "Referer": prime_url,
        }
        try:
            sess = requests.Session()
            sess.get(prime_url, headers=headers, timeout=10)
            r = sess.get(api_url, headers=headers, timeout=12)
            if r.status_code == 200:
                payload_e = r.json()
                out_e = {}
                for rw in (payload_e.get("data") or []):
                    sym = (rw.get("symbol") or "").strip().upper()
                    d365 = str(rw.get("date365dAgo") or "").strip()
                    d30 = str(rw.get("date30dAgo") or "").strip()
                    if sym and (not d365 or d365 == "-" or d365 == "None"):
                        lp = float(rw.get("lastPrice") or 0)
                        if lp > 0:
                            cal_est = 20 if (not d30 or d30 == "-" or d30 == "None") else 120
                            out_e[sym] = {
                                "o": float(rw.get("open") or lp),
                                "h": float(rw.get("dayHigh") or lp),
                                "l": float(rw.get("dayLow") or lp),
                                "c": lp,
                                "v": float(rw.get("totalTradedVolume") or 0),
                                "cal_days": cal_est,
                            }
                if out_e:
                    save_json_ascii(e_cache, {"rows": out_e})
                    return out_e
        except Exception:
            pass
        return load_json_safe(e_cache, {}).get("rows", {})

    candidate_dates = {}
    for sym, meta in listings.items():
        if sym not in IPO_2026_ISSUE_PRICES:
            continue
        list_str = meta["date"] if isinstance(meta, dict) else str(meta)
        try:
            ld = datetime.strptime(list_str, "%Y-%m-%d").date()
            cd = (today_dt - ld).days
            if 0 <= cd <= 365:
                candidate_dates[sym] = (list_str, cd, "Main Board")
        except ValueError:
            continue

    # Ensure every 2026 Mainboard IPO in IPO_2026_ISSUE_PRICES is included even if EQUITY_L lag occurs
    # Ensure every 2026 Mainboard IPO in IPO_2026_ISSUE_PRICES uses its real first bar date if available
    for sym in IPO_2026_ISSUE_PRICES:
        if sym not in candidate_dates:
            existing_df = sym_dfs.get(sym)
            if existing_df is not None and len(existing_df) > 0:
                first_dt_str = str(existing_df.index[0])[:10]
                try:
                    ld_f = datetime.strptime(first_dt_str, "%Y-%m-%d").date()
                    cd_f = max(1, (today_dt - ld_f).days)
                    candidate_dates[sym] = (first_dt_str, cd_f, "Main Board")
                    continue
                except ValueError:
                    pass
            candidate_dates[sym] = (today_dt.strftime("%Y-%m-%d"), 1, "Main Board")

    # Add genuine <1Y NSE Emerge SME IPOs & keep latest quote as fallback while allowing full 1y bar fetch
    emerge_1y = fetch_nse_emerge_1y()
    emerge_fallback_dfs = {}
    for sym, q_e in emerge_1y.items():
        if sym not in candidate_dates:
            cd_e = int(q_e.get("cal_days", 45))
            ld_e = (today_dt - timedelta(days=cd_e)).strftime("%Y-%m-%d")
            candidate_dates[sym] = (ld_e, cd_e, "SME")
            emerge_fallback_dfs[sym] = pd.DataFrame(
                [{"Open": q_e["o"], "High": q_e["h"], "Low": q_e["l"], "Close": q_e["c"], "Volume": q_e["v"]}],
                index=pd.to_datetime([today_dt.strftime("%Y-%m-%d")]),
            )

    ipo_cache_file = "ipo_new_ohlcv_cache.pkl"
    ipo_disk = {}
    if os.path.exists(ipo_cache_file) and (time.time() - os.path.getmtime(ipo_cache_file) < 43200):
        ipo_disk = load_pickle_cache(ipo_cache_file)
    for k_d, v_d in ipo_disk.items():
        if v_d is not None: sym_dfs[k_d] = v_d

    missing_recent = [s for s, (_, cd, _) in candidate_dates.items() if cd <= 62 and s not in sym_dfs and s not in ipo_disk]
    missing_young = [s for s, (_, cd, _) in candidate_dates.items() if cd > 62 and s not in sym_dfs and s not in ipo_disk]
    to_fetch_1d = missing_recent + missing_young
    if to_fetch_1d:
        print(f"[IPO Base] Indexed {len(listings)} NSE stocks | Fetching {len(to_fetch_1d)} new IPOs...")
        fetched_new = fetch_bars_chunked(to_fetch_1d, period="1y", interval="1d", chunk_size=35)
        sym_dfs.update(fetched_new)
        for s_req in to_fetch_1d: ipo_disk[s_req] = fetched_new.get(s_req)
        try:
            with open(ipo_cache_file, "wb") as pf:
                pickle.dump(ipo_disk, pf)
        except Exception:
            pass

    still_missing = [s for s in IPO_2026_ISSUE_PRICES if s not in sym_dfs or len(sym_dfs[s]) < 130]
    if still_missing:
        print(f"[IPO Base] Fetching NSE official daily history for {len(still_missing)} IPOs...")
        nse_hist_map = fetch_nse_historical_bars(still_missing)
        if nse_hist_map:
            sym_dfs.update(nse_hist_map)
            ipo_disk.update(nse_hist_map)
            try:
                with open(ipo_cache_file, "wb") as pf: pickle.dump(ipo_disk, pf)
            except Exception: pass
    for sym_e, fb_df in emerge_fallback_dfs.items():
        if sym_e not in sym_dfs:
            sym_dfs[sym_e] = fb_df
    def fetch_nse_bhavcopy_map():
        b_cache = "nse_bhavcopy_cache.json"
        if os.path.exists(b_cache) and (time.time() - os.path.getmtime(b_cache) < 900):
            cached_b = load_json_safe(b_cache, {})
            if cached_b.get("rows"):
                return cached_b.get("date", ""), cached_b.get("rows", {})
        host_main = "www." + "nseindia" + ".com"
        host_arch = "nsearchives." + "nseindia" + ".com"
        prime_url = "https://" + host_main + "/market-data/new-listings"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": prime_url,
        }
        try:
            sess = requests.Session()
            sess.get(prime_url, headers=headers, timeout=10)
            now_ist_dt = datetime.now(IST)
            for back in range(0, 6):
                dt = now_ist_dt - timedelta(days=back)
                if dt.weekday() >= 5:
                    continue
                tag = dt.strftime("%d%m%Y")
                iso_d = dt.strftime("%Y-%m-%d")
                bhav_url = "https://" + host_arch + f"/products/content/sec_bhavdata_full_{tag}.csv"
                r = sess.get(bhav_url, headers=headers, timeout=12)
                if r.status_code == 200 and "SYMBOL" in r.text:
                    b_rows = {}
                    for rw in csv.DictReader(io.StringIO(r.text)):
                        s = (rw.get("SYMBOL") or "").strip().upper()
                        ser = (rw.get(" SERIES") or rw.get("SERIES") or "").strip().upper()
                        if s and ser in ("EQ", "BE"):
                            try:
                                op = float((rw.get(" OPEN_PRICE") or rw.get("OPEN_PRICE") or 0).strip())
                                hi = float((rw.get(" HIGH_PRICE") or rw.get("HIGH_PRICE") or 0).strip())
                                lo = float((rw.get(" LOW_PRICE") or rw.get("LOW_PRICE") or 0).strip())
                                cl = float((rw.get(" CLOSE_PRICE") or rw.get("CLOSE_PRICE") or 0).strip())
                                ls = float((rw.get(" LAST_PRICE") or rw.get("LAST_PRICE") or 0).strip())
                                vl = float((rw.get(" TTL_TRD_QNTY") or rw.get("TTL_TRD_QNTY") or 0).strip())
                                px = cl if cl > 0 else ls
                                if px > 0:
                                    b_rows[s] = {"o": op or px, "h": hi or px, "l": lo or px, "c": px, "v": vl}
                            except ValueError:
                                continue
                    if b_rows:
                        save_json_ascii(b_cache, {"date": iso_d, "rows": b_rows})
                        return iso_d, b_rows
        except Exception:
            pass
        old_b = load_json_safe(b_cache, {})
        return old_b.get("date", ""), old_b.get("rows", {})

    bhav_date, bhav_map = fetch_nse_bhavcopy_map()

    recent_1d = []
    young_ipos = []
    recent_syms_for_1h = []

    for sym, (list_str, cal_days, ipo_type) in candidate_dates.items():
        df = sym_dfs.get(sym)
        b_quote = bhav_map.get(sym)
        if b_quote and bhav_date and bhav_date >= list_str:
            b_idx = pd.to_datetime([bhav_date])
            b_row_df = pd.DataFrame(
                [{"Open": b_quote["o"], "High": b_quote["h"], "Low": b_quote["l"], "Close": b_quote["c"], "Volume": b_quote["v"]}],
                index=b_idx,
            )
            if df is None:
                df = b_row_df
            else:
                df_naive = df.copy()
                df_naive.index = pd.to_datetime([str(x)[:10] for x in df_naive.index])
                df_naive = df_naive[df_naive.index != b_idx[0]]
                df = pd.concat([df_naive, b_row_df]).sort_index()

        post_df = df[df.index.strftime("%Y-%m-%d") >= list_str] if df is not None else None
        issue_px = float(IPO_2026_ISSUE_PRICES.get(sym, 0.0))
        sector = resolve_ipo_sector(sym, sector_map)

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
                "gate_note": "Awaiting NSE Quote", "ipo_type": ipo_type, "cap_category": resolve_cap_category(sym, fund_map, ipo_type, issue_px, 0.0),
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
        try:
            biz_days = int(np.busday_count(list_str, today_dt.strftime("%Y-%m-%d"))) + 1
        except Exception:
            biz_days = max(1, int(round(cal_days * 5.0 / 7.0)))
        trading_days = max(len(post_df), biz_days, 1)
        ok_strict, gate_msg = check_institutional_gates(sym, post_df, fund_map, apply_strict=True)
        setup = evaluate_ipo_base(post_df, listing_days=trading_days, timeframe="1D", allow_deep=True)
        if not setup:
            continue

        curr_c = round(float(post_df["Close"].iloc[-1]), 2)
        if len(post_df) == 1 and issue_px > 0:
            ref_high = max(float(post_df["High"].iloc[-1]), issue_px)
            ref_low = min(float(post_df["Low"].iloc[-1]), issue_px)
            depth_vs_ref = round(((curr_c - ref_high) / ref_high) * 100.0, 1)
            setup["pivot"] = round(ref_high, 2)
            setup["base_depth_pct"] = depth_vs_ref
            setup["max_dd_pct"] = round(((ref_low - ref_high) / ref_high) * 100.0, 1)
            if trading_days < 5:
                setup["status"] = "NEW_LISTING"
                setup["action_flag"] = "WATCH"
            elif depth_vs_ref < -15.0:
                setup["status"] = "WATCHLIST"
                setup["action_flag"] = "AVOID"
            elif depth_vs_ref >= -15.0:
                setup["status"] = "FORMING"
                setup["action_flag"] = "WATCH"
            else:
                setup["status"] = "FORMING"
                setup["action_flag"] = "WATCH"
        gain_pct = round(((curr_c - issue_px) / issue_px) * 100.0, 1) if issue_px > 0 else None
        if len(post_df) == 1 and issue_px > 0 and gain_pct is not None and gain_pct < -15.0:
            setup["status"] = "WATCHLIST"
            setup["base_depth_pct"] = gain_pct
            setup["action_flag"] = "AVOID"
        act_flag = "AVOID" if (not ok_strict and setup["status"] in ("FAILED", "WATCHLIST")) else setup.get("action_flag", "WATCH")

        record = {
            "symbol": sym,
            "sector": sector,
            "listing_date": list_str,
            "listing_days": trading_days,
            "calendar_days": cal_days,
            "close": curr_c,
            "institutional_pass": ok_strict,
            "gate_note": gate_msg, "ipo_type": ipo_type, "cap_category": resolve_cap_category(sym, fund_map, ipo_type, curr_c, float((post_df["Close"].iloc[-min(len(post_df), 10):] * post_df["Volume"].iloc[-min(len(post_df), 10):]).mean())),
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

    def calc_horizon_returns(df_bars, issue_fallback=0.0):
        horizons = [("1D", 1), ("1W", 5), ("1M", 21), ("3M", 63), ("6M", 126), ("1Y", 252)]
        res = {lbl: None for lbl, _ in horizons}
        if df_bars is None or len(df_bars) < 1:
            return res
        closes_arr = df_bars["Close"].values
        opens_arr = df_bars["Open"].values
        curr_v = float(closes_arr[-1])
        n_b = len(closes_arr)
        for lbl, look in horizons:
            if n_b > look:
                prev_v = float(closes_arr[-1 - look])
                if prev_v > 0:
                    res[lbl] = round(((curr_v - prev_v) / prev_v) * 100.0, 2)
            elif lbl == "1D" and n_b == 1:
                op_v = float(opens_arr[-1])
                base_v = op_v if op_v > 0 else issue_fallback
                if base_v > 0:
                    res["1D"] = round(((curr_v - base_v) / base_v) * 100.0, 2)
        if issue_fallback > 0:
            res["SINCE_ISSUE"] = round(((curr_v - issue_fallback) / issue_fallback) * 100.0, 2)
        return res

    nifty_df = normalize_df(cache_2y.get("^NSEI"))
    if nifty_df is None:
        try:
            nifty_df = normalize_df(yf.download("^NSEI", period="2y", interval="1d", progress=False, timeout=10))
        except Exception:
            nifty_df = None
    nifty_perf = calc_horizon_returns(nifty_df, 0.0)

    all_combined = recent_1d + young_ipos
    sec_perf_acc = {}
    for item in all_combined:
        sym_k = item["symbol"]
        df_k = sym_dfs.get(sym_k)
        post_k = df_k[df_k.index.strftime("%Y-%m-%d") >= item["listing_date"]] if df_k is not None else None
        ph = calc_horizon_returns(post_k, float(item.get("issue_price") or 0.0))
        item["perf_history"] = ph
        sc = item.get("sector") or "Industrials & Other"
        sec_perf_acc.setdefault(sc, {h_k: [] for h_k in ("1D", "1W", "1M", "3M", "6M", "1Y")})
        for h_k, val in ph.items():
            if h_k in sec_perf_acc[sc] and val is not None:
                sec_perf_acc[sc][h_k].append(val)

    sector_perf = {}
    for sc, h_map in sec_perf_acc.items():
        sector_perf[sc] = {
            h_k: (round(sum(vals) / len(vals), 2) if vals else None)
            for h_k, vals in h_map.items()
        }

    issued_items = [x for x in all_combined if (x.get("issue_price") or 0) > 0 and x.get("issue_gain_pct") is not None]
    tot_iss = len(issued_items)
    win_iss = sum(1 for x in issued_items if float(x.get("issue_gain_pct") or 0) >= 0.0)
    los_iss = tot_iss - win_iss
    win_pct = round((win_iss / tot_iss) * 100.0, 1) if tot_iss > 0 else 0.0
    los_pct = round(100.0 - win_pct, 1) if tot_iss > 0 else 0.0

    summary_dashboard = {
        "overall": {"total": tot_iss, "winners": win_iss, "losers": los_iss, "win_pct": win_pct, "loss_pct": los_pct},
        "nifty_perf": nifty_perf,
        "sector_perf": sector_perf,
    }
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
        "summary_dashboard": summary_dashboard,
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
