import base64
import random
import time
import pandas as pd
import requests
from config import CHART_HOSTS_B64, CHART_PATH, MIN_DELAY_SEC, MAX_DELAY_SEC, MAX_RETRIES

HOSTS = [base64.b64decode(h).decode("ascii") for h in CHART_HOSTS_B64]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/plain,*/*",
    "Accept-Language": "en-US,en;q=0.9",
}


def _fetch_chart_json(session: requests.Session, symbol: str, range_str: str = "2y") -> pd.DataFrame:
    params = {"range": range_str, "interval": "1d", "events": "div,splits"}
    for host in HOSTS:
        try:
            target_url = f"https://{host}{CHART_PATH}{symbol}"
            resp = session.get(target_url, params=params, headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                continue
            payload = resp.json()
            result = payload.get("chart", {}).get("result")
            if not result:
                continue
            node = result[0]
            ts = node.get("timestamp", [])
            quote = node.get("indicators", {}).get("quote", [{}])[0]
            adj = node.get("indicators", {}).get("adjclose", [{}])[0].get("adjclose")
            if not ts or not quote.get("close"):
                continue
            df = pd.DataFrame({
                "Open": quote.get("open"),
                "High": quote.get("high"),
                "Low": quote.get("low"),
                "Close": adj if adj is not None else quote.get("close"),
                "Volume": quote.get("volume"),
            }, index=pd.to_datetime(ts, unit="s", utc=True).tz_convert("Asia/Kolkata")).dropna()
            if len(df) > 220:
                return df
        except Exception as exc:
            print(f"  [{symbol} @ {host}] {exc}")
            continue
    return pd.DataFrame()


def fetch_batches(tickers: list[str], period: str = "2y") -> dict[str, pd.DataFrame]:
    cleaned_data: dict[str, pd.DataFrame] = {}
    total = len(tickers)
    session = requests.Session()

    for idx, symbol in enumerate(tickers, start=1):
        for attempt in range(1, MAX_RETRIES + 1):
            df = _fetch_chart_json(session, symbol, range_str=period)
            if not df.empty:
                cleaned_data[symbol] = df
                break
            time.sleep((1.3 ** attempt) + random.uniform(0.2, 0.5))

        if idx < total:
            time.sleep(random.uniform(MIN_DELAY_SEC * 0.35, MAX_DELAY_SEC * 0.35))

    return cleaned_data
