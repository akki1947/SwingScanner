import pandas as pd

SECTOR_INDICES = {
    "^CNXIT": "IT",
    "^NSEBANK": "BANKING",
    "^CNXPHARMA": "PHARMA",
    "^CNXAUTO": "AUTO",
    "^CNXENERGY": "ENERGY",
    "^CNXMETAL": "METAL",
    "^CNXFMCG": "FMCG",
    "^CNXREALTY": "REALTY",
    "^CNXINFRA": "INFRA",
}

def compute_sector_heatmap(raw_map: dict[str, pd.DataFrame], nifty_df: pd.DataFrame | None) -> list[dict]:
    """Ranks NSE sectoral indices by 21-day momentum & alpha vs. Nifty 50."""
    nifty_ret21 = 0.0
    if nifty_df is not None and len(nifty_df) > 25:
        nifty_ret21 = float(nifty_df["Close"].pct_change(21).iloc[-1]) * 100

    heatmap = []
    for ticker, name in SECTOR_INDICES.items():
        df = raw_map.pop(ticker, None)
        if df is None or len(df) < 55:
            continue
        c = df["Close"]
        last_c = float(c.iloc[-1])
        ema20 = float(c.ewm(span=20, adjust=False).mean().iloc[-1])
        sma50 = float(c.rolling(50).mean().iloc[-1])
        ret21 = float(c.pct_change(21).iloc[-1]) * 100
        alpha21 = ret21 - nifty_ret21

        if last_c > ema20 and last_c > sma50 and alpha21 > 0:
            regime = "LEADING"
        elif last_c > sma50:
            regime = "IMPROVING"
        else:
            regime = "LAGGING"

        heatmap.append({
            "sector": name,
            "ret21": round(ret21, 2),
            "alpha21": round(alpha21, 2),
            "regime": regime,
        })

    return sorted(heatmap, key=lambda x: x["alpha21"], reverse=True)
