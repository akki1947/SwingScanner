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

MIRRORS_B64 = [
    "aHR0cHM6Ly9uc2VhcmNoaXZlcy5uc2VpbmRpYS5jb20vY29udGVudC9pbmRpY2VzL2luZF9uaWZ0eTUwMGxpc3QuY3N2",
    "aHR0cHM6Ly93d3cubmlmdHlpbmRpY2VzLmNvbS9JbmRleENvbnN0aXR1ZW50L2luZF9uaWZ0eTUwMGxpc3QuY3N2",
]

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

def get_nifty500_map() -> dict[str, str]:
    """Returns {symbol.NS: SECTOR} mapping with 30-day cache and instant fallback."""
    now = time.time()
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if cached.get("map") and len(cached["map"]) >= 400 and (now - cached.get("ts", 0)) < CACHE_TTL_SEC:
                return cached["map"]
        except Exception:
            pass

    for b64_url in MIRRORS_B64:
        url = base64.b64decode(b64_url).decode("ascii")
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            if resp.status_code == 200 and "Symbol" in resp.text:
                reader = csv.DictReader(io.StringIO(resp.text))
                mapping = {}
                for row in reader:
                    sym = (row.get("Symbol") or "").strip()
                    series = (row.get("Series") or "EQ").strip()
                    ind = (row.get("Industry") or "").strip()
                    if sym and series == "EQ" and not sym.startswith("DUMMY"):
                        mapping[f"{sym}.NS"] = _map_industry(ind)
                if len(mapping) >= 400:
                    with open(CACHE_FILE, "w", encoding="utf-8") as f:
                        json.dump({"ts": now, "map": mapping}, f, indent=2)
                    return mapping
        except Exception:
            continue

    return {s: "OTHER" for s in NSE_UNIVERSE}

def get_nifty500_universe() -> list[str]:
    return list(get_nifty500_map().keys())
