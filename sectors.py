import numpy as np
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

def _basket_close(raw_map: dict[str, pd.DataFrame], tickers: tuple[str, ...]) -> pd.Series | None:
    series_list = []
    for sym in tickers:
        df = raw_map.get(sym)
        if df is not None and len(df) >= 35 and "Close" in df.columns:
            s = pd.to_numeric(df["Close"], errors="coerce").dropna()
            if len(s) >= 35 and s.iloc[0] > 0:
                series_list.append(s / s.iloc[-35])
    if not series_list:
        return None
    aligned = pd.concat(series_list, axis=1).ffill().dropna(how="all")
    return aligned.mean(axis=1) if len(aligned) >= 35 else None

def compute_sector_heatmap(raw_map: dict[str, pd.DataFrame], nifty_df: pd.DataFrame | None) -> list[dict]:
    """Computes 14-sector NSE Rotation Matrix (10D vs 30D Relative Strength vs NIFTY 50)."""
    nifty_ret10 = 0.0
    nifty_ret21 = 0.0
    nifty_ret30 = 0.0
    if nifty_df is not None and len(nifty_df) > 31:
        nc = nifty_df["Close"]
        nifty_ret10 = float(nc.pct_change(10).iloc[-1]) * 100.0
        nifty_ret21 = float(nc.pct_change(21).iloc[-1]) * 100.0
        nifty_ret30 = float(nc.pct_change(30).iloc[-1]) * 100.0

    heatmap = []
    for ticker, name in SECTOR_INDICES.items():
        df = raw_map.pop(ticker, None)
        c = df["Close"] if (df is not None and len(df) >= 32 and "Close" in df.columns) else None
        if c is None and name in BASKET_FALLBACKS:
            c = _basket_close(raw_map, BASKET_FALLBACKS[name])
        if c is None or len(c) < 32:
            continue

        last_c = float(c.iloc[-1])
        sma20 = float(c.rolling(20).mean().iloc[-1])
        ret10 = float(c.pct_change(10).iloc[-1]) * 100.0
        ret21 = float(c.pct_change(21).iloc[-1]) * 100.0
        ret30 = float(c.pct_change(30).iloc[-1]) * 100.0

        rs10 = round(ret10 - nifty_ret10, 2)
        rs30 = round(ret30 - nifty_ret30, 2)
        alpha21 = round(ret21 - nifty_ret21, 2)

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
            "ret10": round(ret10, 2),
            "ret21": round(ret21, 2),
            "ret30": round(ret30, 2),
            "rs10": rs10,
            "rs30": rs30,
            "alpha21": alpha21,
            "above_sma20": bool(last_c > sma20),
            "regime": regime,
            "sublabel": sublabel,
        })

    return sorted(
        heatmap,
        key=lambda x: (QUADRANT_ORDER.get(x["regime"], 9), -x["rs10"], -x["rs30"]),
    )