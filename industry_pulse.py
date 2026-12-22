import base64, csv, io, json, os, time
import numpy as np
import pandas as pd
import requests
from universe import URLS_B64, HEADERS
from industry_subgroups_map import SUB_OVERRIDES

IND_PULSE_PATH = os.path.join("public", "industry_pulse.json")
IND_CACHE_FILE = "nifty500_industry_cache.json"
IND_TTL_SEC = 30 * 86400

MACRO_RULES = [
    ("AEROSPACE", "Aerospace & Defense"),
    ("DEFENSE", "Aerospace & Defense"),
    ("DEFENCE", "Aerospace & Defense"),
    ("PHARMA", "Pharmaceuticals"),
    ("BIOTECH", "Pharmaceuticals"),
    ("HOSPITAL", "Healthcare Services"),
    ("HEALTHCARE", "Healthcare Services"),
    ("DIAGNOSTIC", "Healthcare Services"),
    ("IT - HARDWARE", "IT - Hardware"),
    ("HARDWARE", "IT - Hardware"),
    ("SOFTWARE", "IT - Software & Services"),
    ("IT -", "IT - Software & Services"),
    ("INFORMATION TECHNOLOGY", "IT - Software & Services"),
    ("BANK", "Banks"),
    ("NBFC", "Non-Banking Financial (NBFC)"),
    ("HOUSING FINANCE", "Housing Finance"),
    ("FINTECH", "Financial Technology"),
    ("CAPITAL MARKET", "Capital Markets"),
    ("STOCKBROKING", "Capital Markets"),
    ("EXCHANGE", "Capital Markets"),
    ("ASSET MANAGEMENT", "Asset Management"),
    ("INSURANCE", "Insurance"),
    ("FINANCIAL", "Diversified Financials"),
    ("AUTO COMPONENT", "Auto Components"),
    ("AUTO TYRE", "Tyres & Rubber"),
    ("PASSENGER CAR", "Automobiles"),
    ("2/3 WHEELER", "Automobiles"),
    ("COMMERCIAL VEHICLE", "Automobiles"),
    ("AUTOMOBILE", "Automobiles"),
    ("SPECIALTY CHEMICAL", "Specialty Chemicals"),
    ("AGROCHEMICAL", "Agrochemicals & Fertilizers"),
    ("FERTILIZER", "Agrochemicals & Fertilizers"),
    ("CHEMICAL", "Chemicals"),
    ("PETROCHEMICAL", "Petrochemicals"),
    ("REFINER", "Oil Refining & Marketing"),
    ("CONSUMABLE FUEL", "Consumable Fuels"),
    ("OIL", "Oil & Gas Exploration"),
    ("GAS", "Gas Transmission & Distribution"),
    ("POWER GENERATION", "Power Generation"),
    ("POWER TRANSMISSION", "Power Transmission & Grid"),
    ("POWER", "Power & Utilities"),
    ("ELECTRICAL EQUIPMENT", "Heavy Electrical Equipment"),
    ("INDUSTRIAL PRODUCT", "Industrial Products"),
    ("INDUSTRIAL MANUFACTURING", "Industrial Machinery"),
    ("ENGINEERING", "Engineering & Capital Goods"),
    ("CONSTRUCTION", "Civil Construction"),
    ("CEMENT", "Cement & Construction Materials"),
    ("REALTY", "Residential & Commercial Realty"),
    ("RESIDENTIAL", "Residential & Commercial Realty"),
    ("IRON & STEEL", "Iron & Steel"),
    ("STEEL", "Iron & Steel"),
    ("ALUMINIUM", "Non-Ferrous Metals"),
    ("COPPER", "Non-Ferrous Metals"),
    ("ZINC", "Non-Ferrous Metals"),
    ("MINING", "Metals & Mining"),
    ("METAL", "Metals & Mining"),
    ("FMCG", "FMCG & Household Products"),
    ("PERSONAL PRODUCT", "Personal Care"),
    ("PACKAGED FOOD", "Packaged Foods & Beverages"),
    ("BEVERAGE", "Packaged Foods & Beverages"),
    ("BREWER", "Breweries & Distilleries"),
    ("CONSUMER DURABLE", "Consumer Durables"),
    ("CONSUMER ELECTRONIC", "Consumer Electronics"),
    ("RETAIL", "Retailing & E-Commerce"),
    ("E-COMMERCE", "Retailing & E-Commerce"),
    ("TEXTILE", "Textiles & Apparel"),
    ("GARMENT", "Textiles & Apparel"),
    ("APPAREL", "Textiles & Apparel"),
    ("TELECOM", "Telecom Services & Equipment"),
    ("MEDIA", "Media & Entertainment"),
    ("ENTERTAINMENT", "Media & Entertainment"),
    ("HOTEL", "Hotels & Hospitality"),
    ("HOSPITALITY", "Hotels & Hospitality"),
    ("AIRLINE", "Aviation & Transport"),
    ("LOGISTIC", "Logistics & Supply Chain"),
    ("PORT", "Ports & Marine Services"),
    ("SHIPPING", "Shipping & Offshore"),
    ("PAPER", "Paper & Forest Products"),
    ("PLASTIC", "Plastic Products"),
]

