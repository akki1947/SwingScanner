import numpy as np
import pandas as pd

ARCHETYPE_MAP = {
    "IT": "TREND_MR",
    "PHARMA": "TREND_MR",
    "FMCG": "TREND_MR",
    "BANKING": "BETA_CYCLE",
    "AUTO": "BETA_CYCLE",
    "REALTY": "BETA_CYCLE",
    "METAL": "IMPULSE",
    "ENERGY": "IMPULSE",
    "INFRA": "IMPULSE",
    "OTHER": "IMPULSE",
}

PROFILES = {
    "TREND_MR": {
        "rsi14_low": 42.0,
        "rsi14_high": 65.0,
        "stop_mult": {"SWING": 1.9, "MONTHLY": 2.3, "POSITIONAL": 2.8},
        "t1_mult":   {"SWING": 1.0, "MONTHLY": 1.3, "POSITIONAL": 1.7},
    },
    "BETA_CYCLE": {
        "rsi14_low": 40.0,
        "rsi14_high": 64.0,
        "stop_mult": {"SWING": 2.2, "MONTHLY": 2.6, "POSITIONAL": 3.1},
        "t1_mult":   {"SWING": 1.05, "MONTHLY": 1.35, "POSITIONAL": 1.75},
    },
    "IMPULSE": {
        "rsi14_low": 46.0,
        "rsi14_high": 68.0,
        "stop_mult": {"SWING": 2.1, "MONTHLY": 2.5, "POSITIONAL": 3.0},
        "t1_mult":   {"SWING": 1.05, "MONTHLY": 1.4, "POSITIONAL": 1.8},
    },
}

BOUNDS = {
    "SWING": (4, 10),
    "MONTHLY": (12, 25),
    "POSITIONAL": (35, 63),
}

MIN_IS_TRADES = 8
MIN_OOS_TRADES = 8
MIN_SECTOR_WIN_RATE = 65.0
MIN_OOS_EXPECTANCY = 0.35

def get_archetype(sector: str) -> tuple[str, dict]:
    key = ARCHETYPE_MAP.get((sector or "OTHER").upper(), "IMPULSE")
    return key, PROFILES[key]

def estimate_hold_days(df: pd.DataFrame, idx: int, horizon: str) -> int:
    lo_b, hi_b = BOUNDS[horizon]
    start = max(0, idx - 90)
    closes = df["close"].iloc[start : idx + 1].values
    if len(closes) < 20:
        return hi_b
    ema = pd.Series(closes).ewm(span=8, adjust=False).mean().values
    legs, run = [], 0
    for flag in closes > ema:
        if flag:
            run += 1
        elif run > 0:
            legs.append(run)
            run = 0
    if run > 0:
        legs.append(run)
    med_leg = int(round(float(np.median(legs)))) if legs else 6
    scale = {"SWING": 1.2, "MONTHLY": 2.6, "POSITIONAL": 6.5}[horizon]
    return int(np.clip(round(med_leg * scale), lo_b, hi_b))

def archetype_entry_ok(row: pd.Series, arch_key: str, prof: dict) -> bool:
    rsi14 = float(row["rsi14"])
    if not (prof["rsi14_low"] <= rsi14 <= prof["rsi14_high"]):
        return False
    if arch_key == "IMPULSE":
        return float(row["close"]) > float(row["ema10"]) and float(row["ret63"]) > 0
    return float(row["close"]) > float(row.get("ema5", row["ema10"]))

def qualify_sectors(sec_records: dict[str, list[tuple]]) -> tuple[dict[str, dict], list[str]]:
    scorecard: dict[str, dict] = {}
    approved: list[str] = []
    for sec in sorted(sec_records.keys()):
        rows = sec_records[sec]
        if not rows:
            continue
        sdf = pd.DataFrame(rows, columns=["dt", "ret"]).sort_values("dt")
        cutoff = sdf["dt"].iloc[len(sdf) // 2]
        ins = sdf[sdf["dt"] < cutoff]["ret"]
        oos = sdf[sdf["dt"] >= cutoff]["ret"]

        is_wr = round(float((ins > 0).mean() * 100), 1) if len(ins) else 0.0
        is_exp = round(float(ins.mean() * 100), 2) if len(ins) else 0.0
        oos_wr = round(float((oos > 0).mean() * 100), 1) if len(oos) else 0.0
        oos_exp = round(float(oos.mean() * 100), 2) if len(oos) else 0.0
        full_wr = round(float((sdf["ret"] > 0).mean() * 100), 1)
        full_exp = round(float(sdf["ret"].mean() * 100), 2)

        passed = (
            sec != "OTHER"
            and len(ins) >= MIN_IS_TRADES
            and len(oos) >= MIN_OOS_TRADES
            and is_wr >= MIN_SECTOR_WIN_RATE
            and oos_wr >= MIN_SECTOR_WIN_RATE
            and is_exp > 0.0
            and oos_exp >= MIN_OOS_EXPECTANCY
        )
        if passed:
            approved.append(sec)

        scorecard[sec] = {
            "trades": int(len(sdf)),
            "is_trades": int(len(ins)),
            "oos_trades": int(len(oos)),
            "win_rate": full_wr,
            "expectancy": full_exp,
            "is_win_rate": is_wr,
            "oos_win_rate": oos_wr,
            "oos_expectancy": oos_exp,
            "qualified": bool(passed),
        }
    return scorecard, approved
