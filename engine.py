import numpy as np
import pandas as pd
from config import HORIZONS, MIN_CONVICTION_SCORE, MIN_MCAP_CR, MIN_ROE_PCT, MIN_ROCE_PCT

ROUND_TRIP_COST = 0.0045

def get_market_pulse(nifty_df: pd.DataFrame | None) -> dict:
    if nifty_df is None or nifty_df.empty:
        return {"bullish": True, "nifty_close": 0.0, "nifty_ret63": 0.0, "status": "BULLISH"}
    c = nifty_df["Close"]
    sma20 = c.rolling(20).mean().iloc[-1]
    sma50 = c.rolling(50).mean().iloc[-1]
    last_c = float(c.iloc[-1])
    ret63 = float(c.pct_change(63).iloc[-1])
    bullish = bool(last_c > sma50 and sma50 > c.rolling(50).mean().shift(5).iloc[-1])
    status = "STRONG BULL" if (last_c > sma20 and bullish) else ("MODERATE BULL" if bullish else "DEFENSIVE / CASH")
    return {"bullish": bullish, "nifty_close": round(last_c, 1), "nifty_ret63": round(ret63 * 100, 2), "status": status}

def _build_sector_regime_lookup(sector_heatmap: list[dict] | None) -> dict[str, dict]:
    if not sector_heatmap:
        return {}
    lookup = {}
    for sec in sector_heatmap:
        regime = sec.get("regime", "NEUTRAL")
        rs30 = float(sec.get("rs30", 0.0))
        for st in sec.get("stocks", list()):
            sym = st.get("ticker", "")
            if sym:
                lookup[sym] = {"sector_name": sec.get("sector", "OTHER"), "regime": regime, "rs30": rs30}
    return lookup

def scan_multi_horizon(
    processed: dict[str, pd.DataFrame],
    fundamentals: dict[str, dict],
    nifty_df: pd.DataFrame | None = None,
    sector_map: dict[str, str] | None = None,
    sector_heatmap: list[dict] | None = None,
) -> dict[str, list[dict]]:
    out = {h: list() for h in HORIZONS}
    if not processed:
        return out
    pulse = get_market_pulse(nifty_df)
    if not pulse["bullish"]:
        return out

    sec_lookup = _build_sector_regime_lookup(sector_heatmap)
    rows = [(t, df.iloc[-1], df.iloc[-1]["rs63"]) for t, df in processed.items()]
    pctl = pd.Series({t: r for t, _, r in rows}).rank(pct=True) * 100

    for h_key, cfg in HORIZONS.items():
        sig_col = f"sig_{h_key.lower()}"
        for t, r, _ in rows:
            if not bool(r[sig_col]) or pctl[t] < cfg["min_rs"]:
                continue

            clean_sym = t.replace(".NS", "").replace(".BO", "")
            exchange = "BSE" if t.endswith(".BO") else "NSE"

            fund = fundamentals.get(t, {})
            mcap_cr = float(fund.get("mcap_cr", 0.0))
            roe_val = float(fund.get("roe", 0.0))
            roce_val = float(fund.get("roce", 0.0))
            if not fund.get("pass", True) or mcap_cr < MIN_MCAP_CR:
                continue
            if roe_val < MIN_ROE_PCT and roce_val < MIN_ROCE_PCT:
                continue

            sec_meta = sec_lookup.get(clean_sym, {})
            sec_regime = sec_meta.get("regime", "NEUTRAL")
            if h_key == "SWING" and sec_regime == "LAGGING":
                continue

            entry = float(r["close"])
            atr = float(r["atr"])
            stop = entry - cfg["stop_atr"] * atr
            target = entry + cfg["target_atr"] * atr
            reward_pct = ((target - entry) / entry) * 100
            risk_pct = ((entry - stop) / entry) * 100
            if reward_pct < cfg["min_target_pct"]:
                continue

            best_prof = max(roe_val, roce_val * 0.9)
            fund_pts = 20 if best_prof >= 20 else (15 if best_prof >= 14 else 9)
            vol_pts = min(float(r["up_dn_vol"]), 2.5) / 2.5 * 20
            dry_bonus = 6.0 if bool(r.get("vol_dry", False)) else 0.0
            sec_bonus = 6.0 if sec_regime == "LEADING" else (3.0 if sec_regime == "IMPROVING" else 0.0)
            score = (
                min(float(r["adx"]), 40) / 40 * 20
                + float(pctl[t]) / 100 * 30
                + vol_pts
                + fund_pts
                + dry_bonus
                + sec_bonus
            )
            score = min(score, 99.5)
            if score < MIN_CONVICTION_SCORE:
                continue

            sub_type = "PULLBACK" if h_key == "SWING" else ("BASE BREAKOUT" if h_key == "MONTHLY" else "POSITIONAL")
            sector_label = sec_meta.get("sector_name") or (sector_map or {}).get(t, "OTHER")
            out[h_key].append({
                "ticker": clean_sym,
                "exchange": exchange,
                "sector": sector_label,
                "sector_regime": sec_regime,
                "horizon": h_key,
                "setup": sub_type,
                "score": round(score, 1),
                "close": round(entry, 2),
                "stop": round(stop, 2),
                "target": round(target, 2),
                "rr_ratio": round(reward_pct / max(risk_pct, 0.1), 2),
                "risk_pct": round(risk_pct, 2),
                "reward_pct": round(reward_pct, 2),
                "rsi14": round(float(r["rsi14"]), 1),
                "adx": round(float(r["adx"]), 1),
                "vol_x": round(float(r["vol_ratio"]), 2),
                "rs_pctl": int(round(float(pctl[t]))),
                "roe": round(roe_val, 1),
                "roce": round(roce_val, 1),
                "mcap_cr": round(mcap_cr, 0),
            })
        out[h_key] = sorted(out[h_key], key=lambda item: item["score"], reverse=True)
    return out

