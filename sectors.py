import json
import os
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

SECTOR_CONSTITUENTS = {
    "NIFTY Pharma": ("SUNPHARMA.NS", "CIPLA.NS", "DRREDDY.NS", "DIVISLAB.NS", "LUPIN.NS", "AUROPHARMA.NS", "TORNTPHARM.NS", "ZYDUSLIFE.NS", "ALKEM.NS", "MANKIND.NS", "GLENMARK.NS", "BIOCON.NS", "LAURUSLABS.NS", "GRANULES.NS", "IPCALAB.NS", "GLAND.NS", "APOLLOHOSP.NS", "MAXHEALTH.NS", "FORTIS.NS", "LALPATHLAB.NS"),
    "NIFTY Auto": ("MARUTI.NS", "M&M.NS", "TATAMOTORS.NS", "BAJAJ-AUTO.NS", "EICHERMOT.NS", "TVSMOTOR.NS", "HEROMOTOCO.NS", "ASHOKLEY.NS", "BHARATFORG.NS", "MOTHERSON.NS", "BOSCHLTD.NS", "UNOMINDA.NS", "SONACOMS.NS", "MRF.NS", "BALKRISIND.NS", "APOLLOTYRE.NS", "EXIDEIND.NS", "ESCORTS.NS"),
    "NIFTY PSE": ("NTPC.NS", "POWERGRID.NS", "ONGC.NS", "COALINDIA.NS", "BEL.NS", "HAL.NS", "PFC.NS", "RECLTD.NS", "NHPC.NS", "GAIL.NS", "IOC.NS", "BPCL.NS", "HINDPETRO.NS", "BHEL.NS", "SAIL.NS", "NMDC.NS", "IRFC.NS", "CONCOR.NS"),
    "NIFTY Media": ("ZEEL.NS", "SUNTV.NS", "PVRINOX.NS", "TV18BRDCST.NS", "NETWORK18.NS", "NAZARA.NS", "SAREGAMA.NS", "DBCORP.NS", "JAGRAN.NS"),
    "NIFTY Cmdty": ("RELIANCE.NS", "TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "ULTRACEMCO.NS", "GRASIM.NS", "VEDL.NS", "AMBUJACEM.NS", "PIDILITIND.NS", "SRF.NS", "ADANIPORTS.NS", "SHREECEM.NS", "DALBHARAT.NS", "PIIND.NS", "UPL.NS", "DEEPAKNTR.NS"),
    "NIFTY FMCG": ("HINDUNILVR.NS", "ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS", "TATACONSUM.NS", "GODREJCP.NS", "DABUR.NS", "MARICO.NS", "COLPAL.NS", "VBL.NS", "UNITDSPR.NS", "UBL.NS", "RADICO.NS", "EMAMILTD.NS", "PGHH.NS"),
    "NIFTY PSU Bk": ("SBIN.NS", "BANKBARODA.NS", "PNB.NS", "CANBK.NS", "UNIONBANK.NS", "INDIANB.NS", "BANKINDIA.NS", "MAHABANK.NS", "IOB.NS", "CENTRALBK.NS", "UCOBANK.NS"),
    "NIFTY Bank": ("HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS", "AXISBANK.NS", "INDUSINDBK.NS", "BANKBARODA.NS", "PNB.NS", "FEDERALBNK.NS", "IDFCFIRSTB.NS", "AUBANK.NS", "BANDHANBNK.NS"),
    "NIFTY IT": ("TCS.NS", "INFY.NS", "HCLTECH.NS", "WIPRO.NS", "TECHM.NS", "LTIM.NS", "PERSISTENT.NS", "COFORGE.NS", "MPHASIS.NS", "LTTS.NS", "KPITTECH.NS", "TATAELXSI.NS", "CYIENT.NS", "BSOFT.NS"),
    "NIFTY MNC": ("HINDUNILVR.NS", "NESTLEIND.NS", "MARUTI.NS", "SIEMENS.NS", "ABB.NS", "BOSCHLTD.NS", "BRITANNIA.NS", "COLPAL.NS", "CUMMINSIND.NS", "HONAUT.NS", "ABBOTINDIA.NS", "SCHAEFFLER.NS", "3MINDIA.NS", "PGHH.NS", "WHIRLPOOL.NS"),
    "NIFTY Infra": ("LT.NS", "BHARTIARTL.NS", "NTPC.NS", "POWERGRID.NS", "ULTRACEMCO.NS", "ADANIPORTS.NS", "GRASIM.NS", "INDIGO.NS", "SIEMENS.NS", "ABB.NS", "DLF.NS", "GAIL.NS", "TRENT.NS", "INDHOTEL.NS", "CUMMINSIND.NS", "CGPOWER.NS", "POLYCAB.NS"),
    "NIFTY Energy": ("RELIANCE.NS", "NTPC.NS", "ONGC.NS", "POWERGRID.NS", "COALINDIA.NS", "TATAPOWER.NS", "ADANIGREEN.NS", "ADANIPOWER.NS", "JSWENERGY.NS", "IOC.NS", "BPCL.NS", "HINDPETRO.NS", "GAIL.NS", "PETRONET.NS", "NHPC.NS", "OIL.NS"),
    "NIFTY Metal": ("TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "VEDL.NS", "JINDALSTEL.NS", "NMDC.NS", "SAIL.NS", "NATIONALUM.NS", "HINDZINC.NS", "APLAPOLLO.NS", "JSL.NS", "WELCORP.NS", "RATNAMANI.NS"),
    "NIFTY Realty": ("DLF.NS", "LODHA.NS", "GODREJPROP.NS", "OBEROIRLTY.NS", "PRESTIGE.NS", "PHOENIXLTD.NS", "BRIGADE.NS", "SOBHA.NS", "MAHLIFE.NS", "SUNTECK.NS"),
}

BASKET_FALLBACKS = {
    "NIFTY PSE": SECTOR_CONSTITUENTS["NIFTY PSE"],
    "NIFTY Media": SECTOR_CONSTITUENTS["NIFTY Media"],
    "NIFTY Cmdty": SECTOR_CONSTITUENTS["NIFTY Cmdty"],
    "NIFTY PSU Bk": SECTOR_CONSTITUENTS["NIFTY PSU Bk"],
    "NIFTY MNC": SECTOR_CONSTITUENTS["NIFTY MNC"],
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

def _build_sector_stocks(raw_map: dict[str, pd.DataFrame], tickers: tuple[str, ...]) -> tuple[list[dict], str, float, float]:
    stks = []
    for sym in tickers:
        df = raw_map.get(sym)
        if df is None or "Close" not in df.columns:
            continue
        c = pd.to_numeric(df["Close"], errors="coerce").dropna().to_numpy(dtype=float)
        if len(c) < 65 or c[-1] <= 0 or c[-2] <= 0 or c[-6] <= 0 or c[-22] <= 0 or c[-64] <= 0:
            continue
        r1d = round(((c[-1] / c[-2]) - 1.0) * 100.0, 2)
        r1w = round(((c[-1] / c[-6]) - 1.0) * 100.0, 2)
        r1m = round(((c[-1] / c[-22]) - 1.0) * 100.0, 2)
        r3m = round(((c[-1] / c[-64]) - 1.0) * 100.0, 2)
        ab20 = bool(c[-1] > float(np.mean(c[-20:])))
        ab50 = bool(c[-1] > float(np.mean(c[-50:])))
        stks.append({
            "ticker": sym.replace(".NS", "").replace(".BO", ""),
            "close": round(float(c[-1]), 2),
            "r1d": r1d,
            "r1w": r1w,
            "r1m": r1m,
            "r3m": r3m,
            "ab20": ab20,
            "ab50": ab50,
        })
    stks.sort(key=lambda z: -z["r1d"])
    n = len(stks)
    if n == 0:
        return [], "0 of 0", 0.0, 0.0
    up_n = sum(1 for x in stks if x["r1d"] > 0.0)
    pct20 = round((sum(1 for x in stks if x["ab20"]) / n) * 100.0, 1)
    pct50 = round((sum(1 for x in stks if x["ab50"]) / n) * 100.0, 1)
    return stks, f"{up_n} of {n}", pct20, pct50

def compute_sector_heatmap(raw_map: dict[str, pd.DataFrame], nifty_df: pd.DataFrame | None) -> list[dict]:
    """Computes institutional 14-sector NSE Rotation Matrix with constituent stock breakdowns."""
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

        stks, up_lbl, pct20, pct50 = _build_sector_stocks(raw_map, SECTOR_CONSTITUENTS.get(name, ()))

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
            "up_label": up_lbl,
            "pct_sma20": pct20,
            "pct_sma50": pct50,
            "stocks": stks,
        })

    return sorted(
        heatmap,
        key=lambda x: (QUADRANT_ORDER.get(x["regime"], 9), -x["rs10"], -x["rs30"]),
    )


def compute_sector_race(raw_map: dict[str, pd.DataFrame], nifty_df: pd.DataFrame | None, updated_ist: str, session_mode: str) -> dict:
    """Builds normalized Value of Rs 100 Invested trajectories across YTD, 1Y, 6M, and 3M horizons."""
    mcap_map = _load_mcap_map()
    series_map: dict[str, pd.Series] = {}

    if nifty_df is not None and "Close" in nifty_df.columns:
        nc = pd.to_numeric(nifty_df["Close"], errors="coerce").dropna()
        if len(nc) >= 30:
            nc.index = pd.to_datetime(nc.index).tz_localize(None).normalize()
            series_map["Nifty 50"] = nc[~nc.index.duplicated(keep="last")]

    for ticker, name in SECTOR_INDICES.items():
        df = raw_map.get(ticker)
        c = pd.to_numeric(df["Close"], errors="coerce").dropna() if (df is not None and "Close" in df.columns) else None
        if (c is None or len(c) < 30) and name in BASKET_FALLBACKS:
            c = _cap_weighted_close(raw_map, BASKET_FALLBACKS[name], mcap_map)
        if c is not None and len(c) >= 30:
            c = c.copy()
            c.index = pd.to_datetime(c.index).tz_localize(None).normalize()
            clean_name = name.replace("NIFTY ", "")
            series_map[clean_name] = c[~c.index.duplicated(keep="last")]

    if "Nifty 50" not in series_map or len(series_map) < 3:
        return {"updated_ist": updated_ist, "session_mode": session_mode, "horizons": {}}

    base_idx = series_map["Nifty 50"].index
    aligned_df = pd.DataFrame({k: s.reindex(base_idx).ffill() for k, s in series_map.items()}).dropna(how="all")
    if len(aligned_df) < 25:
        return {"updated_ist": updated_ist, "session_mode": session_mode, "horizons": {}}

    last_dt = aligned_df.index[-1]
    ytd_start = pd.Timestamp(year=last_dt.year, month=1, day=1)
    ytd_slice = aligned_df[aligned_df.index >= ytd_start]
    if len(ytd_slice) < 15:
        ytd_slice = aligned_df.tail(252)

    horizon_slices = {
        "YTD": ytd_slice,
        "1Y": aligned_df.tail(252),
        "6M": aligned_df.tail(126),
        "3M": aligned_df.tail(63),
    }

    horizons_out = {}
    for h_key, sub in horizon_slices.items():
        sub = sub.dropna(axis=1, thresh=max(10, int(len(sub) * 0.7))).bfill().ffill()
        if len(sub) < 10 or "Nifty 50" not in sub.columns:
            continue
        dates = [d.strftime("%Y-%m-%d") for d in sub.index]
        date_labels = [d.strftime("%d %b %y") for d in sub.index]
        items = []
        for col in sub.columns:
            vals = sub[col].to_numpy(dtype=float)
            if vals[0] <= 0:
                continue
            norm = [round(float((v / vals[0]) * 100.0), 2) for v in vals]
            ret_pct = round(norm[-1] - 100.0, 2)
            min_v = min(norm)
            min_idx = norm.index(min_v)
            max_v = max(norm)
            max_idx = norm.index(max_v)
            items.append({
                "name": col,
                "is_benchmark": col == "Nifty 50",
                "values": norm,
                "end_val": norm[-1],
                "ret_pct": ret_pct,
                "min_ret": round(min_v - 100.0, 1),
                "min_month": sub.index[min_idx].strftime("%b"),
                "max_ret": round(max_v - 100.0, 1),
                "max_month": sub.index[max_idx].strftime("%b"),
            })
        sec_only = sorted([x for x in items if not x["is_benchmark"]], key=lambda z: z["ret_pct"], reverse=True)
        for rank_i, obj in enumerate(sec_only):
            obj["rank"] = rank_i + 1
        bench = [x for x in items if x["is_benchmark"]]
        if bench:
            bench[0]["rank"] = 0
        horizons_out[h_key] = {
            "dates": dates,
            "date_labels": date_labels,
            "start_label": sub.index[0].strftime("%b %d, %Y"),
            "end_label": sub.index[-1].strftime("%b %d, %Y"),
            "gainers": sum(1 for x in sec_only if x["ret_pct"] > 0),
            "total_sectors": len(sec_only),
            "series": sec_only + bench,
        }

    out = {"updated_ist": updated_ist, "session_mode": session_mode, "horizons": horizons_out}
    os.makedirs("public", exist_ok=True)
    with open("public/sector_race.json", "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    return out
