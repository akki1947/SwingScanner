import base64
import csv
import io
import json
import os
import time
import requests
from config import NSE_UNIVERSE

CACHE_FILE = "nifty500_sector_cache.json"
CACHE_TTL_SEC = 30 * 86400

URLS_B64 = {
    "NTM_A":  "aHR0cHM6Ly9uc2VhcmNoaXZlcy5uc2VpbmRpYS5jb20vY29udGVudC9pbmRpY2VzL2luZF9uaWZ0eXRvdGFsbWFya2V0X2xpc3QuY3N2",
    "NTM_B":  "aHR0cHM6Ly93d3cubmlmdHlpbmRpY2VzLmNvbS9JbmRleENvbnN0aXR1ZW50L2luZF9uaWZ0eXRvdGFsbWFya2V0X2xpc3QuY3N2",
    "N500_A": "aHR0cHM6Ly9uc2VhcmNoaXZlcy5uc2VpbmRpYS5jb20vY29udGVudC9pbmRpY2VzL2luZF9uaWZ0eTUwMGxpc3QuY3N2",
    "N500_B": "aHR0cHM6Ly93d3cubmlmdHlpbmRpY2VzLmNvbS9JbmRleENvbnN0aXR1ZW50L2luZF9uaWZ0eTUwMGxpc3QuY3N2",
    "N100_A": "aHR0cHM6Ly9uc2VhcmNoaXZlcy5uc2VpbmRpYS5jb20vY29udGVudC9pbmRpY2VzL2luZF9uaWZ0eTEwMGxpc3QuY3N2",
    "N50_A":  "aHR0cHM6Ly9uc2VhcmNoaXZlcy5uc2VpbmRpYS5jb20vY29udGVudC9pbmRpY2VzL2luZF9uaWZ0eTUwbGlzdC5jc3Y=",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/csv,text/plain,*/*",
}

def _map_industry(ind: str) -> str:
    u = ind.upper()
    if "INFORMATION TECHNOLOGY" in u or "IT " in u:
        return "IT"
    if "FINANCIAL" in u or "BANK" in u:
        return "BANKING"
    if "HEALTHCARE" in u or "PHARMA" in u:
        return "PHARMA"
    if "AUTOMOBILE" in u or "AUTO" in u:
        return "AUTO"
    if "OIL" in u or "GAS" in u or "POWER" in u or "ENERGY" in u:
        return "ENERGY"
    if "METAL" in u or "MINING" in u:
        return "METAL"
    if "FAST MOVING" in u or "FMCG" in u or "CONSUMER" in u:
        return "FMCG"
    if "REALTY" in u:
        return "REALTY"
    if "CONSTRUCTION" in u or "CAPITAL GOODS" in u or "INFRA" in u or "TELECOM" in u:
        return "INFRA"
    return "OTHER"

def _fetch_csv_rows(b64_key: str) -> list[dict]:
    url = base64.b64decode(URLS_B64[b64_key]).decode("ascii")
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code == 200 and "Symbol" in resp.text:
            return list(csv.DictReader(io.StringIO(resp.text)))
    except Exception:
        pass
    return []

def get_universe_bundle() -> dict:
    """Returns {'sector_map': {sym: sec}, 'nifty50': [...], 'nifty100': [...]} with 30-day cache (750 Nifty Total Market)."""
    now = time.time()
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if cached.get("map") and len(cached["map"]) >= 650 and cached.get("nifty50") and (now - cached.get("ts", 0)) < CACHE_TTL_SEC:
                return {"sector_map": cached["map"], "nifty50": cached["nifty50"], "nifty100": cached.get("nifty100", [])}
        except Exception:
            pass

    rows_main = _fetch_csv_rows("NTM_A") or _fetch_csv_rows("NTM_B") or _fetch_csv_rows("N500_A") or _fetch_csv_rows("N500_B")
    mapping = {}
    for row in rows_main:
        sym = (row.get("Symbol") or "").strip()
        series = (row.get("Series") or "EQ").strip()
        ind = (row.get("Industry") or "").strip()
        if sym and series == "EQ" and not sym.startswith("DUMMY"):
            mapping[f"{sym}.NS"] = _map_industry(ind)

    if len(mapping) < 400:
        mapping = {s: "OTHER" for s in NSE_UNIVERSE}

    n50 = [f"{r['Symbol'].strip()}.NS" for r in _fetch_csv_rows("N50_A") if r.get("Symbol") and r.get("Series", "EQ").strip() == "EQ"]
    n100 = [f"{r['Symbol'].strip()}.NS" for r in _fetch_csv_rows("N100_A") if r.get("Symbol") and r.get("Series", "EQ").strip() == "EQ"]

    if not n50:
        n50 = list(mapping.keys())[:50]
    if not n100:
        n100 = list(mapping.keys())[:100]

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump({"ts": now, "map": mapping, "nifty50": n50, "nifty100": n100}, f, indent=2)

    return {"sector_map": mapping, "nifty50": n50, "nifty100": n100}

def get_nifty500_map() -> dict[str, str]:
    return get_universe_bundle()["sector_map"]

def get_nifty500_universe() -> list[str]:
    return list(get_nifty500_map().keys())