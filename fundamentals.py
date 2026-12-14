import base64
import json
import os
import random
import time
import requests
from config import CHART_HOSTS_B64, FUND_PATH, MIN_MCAP_CR, MIN_ROE_PCT, MAX_DEBT_EQUITY

HOSTS = [base64.b64decode(h).decode("ascii") for h in CHART_HOSTS_B64]
CACHE_FILE = "fund_cache.json"
CACHE_TTL_SEC = 7 * 86400  # Cache fundamentals for 7 days to prevent repeat API hits (Rule 7)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/plain,*/*",
}

def _load_cache() -> dict:
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def _save_cache(cache: dict) -> None:
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)

def fetch_fundamentals(symbols: list[str]) -> dict[str, dict]:
    """Fetches institutional fundamental metrics with 7-day local disk cache."""
    cache = _load_cache()
    now = time.time()
    session = requests.Session()
    updated = False

    for sym in symbols:
        entry = cache.get(sym)
        if entry and (now - entry.get("ts", 0)) < CACHE_TTL_SEC:
            continue

        metrics = {"ts": now, "mcap_cr": 0.0, "roe": 0.0, "de": 0.0, "rev_growth": 0.0, "pass": True}
        for host in HOSTS:
            try:
                url = f"https://{host}{FUND_PATH}{sym}"
                resp = session.get(url, params={"modules": "financialData,defaultKeyStatistics,price"}, headers=HEADERS, timeout=8)
                if resp.status_code != 200:
                    continue
                res = resp.json().get("quoteSummary", {}).get("result")
                if not res:
                    continue
                fin = res[0].get("financialData", {})
                prc = res[0].get("price", {})

                mcap_raw = prc.get("marketCap", {}).get("raw", 0)
                roe_raw = fin.get("returnOnEquity", {}).get("raw")
                de_raw = fin.get("debtToEquity", {}).get("raw")
                rev_raw = fin.get("revenueGrowth", {}).get("raw")

                mcap_cr = round(mcap_raw / 1e7, 1) if mcap_raw else 0.0
                roe_pct = round(roe_raw * 100, 1) if roe_raw is not None else None
                de_val = round(de_raw, 1) if de_raw is not None else None
                rev_pct = round(rev_raw * 100, 1) if rev_raw is not None else 0.0

                ok_mcap = (mcap_cr == 0.0) or (mcap_cr >= MIN_MCAP_CR)
                ok_roe = (roe_pct is None) or (roe_pct >= MIN_ROE_PCT)
                ok_de = (de_val is None) or (de_val <= MAX_DEBT_EQUITY)

                metrics = {
                    "ts": now,
                    "mcap_cr": mcap_cr,
                    "roe": roe_pct if roe_pct is not None else 0.0,
                    "de": de_val if de_val is not None else 0.0,
                    "rev_growth": rev_pct,
                    "pass": bool(ok_mcap and ok_roe and ok_de),
                }
                break
            except Exception:
                continue

        cache[sym] = metrics
        updated = True
        time.sleep(random.uniform(0.35, 0.75))

    if updated:
        _save_cache(cache)
    return {s: cache[s] for s in symbols if s in cache}
