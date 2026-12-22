import json
import os
import numpy as np
import pandas as pd
from universe import get_universe_bundle

BREADTH_HISTORY_PATH = os.path.join("public", "breadth_history.json")
BREADTH_PATH = os.path.join("public", "breadth.json")
FUND_CACHE_PATH = "fund_cache.json"
SECTOR_LIST = ["BANKING", "IT", "PHARMA", "AUTO", "ENERGY", "METAL", "FMCG", "REALTY", "INFRA"]

def _load_mcap_map() -> dict[str, float]:
    if os.path.exists(FUND_CACHE_PATH):
        try:
            with open(FUND_CACHE_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
            return {k: float(v.get("mcap_cr", 0.0)) for k, v in raw.items()}
        except Exception:
            pass
    return {}

def _build_commentary(rows: list[dict]) -> dict:
    by_name = {r["index_name"]: r for r in rows}
    sec_rows = [r for r in rows if r["index_name"] in SECTOR_LIST and r["total"] >= 3]

    rising = sorted(
        [r for r in sec_rows if r["pct"]["sma20"] >= 55 and r["pct"]["rs55"] >= 55],
        key=lambda x: (x["pct"]["sma20"] + x["pct"]["rs55"]),
        reverse=True,
    )
    ready_to_rise = sorted(
        [r for r in sec_rows if (r["pct"]["sma20"] - r["pct"]["sma50"]) >= 10 and r not in rising],
        key=lambda x: (x["pct"]["sma20"] - x["pct"]["sma50"]),
        reverse=True,
    )
    lagging = sorted(
        [r for r in sec_rows if r["pct"]["sma20"] <= 35 or (r["pct"]["sma50"] - r["pct"]["sma20"]) >= 12],
        key=lambda x: x["pct"]["sma20"],
    )

    lc = by_name.get("LARGECAP", {}).get("pct", {}).get("sma20", 0)
    mc = by_name.get("MIDCAP", {}).get("pct", {}).get("sma20", 0)
    sc = by_name.get("SMALLCAP", {}).get("pct", {}).get("sma20", 0)

    if mc > lc + 8 or sc > lc + 8:
        cap_flow = f"Risk-On Broadening: Institutional money is rotating aggressively into Midcaps ({mc}% > SMA20) and Smallcaps ({sc}% > SMA20) ahead of Largecaps ({lc}%)."
    elif lc > mc + 8 and lc > sc + 8:
        cap_flow = f"Defensive Institutional Flight: Smart money is concentrating in Largecaps ({lc}% > SMA20) while Midcaps ({mc}%) and Smallcaps ({sc}%) face distribution."
    else:
        cap_flow = f"Balanced Liquidity Participation: Largecaps ({lc}% > SMA20), Midcaps ({mc}%), and Smallcaps ({sc}%) are moving in synchronized breadth alignment."

    rising_txt = (
        ", ".join([f"{r['index_name']} ({r['pct']['sma20']}% > SMA20, {r['pct']['rs55']}% RS55>0)" for r in rising[:3]])
        if rising else "No sector currently above 55% threshold on both SMA20 and RS55."
    )
    inflection_txt = (
        ", ".join([f"{r['index_name']} (SMA20 at {r['pct']['sma20']}% vs SMA50 at {r['pct']['sma50']}%)" for r in ready_to_rise[:3]])
        if ready_to_rise else "No early bottom-up inflection divergence detected today."
    )
    lagging_txt = (
        ", ".join([f"{r['index_name']} ({r['pct']['sma20']}% > SMA20)" for r in lagging[:3]])
        if lagging else "No major sector in acute short-term distribution."
    )

    return {
        "cap_flow": cap_flow,
        "rising": rising_txt,
        "ready_to_rise": inflection_txt,
        "lagging": lagging_txt,
    }

def compute_breadth(
    raw_map: dict[str, pd.DataFrame],
    sector_map: dict[str, str],
    updated_ist: str,
    session_mode: str,
) -> dict:
    bundle = get_universe_bundle()
    n50_set = set(bundle.get("nifty50", []))
    n100_set = set(bundle.get("nifty100", []))
    mcap_map = _load_mcap_map()

    metrics_by_sym = {}
    for sym, df in raw_map.items():
        if sym.startswith("^") or df is None or len(df) < 205:
            continue
        c = pd.to_numeric(df["Close"], errors="coerce").dropna()
        if len(c) < 205:
            continue
        last_c = float(c.iloc[-1])
        mcap = mcap_map.get(sym, 0.0)
        if sym in n100_set or mcap >= 85000:
            cap_tier = "LARGECAP"
        elif mcap >= 25000 or mcap == 0.0:
            cap_tier = "MIDCAP"
        else:
            cap_tier = "SMALLCAP"

        r1d = round(((last_c / float(c.iloc[-2])) - 1.0) * 100.0, 2)
        r1w = round(((last_c / float(c.iloc[-6])) - 1.0) * 100.0, 2)
        r10 = float(c.pct_change(10).iloc[-1]) * 100.0
        r30 = float(c.pct_change(30).iloc[-1]) * 100.0
        r10_t5 = float(c.pct_change(10).iloc[-6]) * 100.0
        r30_t5 = float(c.pct_change(30).iloc[-6]) * 100.0
        r1m = round(float(c.pct_change(21).iloc[-1]) * 100.0, 2)
        r3m = round(float(c.pct_change(63).iloc[-1]) * 100.0, 2)
        ab20 = bool(last_c > float(c.rolling(20).mean().iloc[-1]))
        ab50 = bool(last_c > float(c.rolling(50).mean().iloc[-1]))

        metrics_by_sym[sym] = {
            "ticker": sym.replace(".NS", "").replace(".BO", ""),
            "close": round(last_c, 2),
            "in_n50": sym in n50_set,
            "in_n100": sym in n100_set,
            "cap_tier": cap_tier,
            "sector": sector_map.get(sym, "OTHER"),
            "rs55": float(c.pct_change(55).iloc[-1]) > 0,
            "sma20": ab20,
            "sma50": ab50,
            "sma100": last_c > float(c.rolling(100).mean().iloc[-1]),
            "sma200": last_c > float(c.rolling(200).mean().iloc[-1]),
            "r1d": r1d,
            "r1w": r1w,
            "r1m": r1m,
            "r3m": r3m,
            "r10": r10,
            "r30": r30,
            "r10_t5": r10_t5,
            "r30_t5": r30_t5,
        }

    n50_items = [m for m in metrics_by_sym.values() if m["in_n50"]] or list(metrics_by_sym.values())
    base_r10 = float(np.mean([m["r10"] for m in n50_items])) if n50_items else 0.0
    base_r30 = float(np.mean([m["r30"] for m in n50_items])) if n50_items else 0.0
    base_r10_t5 = float(np.mean([m["r10_t5"] for m in n50_items])) if n50_items else 0.0
    base_r30_t5 = float(np.mean([m["r30_t5"] for m in n50_items])) if n50_items else 0.0

    cohorts = [
        ("NIFTY 50", [m for m in metrics_by_sym.values() if m["in_n50"]]),
        ("NIFTY 100", [m for m in metrics_by_sym.values() if m["in_n100"]]),
        ("LARGECAP", [m for m in metrics_by_sym.values() if m["cap_tier"] == "LARGECAP"]),
        ("MIDCAP", [m for m in metrics_by_sym.values() if m["cap_tier"] == "MIDCAP"]),
        ("SMALLCAP", [m for m in metrics_by_sym.values() if m["cap_tier"] == "SMALLCAP"]),
    ] + [(sec, [m for m in metrics_by_sym.values() if m["sector"] == sec]) for sec in SECTOR_LIST]

    rows = []
    for label, items in cohorts:
        n = len(items)
        if n == 0:
            continue
        c_rs = sum(1 for m in items if m["rs55"])
        c_20 = sum(1 for m in items if m["sma20"])
        c_50 = sum(1 for m in items if m["sma50"])
        c_100 = sum(1 for m in items if m["sma100"])
        c_200 = sum(1 for m in items if m["sma200"])
        rs10 = round(float(np.mean([m["r10"] for m in items])) - base_r10, 2)
        rs30 = round(float(np.mean([m["r30"] for m in items])) - base_r30, 2)
        rs10_t5 = round(float(np.mean([m["r10_t5"] for m in items])) - base_r10_t5, 2)
        rs30_t5 = round(float(np.mean([m["r30_t5"] for m in items])) - base_r30_t5, 2)
        if rs30 >= 0 and rs10 >= 0:
            regime = "LEADING"
        elif rs30 < 0 and rs10 >= 0:
            regime = "IMPROVING"
        elif rs30 >= 0 and rs10 < 0:
            regime = "WEAKENING"
        else:
            regime = "LAGGING"
        stks = sorted(items, key=lambda z: -z["r1d"])
        rows.append({
            "index_name": label,
            "total": n,
            "regime": regime,
            "rs10": rs10,
            "rs30": rs30,
            "rs10_t5": rs10_t5,
            "rs30_t5": rs30_t5,
            "pct": {
                "rs55": round((c_rs / n) * 100),
                "sma20": round((c_20 / n) * 100),
                "sma50": round((c_50 / n) * 100),
                "sma100": round((c_100 / n) * 100),
                "sma200": round((c_200 / n) * 100),
            },
            "count": {
                "rs55": c_rs,
                "sma20": c_20,
                "sma50": c_50,
                "sma100": c_100,
                "sma200": c_200,
            },
            "stocks": [{"ticker": z["ticker"], "close": z["close"], "r1d": z["r1d"], "r1w": z["r1w"], "r1m": z["r1m"], "r3m": z["r3m"], "ab20": z["sma20"], "ab50": z["sma50"]} for z in stks[:40]],
        })

    out = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "total_evaluated": len(metrics_by_sym),
        "rows": rows,
        "commentary": _build_commentary(rows),
    }
    os.makedirs("public", exist_ok=True)
    with open(BREADTH_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    hist = {"updated_ist": updated_ist, "snapshots": []}
    if os.path.exists(BREADTH_HISTORY_PATH):
        try:
            with open(BREADTH_HISTORY_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict) and isinstance(loaded.get("snapshots"), list):
                hist["snapshots"] = loaded["snapshots"]
        except Exception:
            pass
    day_key = updated_ist.split(",")[0].strip()
    snap = {
        "date": day_key,
        "updated_ist": updated_ist,
        "rows": [{"index_name": r["index_name"], "total": r["total"], "pct": r["pct"]} for r in rows],
    }
    hist["snapshots"] = [s for s in hist["snapshots"] if s.get("date") != day_key] + [snap]
    hist["snapshots"] = hist["snapshots"][-90:]
    with open(BREADTH_HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2)

    return out