SECTOR_FALLBACK_SUB = {
    "IT": ("IT - Software & Services", "IT Consulting & Enterprise Software"),
    "BANKING": ("Banks", "Private & Public Sector Banks"),
    "PHARMA": ("Pharmaceuticals", "Formulations & Bulk Drugs"),
    "AUTO": ("Automobiles", "Passenger & Commercial Vehicles"),
    "ENERGY": ("Power & Utilities", "Integrated Power & Energy"),
    "METAL": ("Metals & Mining", "Steel & Base Metals"),
    "FMCG": ("FMCG & Household Products", "Consumer Staples & Foods"),
    "REALTY": ("Residential & Commercial Realty", "Real Estate Developers"),
    "INFRA": ("Engineering & Capital Goods", "Infrastructure & EPC"),
    "OTHER": ("Diversified Industrials", "Midcap Diversified Leaders"),
}

def _to_macro_industry(sub_name: str) -> str:
    u = sub_name.upper()
    for kw, macro in MACRO_RULES:
        if kw in u:
            return macro
    return sub_name

def _load_taxonomy(sector_map: dict[str, str]) -> dict[str, tuple[str, str]]:
    now = time.time()
    cached_tax = {}
    if os.path.exists(IND_CACHE_FILE):
        try:
            with open(IND_CACHE_FILE, "r", encoding="utf-8") as f:
                obj = json.load(f)
            if obj.get("tax") and len(obj["tax"]) >= 350 and (now - obj.get("ts", 0)) < IND_TTL_SEC:
                cached_tax = {k: (v[0], v[1]) for k, v in obj["tax"].items()}
        except Exception:
            cached_tax = {}
    if not cached_tax:
        rows = []
        for key in ("N500_A", "N500_B"):
            try:
                url = base64.b64decode(URLS_B64[key]).decode("ascii")
                resp = requests.get(url, headers=HEADERS, timeout=15)
                if resp.status_code == 200 and "Symbol" in resp.text:
                    rows = list(csv.DictReader(io.StringIO(resp.text)))
                    if len(rows) >= 400:
                        break
            except Exception:
                pass
        for r in rows:
            sym = (r.get("Symbol") or "").strip()
            ser = (r.get("Series") or "EQ").strip()
            ind_raw = (r.get("Industry") or "").strip()
            if sym and ser == "EQ" and ind_raw and not sym.startswith("DUMMY"):
                sub_lbl = ind_raw.title() if ind_raw.isupper() else ind_raw
                macro_lbl = _to_macro_industry(sub_lbl)
                cached_tax[f"{sym}.NS"] = (macro_lbl, sub_lbl)
        if len(cached_tax) >= 350:
            try:
                with open(IND_CACHE_FILE, "w", encoding="utf-8") as f:
                    json.dump({"ts": now, "tax": {k: [v[0], v[1]] for k, v in cached_tax.items()}}, f, indent=2)
            except Exception:
                pass
    full_tax = dict(cached_tax)
    for sym, sec in sector_map.items():
        if sym not in full_tax:
            full_tax[sym] = SECTOR_FALLBACK_SUB.get(sec, ("Diversified Industrials", "Midcap Diversified Leaders"))
    return full_tax

