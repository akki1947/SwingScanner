BREADTH_HISTORY_PATH = os.path.join("public", "breadth_history.json")
import json
import os
import pandas as pd
from universe import get_universe_bundle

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
        if df is None or len(df) < 205:
            continue
        c = df["Close"]
        last_c = float(c.iloc[-1])
        mcap = mcap_map.get(sym, 0.0)

        if sym in n100_set or mcap >= 85000:
            cap_tier = "LARGECAP"
        elif mcap >= 25000 or mcap == 0.0:
            cap_tier = "MIDCAP"
        else:
            cap_tier = "SMALLCAP"

        metrics_by_sym[sym] = {
            "in_n50": sym in n50_set,
            "in_n100": sym in n100_set,
            "cap_tier": cap_tier,
            "sector": sector_map.get(sym, "OTHER"),
            "rs55": float(c.pct_change(55).iloc[-1]) > 0,
            "sma20": last_c > float(c.rolling(20).mean().iloc[-1]),
            "sma50": last_c > float(c.rolling(50).mean().iloc[-1]),
            "sma100": last_c > float(c.rolling(100).mean().iloc[-1]),
            "sma200": last_c > float(c.rolling(200).mean().iloc[-1]),
        }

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
        rows.append({
            "index_name": label,
            "total": n,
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
            if isinstance(loaded.get("snapshots"), list):
                hist["snapshots"] = loaded["snapshots"]
        except Exception:
            pass

    scan_day = updated_ist.split(",")[0].strip()
    snap = {
        "date": scan_day,
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "commentary": out["commentary"],
        "cohorts": {r["index_name"]: {"total": r["total"], "pct": r["pct"]} for r in rows},
    }
    hist["snapshots"] = [s for s in hist["snapshots"] if s.get("date") != scan_day]
    hist["snapshots"].insert(0, snap)
    hist["snapshots"] = hist["snapshots"][:180]
    with open(BREADTH_HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2)

    return out