def run_multi_backtest(processed: dict[str, pd.DataFrame], nifty_df: pd.DataFrame | None = None) -> dict[str, dict]:
    nifty_bull = None
    if nifty_df is not None and not nifty_df.empty:
        c = nifty_df["Close"]
        s50 = c.rolling(50).mean()
        nifty_bull = (c > s50) & (s50 > s50.shift(5))
    rs63_mat = pd.DataFrame({t: df["rs63"] for t, df in processed.items() if "rs63" in df.columns})
    rs_rank_mat = rs63_mat.rank(axis=1, pct=True) * 100.0 if not rs63_mat.empty else pd.DataFrame()
    summary = {}
    for h_key, cfg in HORIZONS.items():
        sig_col = f"sig_{h_key.lower()}"
        trades = list()
        for sym, df in processed.items():
            idx = np.where(df[sig_col].values)[0]
            last = -999
            for i in idx:
                if i - last < cfg["max_hold"] or i + 1 >= len(df):
                    continue
                sig_date = df.index[i]
                if nifty_bull is not None and sig_date in nifty_bull.index and not bool(nifty_bull.loc[sig_date]):
                    continue
                if not rs_rank_mat.empty and sym in rs_rank_mat.columns and sig_date in rs_rank_mat.index:
                    if float(rs_rank_mat.loc[sig_date, sym]) < cfg["min_rs"]:
                        continue
                prev_c = float(df["close"].iloc[i])
                entry = float(df["open"].iloc[i + 1])
                if abs(entry - prev_c) / prev_c > 0.025:
                    continue
                atr = float(df["atr"].iloc[i])
                stop = entry - cfg["stop_atr"] * atr
                tgt = entry + cfg["target_atr"] * atr
                if ((tgt - entry) / entry) * 100 < cfg["min_target_pct"]:
                    continue
                last = i
                realized_ret = None
                end_idx = min(i + cfg["max_hold"], len(df) - 1)
                for j in range(i + 1, end_idx + 1):
                    op_j = float(df["open"].iloc[j])
                    hi_j = float(df["high"].iloc[j])
                    lo_j = float(df["low"].iloc[j])
                    if lo_j <= stop:
                        fill_px = min(op_j, stop)
                        realized_ret = ((fill_px - entry) / entry) - ROUND_TRIP_COST
                        break
                    if hi_j >= tgt:
                        realized_ret = ((tgt - entry) / entry) - ROUND_TRIP_COST
                        break
                if realized_ret is None:
                    realized_ret = ((float(df["close"].iloc[end_idx]) - entry) / entry) - ROUND_TRIP_COST
                trades.append(realized_ret)
        if not trades:
            summary[h_key] = {"trades": 0, "win_rate": 0.0, "expectancy": 0.0, "profit_factor": 0.0}
        else:
            s = pd.Series(trades)
            wins = s[s > 0].sum()
            losses = abs(s[s <= 0].sum())
            pf = round(float(wins / losses), 2) if losses > 0 else 99.0
            summary[h_key] = {
                "trades": int(len(s)),
                "win_rate": round(float((s > 0).mean() * 100), 1),
                "expectancy": round(float(s.mean() * 100), 2),
                "profit_factor": pf,
            }
    return summary