def _build_cohort_rows(buckets: dict[str, list[dict]]) -> tuple[list[dict], int]:
    out = []
    up_groups = 0
    for name, items in buckets.items():
        if not items:
            continue
        n = len(items)
        up_n = sum(1 for x in items if x["r1d"] > 0.0)
        r1d = round(float(np.mean([x["r1d"] for x in items])), 2)
        r1w = round(float(np.mean([x["r1w"] for x in items])), 2)
        r1m = round(float(np.mean([x["r1m"] for x in items])), 2)
        r3m = round(float(np.mean([x["r3m"] for x in items])), 2)
        if r1d > 0.0:
            up_groups += 1
        comp = 0.60 * r3m + 0.40 * r1m
        green4 = bool(r1d > 0.0 and r1w > 0.0 and r1m > 0.0 and r3m > 0.0)
        red4 = bool(r1d < 0.0 and r1w < 0.0 and r1m < 0.0 and r3m < 0.0)
        stks = sorted(items, key=lambda z: -z["r1d"])
        pct20 = round((sum(1 for x in items if x.get("ab20")) / n) * 100.0, 1)
        pct50 = round((sum(1 for x in items if x.get("ab50")) / n) * 100.0, 1)
        med_bull = bool(pct50 >= 50.0 or r1m > 0.0)
        near_bull = bool(pct20 >= 50.0 and (r1w > 0.0 or r1d > 0.0))
        regime = "LEADING" if (med_bull and near_bull) else ("EMERGING" if ((not med_bull) and (pct20 >= 50.0 or (r1w > 0.0 and r1d > 0.0))) else ("WEAKENING" if (med_bull and (not near_bull)) else "LAGGING"))
        out.append({
            "name": name,
            "regime": regime,
            "pct_sma20": pct20,
            "pct_sma50": pct50,
            "up": up_n,
            "total": n,
            "up_label": f"{up_n} of {n}",
            "up_pct": round((up_n / n) * 100.0, 1),
            "ret_1d": r1d,
            "ret_1w": r1w,
            "ret_1m": r1m,
            "ret_3m": r3m,
            "green_all_4": green4,
            "red_all_4": red4,
            "_comp": comp,
            "stocks": [{"ticker": z["ticker"], "close": z["close"], "r1d": z["r1d"], "r1w": z["r1w"], "r1m": z["r1m"], "r3m": z["r3m"], "ab20": bool(z.get("ab20")), "ab50": bool(z.get("ab50"))} for z in stks],
        })
    if out:
        s_comp = pd.Series([x["_comp"] for x in out])
        ranks = (s_comp.rank(pct=True) * 98.0 + 1.0).round().astype(int).tolist()
        for idx, row in enumerate(out):
            row["rs"] = int(max(1, min(99, ranks[idx])))
            row.pop("_comp", None)
    out.sort(key=lambda r: (-r["ret_1d"], -r["rs"], r["name"]))
    return out, up_groups

def compute_industry_pulse(raw_map: dict[str, pd.DataFrame], sector_map: dict[str, str], updated_ist: str, session_mode: str) -> dict:
    tax = _load_taxonomy(sector_map)
    ind_buckets: dict[str, list[dict]] = {}
    sub_buckets: dict[str, list[dict]] = {}
    evaluated = 0

    for sym, df in raw_map.items():
        if sym.startswith("^") or df is None or "Close" not in df.columns:
            continue
        c = pd.to_numeric(df["Close"], errors="coerce").dropna().to_numpy(dtype=float)
        if len(c) < 65 or c[-1] <= 0 or c[-2] <= 0 or c[-6] <= 0 or c[-22] <= 0 or c[-64] <= 0:
            continue
        evaluated += 1
        r1d = round(((c[-1] / c[-2]) - 1.0) * 100.0, 2)
        r1w = round(((c[-1] / c[-6]) - 1.0) * 100.0, 2)
        r1m = round(((c[-1] / c[-22]) - 1.0) * 100.0, 2)
        r3m = round(((c[-1] / c[-64]) - 1.0) * 100.0, 2)
        clean = sym.replace(".NS", "").replace(".BO", "")
        ab20 = bool(c[-1] > float(np.mean(c[-20:])))
        ab50 = bool(c[-1] > float(np.mean(c[-50:])))
        rec = {"ticker": clean, "close": round(float(c[-1]), 2), "r1d": r1d, "r1w": r1w, "r1m": r1m, "r3m": r3m, "ab20": ab20, "ab50": ab50}
        macro_lbl, sub_lbl = tax.get(sym, ("Diversified Industrials", "Midcap Diversified Leaders"))
        if clean in SUB_OVERRIDES: sub_lbl = SUB_OVERRIDES[clean]
        ind_buckets.setdefault(macro_lbl, []).append(rec)
        sub_buckets.setdefault(sub_lbl, []).append(rec)

    industries, ind_up = _build_cohort_rows(ind_buckets)
    subgroups, sub_up = _build_cohort_rows(sub_buckets)

    payload = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "evaluated_stocks": evaluated,
        "summary": {
            "industries_total": len(industries),
            "industries_up": ind_up,
            "subgroups_total": len(subgroups),
            "subgroups_up": sub_up,
        },
        "industries": industries,
        "subgroups": subgroups,
    }
    os.makedirs("public", exist_ok=True)
    with open(IND_PULSE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload
