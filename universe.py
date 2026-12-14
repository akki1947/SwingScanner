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

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/csv,text/plain,*/*",
}

def get_nifty500_universe() -> list[str]:
    """Loads official Nifty 500 .NS symbols with 30-day disk cache and instant local fallback."""
    now = time.time()
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if cached.get("symbols") and (now - cached.get("ts", 0)) < CACHE_TTL_SEC:
                return cached["symbols"]
        except Exception:
            pass

    csv_url = base64.b64decode("aHR0cHM6Ly93d3cubnNlaW5kaWEuY29tL2NvbnRlbnQvaW5kaWNlcy9pbmRfbmlmdHk1MDBsaXN0LmNzdg==").decode("ascii")
    try:
        resp = requests.get(csv_url, headers=HEADERS, timeout=12)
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
    except Exception as exc:
        print(f"Nifty 500 CSV fetch fallback triggered ({exc}); using curated NSE_UNIVERSE.")

    return NSE_UNIVERSE
