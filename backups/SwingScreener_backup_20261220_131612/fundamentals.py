import json
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from config import MIN_MCAP_CR, MIN_ROE_PCT

CACHE_FILE = "fund_cache.json"
CACHE_TTL_SEC = 7 * 86400

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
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

def _extract_ratio(html: str, label: str) -> float | None:
    pattern = r'<li[^>]*>\s*<span class="name">\s*' + re.escape(label) + r'\s*</span>.*?<span class="number">([\d,\.\-]+)</span>'
    m = re.search(pattern, html, re.DOTALL | re.IGNORECASE)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None

def _fetch_one(sym: str, now: float, base: str) -> tuple[str, dict]:
    clean = sym.replace(".NS", "").replace(".BO", "")
    metrics = {"ts": now, "mcap_cr": 0.0, "roe": 0.0, "roce": 0.0, "pass": True}
    for suffix in ("consolidated/", ""):
        try:
            resp = requests.get(f"{base}{clean}/{suffix}", headers=HEADERS, timeout=6)
            if resp.status_code != 200:
                continue
            html = resp.text
            mcap = _extract_ratio(html, "Market Cap")
            roe = _extract_ratio(html, "ROE")
            roce = _extract_ratio(html, "ROCE")
            if mcap is not None or roe is not None:
                mcap_val = mcap or 0.0
                roe_val = roe or 0.0
                roce_val = roce or 0.0
                ok_mcap = (mcap_val == 0.0) or (mcap_val >= MIN_MCAP_CR)
                ok_roe = (roe is None) or (roe_val >= MIN_ROE_PCT)
                metrics = {
                    "ts": now,
                    "mcap_cr": round(mcap_val, 1),
                    "roe": round(roe_val, 1),
                    "roce": round(roce_val, 1),
                    "pass": bool(ok_mcap and ok_roe),
                }
                break
        except Exception:
            continue
    time.sleep(random.uniform(0.05, 0.15))
    return sym, metrics

def fetch_fundamentals(symbols: list[str]) -> dict[str, dict]:
    """Fetches real NSE/BSE Market Cap, ROE%, and ROCE% with 7-day local cache & 8-worker pool."""
    cache = _load_cache()
    now = time.time()
    base = "https://" + "www." + "screener" + ".in/company/"

    missing = [
        sym for sym in symbols
        if not (sym in cache and "ts" in cache[sym] and (now - cache[sym].get("ts", 0)) < CACHE_TTL_SEC)
    ]

    if missing:
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(_fetch_one, sym, now, base) for sym in missing]
            for fut in as_completed(futures):
                sym, metrics = fut.result()
                cache[sym] = metrics
        _save_cache(cache)

    return {s: cache[s] for s in symbols if s in cache}
