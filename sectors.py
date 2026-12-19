import json
import os
import pandas as pd

SECTOR_INDICES = {
    "^CNXPHARMA": "NIFTY Pharma",
    "^CNXAUTO": "NIFTY Auto",
    "^CNXPSE": "NIFTY PSE",
    "^CNXMEDIA": "NIFTY Media",
    "^CNXCMDT": "NIFTY Cmdty",
    "^CNXFMCG": "NIFTY FMCG",
    "^CNXPSUBANK": "NIFTY PSU Bk",
    "^NSEBANK": "NIFTY Bank",
    "^CNXIT": "NIFTY IT",
    "^CNXMNC": "NIFTY MNC",
    "^CNXINFRA": "NIFTY Infra",
    "^CNXENERGY": "NIFTY Energy",
    "^CNXMETAL": "NIFTY Metal",
    "^CNXREALTY": "NIFTY Realty",
}

BASKET_FALLBACKS = {
    "NIFTY PSE": ("NTPC.NS", "POWERGRID.NS", "ONGC.NS", "COALINDIA.NS", "BEL.NS", "HAL.NS", "PFC.NS", "RECLTD.NS", "NHPC.NS", "GAIL.NS"),
    "NIFTY Media": ("ZEEL.NS", "SUNTV.NS", "PVRINOX.NS", "TV18BRDCST.NS", "NETWORK18.NS", "NAZARA.NS", "SAREGAMA.NS"),
    "NIFTY Cmdty": ("RELIANCE.NS", "TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "ULTRACEMCO.NS", "GRASIM.NS", "VEDL.NS", "AMBUJACEM.NS", "PIDILITIND.NS", "SRF.NS"),
    "NIFTY PSU Bk": ("SBIN.NS", "BANKBARODA.NS", "PNB.NS", "CANBK.NS", "UNIONBANK.NS", "INDIANB.NS", "BANKINDIA.NS", "MAHABANK.NS"),
    "NIFTY MNC": ("HINDUNILVR.NS", "NESTLEIND.NS", "MARUTI.NS", "SIEMENS.NS", "ABB.NS", "BOSCHLTD.NS", "BRITANNIA.NS", "COLPAL.NS", "CUMMINSIND.NS", "HONAUT.NS"),
}

QUADRANT_ORDER = {"LEADING": 0, "IMPROVING": 1, "WEAKENING": 2, "LAGGING": 3}

def _load_mcap_map() -> dict[str, float]:
    if not os.path.exists("fund_cache.json"):
        return {}
    try:
        with open("fund_cache.json", "r", encoding="utf-8") as f:
            raw = json.load(f)
        return {k: float(v.get("mcap_cr") or 0.0) for k, v in raw.items() if isinstance(v, dict)}
    except Exception:
        return {}

def _cap_weighted_close(raw_map: dict[str, pd.DataFrame], tickers: tuple[str, ...], mcap_map: dict[str, float]) -> pd.Series | None:
    parts = []
    weights = []
    for sym in tickers:
        df = raw_map.get(sym)
        if df is not None and len(df) >= 55 and "Close" in df.columns:
            s = pd.to_numeric(df["Close"], errors="coerce").dropna()
            if len(s) >= 55 and s.iloc[-55] > 0:
                w = mcap_map.get(sym, 0.0)
                if w <= 0:
                    w = 10000.0
                parts.append((s / s.iloc[-55]) * w)
                weights.append(w)
    if not parts:
        return None
    aligned = pd.concat(parts, axis=1).ffill().dropna(how="all")
    return (aligned.sum(axis=1) / sum(weights)) if len(aligned) >= 55 else None

def compute_sector_heatmap(raw_map: dict[str, pd.DataFrame], nifty_df: pd.DataFrame | None) -> list[dict]:
    """Computes institutional 14-sector NSE Rotation Matrix (EMA-smoothed 10D vs 30D RS + 5D tail)."""
    mcap_map = _load_mcap_map()
    nc = nifty_df["Close"] if (nifty_df is not None and len(nifty_df) >= 55) else None
    nc_s = nc.ewm(span=3, adjust=False).mean() if nc is not None else None

    n_r10 = float(nc_s.pct_change(10).iloc[-1]) * 100.0 if nc_s is not None else 0.0
    n_r30 = float(nc_s.pct_change(30).iloc[-1]) * 100.0 if nc_s is not None else 0.0
    n_r21 = float(nc.pct_change(21).iloc[-1]) * 100.0 if nc is not None else 0.0
    n_r10_t5 = float(nc_s.pct_change(10).iloc[-6]) * 100.0 if nc_s is not None else 0.0
    n_r30_t5 = float(nc_s.pct_change(30).iloc[-6]) * 100.0 if nc_s is not None else 0.0

    heatmap = []
    for ticker, name in SECTOR_INDICES.items():
        df = raw_map.pop(ticker, None)
        is_live_index = bool(df is not None and len(df) >= 55 and "Close" in df.columns)
        c = df["Close"] if is_live_index else None
        if c is None and name in BASKET_FALLBACKS:
            c = _cap_weighted_close(raw_map, BASKET_FALLBACKS[name], mcap_map)
        if c is None or len(c) < 55:
            continue

        cs = c.ewm(span=3, adjust=False).mean()
        last_c = float(c.iloc[-1])
        sma20 = float(c.rolling(20).mean().iloc[-1])
        sma50 = float(c.rolling(50).mean().iloc[-1])

        ret10 = float(cs.pct_change(10).iloc[-1]) * 100.0
        ret21 = float(c.pct_change(21).iloc[-1]) * 100.0
        ret30 = float(cs.pct_change(30).iloc[-1]) * 100.0

        rs10 = round(ret10 - n_r10, 2)
        rs30 = round(ret30 - n_r30, 2)
        alpha21 = round(ret21 - n_r21, 2)

        rs10_t5 = round(float(cs.pct_change(10).iloc[-6]) * 100.0 - n_r10_t5, 2)
        rs30_t5 = round(float(cs.pct_change(30).iloc[-6]) * 100.0 - n_r30_t5, 2)
        delta_5d = round(rs10 - rs10_t5, 2)

        if last_c > sma20 and sma20 > sma50:
            abs_trend = "UPTREND"
        elif last_c > sma50:
            abs_trend = "MIXED"
        else:
            abs_trend = "DOWNTREND"

        if rs30 >= 0 and rs10 >= 0:
            regime = "LEADING"
            sublabel = "30D+ & 10D+ Outperformer"
        elif rs30 < 0 and rs10 >= 0:
            regime = "IMPROVING"
            sublabel = "30D- Turning Up (10D+)"
        elif rs30 >= 0 and rs10 < 0:
            regime = "WEAKENING"
            sublabel = "30D+ Losing Near-Term Pace"
        else:
            regime = "LAGGING"
            sublabel = "30D- & 10D- Underperformer"

        heatmap.append({
            "sector": name,
            "ticker": ticker,
            "source": "INDEX" if is_live_index else "MCAP_BASKET",
            "ret10": round(ret10, 2),
            "ret21": round(ret21, 2),
            "ret30": round(ret30, 2),
            "rs10": rs10,
            "rs30": rs30,
            "rs10_t5": rs10_t5,
            "rs30_t5": rs30_t5,
            "delta_5d": delta_5d,
            "alpha21": alpha21,
            "abs_trend": abs_trend,
            "regime": regime,
            "sublabel": sublabel,
        })

    return sorted(
        heatmap,
        key=lambda x: (QUADRANT_ORDER.get(x["regime"], 9), -x["rs10"], -x["rs30"]),
    )