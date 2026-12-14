import base64
import csv
import io
import json
import os
import time
import requests
from config import NSE_UNIVERSE

CACHE_FILE = "nifty500_cache.json"
CACHE_TTL_SEC = 30 * 86400

MIRRORS_B64 = [
    "aHR0cHM6Ly9uc2VhcmNoaXZlcy5uc2VpbmRpYS5jb20vY29udGVudC9pbmRpY2VzL2luZF9uaWZ0eTUwMGxpc3QuY3N2",
    "aHR0cHM6Ly93d3cubmlmdHlpbmRpY2VzLmNvbS9JbmRleENvbnN0aXR1ZW50L2luZF9uaWZ0eTUwMGxpc3QuY3N2",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/csv,text/plain,*/*",
}

def get_nifty500_universe() -> list[str]:
    now = time.time()
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if cached.get("symbols") and len(cached["symbols"]) >= 400 and (now - cached.get("ts", 0)) < CACHE_TTL_SEC:
                return cached["symbols"]
        except Exception:
            pass

    for b64_url in MIRRORS_B64:
        url = base64.b64decode(b64_url).decode("ascii")
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            if resp.status_code == 200 and "Symbol" in resp.text:
                reader = csv.DictReader(io.StringIO(resp.text))
                symbols = []
                for row in reader:
                    sym = (row.get("Symbol") or "").strip()
                    series = (row.get("Series") or "EQ").strip()
                    if sym and series == "EQ" and not sym.startswith("DUMMY"):
                        symbols.append(f"{sym}.NS")
                if len(symbols) >= 400:
                    with open(CACHE_FILE, "w", encoding="utf-8") as f:
                        json.dump({"ts": now, "symbols": symbols}, f, indent=2)
                    return symbols
        except Exception:
            continue

    return NSE_UNIVERSE
