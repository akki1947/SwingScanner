import json
import os
import pandas as pd
from config import HORIZONS, MIN_CONVICTION_SCORE
from sector_profiles import get_archetype, estimate_hold_days, archetype_entry_ok, qualify_sectors

LAB_PATH = os.path.join("public", "sector_lab.json")

def run_sector_lab(
    processed: dict[str, pd.DataFrame],
    fundamentals: dict[str, dict],
    nifty_df: pd.DataFrame | None,
    sector_map: dict[str, str],
    updated_ist: str,
    session_mode: str,
) -> dict:
    """Isolated walk-forward sector research engine; never alters live screener outputs."""
    nifty_bull = None
    if nifty_df is not None and not nifty_df.empty:
        c = nifty_df["Close"]
        s50 = c.rolling(50).mean()
        nifty_bull = (c > s50) & (s50 > s50.shift(5))

    cost = 0.0045
    sec_buckets: dict[str, list[tuple]] = {}

    for h_key, cfg in HORIZONS.items():
        sig_col = f"sig_{h_key.lower()}"
        for sym, df in processed.items():
            sec = sector_map.get(sym, "OTHER")
            arch_key, prof = get_archetype(sec)
            import numpy as np
            idx = np.where(df[sig_col].values)[0]
            last_pos = -999
            for i in idx:
                i = int(i)
                sig_date = df.index[i]
                if i + 1 >= len(df):
                    continue
                hold_d = estimate_hold_days(df, i, h_key)
                if i - last_pos < hold_d:
                    continue
                if not archetype_entry_ok(df.iloc[i], arch_key, prof):
                    continue
                if nifty_bull is not None and sig_date in nifty_bull.index and not bool(nifty_bull.loc[sig_date]):
                    continue
                prev_c = float(df["close"].iloc[i])
                entry = float(df["open"].iloc[i + 1])
                if (entry - prev_c) / prev_c > 0.02:
                    continue
                atr = float(df["atr"].iloc[i])
                stop = entry - prof["stop_mult"][h_key] * atr
                t1 = entry + prof["t1_mult"][h_key] * atr
                tgt = entry + cfg["target_atr"] * atr
                if ((tgt - entry) / entry) * 100 < cfg["min_target_pct"]:
                    continue

                last_pos = i
                t1_hit = False
                realized = None
                end_idx = min(i + hold_d, len(df) - 1)
                for j in range(i + 1, end_idx + 1):
                    lo = float(df["low"].iloc[j])
                    hi = float(df["high"].iloc[j])
                    if lo <= stop:
                        rem = (stop - entry) / entry
                        realized = (0.60 * ((t1 - entry) / entry) + 0.40 * rem) if t1_hit else rem
                        break
                    if not t1_hit and hi >= t1:
                        t1_hit = True
                        stop = max(stop, entry * 1.006)
                    if hi >= tgt:
                        rem = (tgt - entry) / entry
                        realized = (0.60 * ((t1 - entry) / entry) + 0.40 * rem) if t1_hit else rem
                        break
                if realized is None:
                    rem = (float(df["close"].iloc[end_idx]) - entry) / entry
                    realized = (0.60 * ((t1 - entry) / entry) + 0.40 * rem) if t1_hit else rem
                sec_buckets.setdefault(sec, []).append((sig_date, realized - cost))

    scorecard, approved = qualify_sectors(sec_buckets)
    approved_set = set(approved)

    lab_signals = []
    if processed and approved_set:
        rows = [(t, df.iloc[-1], df.iloc[-1]["ret63"]) for t, df in processed.items()]
        pctl = pd.Series({t: r for t, _, r in rows}).rank(pct=True) * 100
        for h_key, cfg in HORIZONS.items():
            sig_col = f"sig_{h_key.lower()}"
            for t, r, _ in rows:
                sec = sector_map.get(t, "OTHER")
                if sec not in approved_set or not bool(r[sig_col]) or pctl[t] < cfg["min_rs"]:
                    continue
                arch_key, prof = get_archetype(sec)
                if not archetype_entry_ok(r, arch_key, prof):
                    continue
                fund = fundamentals.get(t, {"pass": True, "roe": 0.0, "roce": 0.0, "mcap_cr": 0.0})
                if not fund.get("pass", True):
                    continue
                entry = float(r["close"])
                atr = float(r["atr"])
                stop = entry - prof["stop_mult"][h_key] * atr
                tgt = entry + cfg["target_atr"] * atr
                reward_pct = ((tgt - entry) / entry) * 100
                if reward_pct < cfg["min_target_pct"]:
                    continue
                roe_val = fund.get("roe", 0.0)
                fund_pts = 20 if roe_val >= 18 else (15 if roe_val >= 12 else 8)
                vol_pts = min(float(r["up_dn_vol"]), 2.5) / 2.5 * 25
                score = min(float(r["adx"]), 40) / 40 * 25 + float(pctl[t]) / 100 * 30 + vol_pts + fund_pts
                if score < MIN_CONVICTION_SCORE:
                    continue
                df_full = processed[t]
                hold_d = estimate_hold_days(df_full, len(df_full) - 1, h_key)
                lab_signals.append({
                    "ticker": t.replace(".NS", "").replace(".BO", ""),
                    "sector": sec,
                    "archetype": arch_key,
                    "horizon": h_key,
                    "hold_days": hold_d,
                    "score": round(score, 1),
                    "close": round(entry, 2),
                    "stop": round(stop, 2),
                    "target": round(tgt, 2),
                    "reward_pct": round(reward_pct, 2),
                })
        lab_signals.sort(key=lambda x: x["score"], reverse=True)

    watchlist = []
    if processed and approved_set:
        rows = [(t, df.iloc[-1], df.iloc[-1]["ret63"]) for t, df in processed.items()]
        pctl = pd.Series({t: r for t, _, r in rows}).rank(pct=True) * 100
        for t, r, _ in rows:
            sec = sector_map.get(t, "OTHER")
            if sec not in approved_set:
                continue
            entry = float(r["close"])
            ema20 = float(r["ema20"])
            dist_pct = ((entry - ema20) / ema20) * 100 if ema20 > 0 else 0.0
            if dist_pct < -5.0 or dist_pct > 8.0:
                continue
            status = "Near Support" if abs(dist_pct) <= 2.0 else ("Above Trend" if dist_pct > 2.0 else "Pulling Back")
            watchlist.append({
                "ticker": t.replace(".NS", "").replace(".BO", ""),
                "sector": sec,
                "close": round(entry, 2),
                "rs_rank": round(float(pctl[t]), 0),
                "rsi14": round(float(r["rsi14"]), 1),
                "ema20_gap": round(dist_pct, 2),
                "status": status,
            })
        watchlist.sort(key=lambda x: x["rs_rank"], reverse=True)
        watchlist = watchlist[:8]

    out = {
        "updated_ist": updated_ist,
        "session_mode": session_mode,
        "qualified_sectors": approved,
        "sectors": scorecard,
        "signals": lab_signals,
        "watchlist": watchlist,
    }
    os.makedirs("public", exist_ok=True)
    with open(LAB_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    return out
