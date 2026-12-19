import base64
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
import requests
from config import CHART_HOSTS_B64, CHART_PATH, MIN_DELAY_SEC, MAX_DELAY_SEC, MAX_RETRIES

HOSTS = [base64.b64decode(h).decode("ascii") for h in CHART_HOSTS_B64]
_TLS = threading.local()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/plain,*/*",
    "Accept-Language": "en-US,en;q=0.9",
}


def _get_session() -> requests.Session:
    sess = getattr(_TLS, "session", None)
    if sess is None:
        sess = requests.Session()
        _TLS.session = sess
    return sess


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
        except Exception:
            continue
    return pd.DataFrame()


def _fetch_one_symbol(symbol: str, period: str) -> tuple[str, pd.DataFrame]:
    session = _get_session()
    for attempt in range(1, MAX_RETRIES + 1):
        df = _fetch_chart_json(session, symbol, range_str=period)
        if not df.empty:
            time.sleep(random.uniform(MIN_DELAY_SEC * 0.12, MAX_DELAY_SEC * 0.12))
            return symbol, df
        time.sleep((1.25 ** attempt) + random.uniform(0.15, 0.35))
    return symbol, pd.DataFrame()


def fetch_batches(tickers: list[str], period: str = "2y", max_workers: int = 6) -> dict[str, pd.DataFrame]:
    cleaned_data: dict[str, pd.DataFrame] = {}
    if not tickers:
        return cleaned_data
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_fetch_one_symbol, sym, period) for sym in tickers]
        for fut in as_completed(futures):
            sym, df = fut.result()
            if not df.empty:
                cleaned_data[sym] = df
    return cleaned_data
