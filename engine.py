import numpy as np
import pandas as pd
from config import HORIZONS, MIN_CONVICTION_SCORE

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
    return {
        "bullish": bullish,
        "nifty_close": round(last_c, 1),
        "nifty_ret63": round(ret63 * 100, 2),
        "status": status,
    }

def scan_multi_horizon(
    processed: dict[str, pd.DataFrame],
    fundamentals: dict[str, dict],
    nifty_df: pd.DataFrame | None = None,
    sector_map: dict[str, str] | None = None,
) -> dict[str, list[dict]]:
    out = {h: [] for h in HORIZONS}
    if not processed:
        return out

    pulse = get_market_pulse(nifty_df)
    if not pulse["bullish"]:
        return out

    rows = [(t, df.iloc[-1], df.iloc[-1]["ret63"]) for t, df in processed.items()]
    pctl = pd.Series({t: r for t, _, r in rows}).rank(pct=True) * 100

    for h_key, cfg in HORIZONS.items():
        sig_col = f"sig_{h_key.lower()}"
        for t, r, _ in rows:
            if not bool(r[sig_col]) or pctl[t] < cfg["min_rs"]:
                continue

            fund = fundamentals.get(t, {"pass": True, "roe": 0.0, "roce": 0.0, "mcap_cr": 0.0})
            if not fund.get("pass", True):
                continue

            entry = float(r["close"])
            atr = float(r["atr"])
            stop = entry - cfg["stop_atr"] * atr
            target = entry + cfg["target_atr"] * atr
            reward_pct = ((target - entry) / entry) * 100
            risk_pct = ((entry - stop) / entry) * 100

            if reward_pct < cfg["min_target_pct"]:
                continue

            roe_val = fund.get("roe", 0.0)
            fund_pts = 20 if roe_val >= 18 else (15 if roe_val >= 12 else 8)
            vol_pts = min(float(r["up_dn_vol"]), 2.5) / 2.5 * 25
            score = (
                min(float(r["adx"]), 40) / 40 * 25
                + float(pctl[t]) / 100 * 30
                + vol_pts
                + fund_pts
            )

            # Enforce strict institutional conviction floor (Score >= 65)
            if score < MIN_CONVICTION_SCORE:
                continue

            sub_type = r["swing_type"] if h_key == "SWING" else ("BASE BREAKOUT" if h_key == "MONTHLY" else "TREND LEADER")
            clean_sym = t.replace(".NS", "").replace(".BO", "")
            exchange = "BSE" if t.endswith(".BO") else "NSE"

            out[h_key].append({
                "ticker": clean_sym,
                "exchange": exchange, "sector": (sector_map or {}).get(t, "OTHER"),
                "horizon": h_key,
                "setup": sub_type,
                "score": round(score, 1),
                "close": round(entry, 2),
                "stop": round(stop, 2),
                "target": round(target, 2),
                "risk_pct": round(risk_pct, 2),
                "reward_pct": round(reward_pct, 2),
                "rsi14": round(float(r["rsi14"]), 1),
                "adx": round(float(r["adx"]), 1),
                "vol_x": round(float(r["vol_ratio"]), 2),
                "rs_pctl": int(round(float(pctl[t]))),
                "roe": roe_val, "roce": fund.get("roce", 0.0),
                "mcap_cr": fund.get("mcap_cr", 0.0),
            })

        out[h_key] = sorted(out[h_key], key=lambda item: item["score"], reverse=True)

    return out

def run_multi_backtest(processed: dict[str, pd.DataFrame], nifty_df: pd.DataFrame | None = None) -> dict[str, dict]:
    nifty_bull = None
    if nifty_df is not None and not nifty_df.empty:
        c = nifty_df["Close"]
        s50 = c.rolling(50).mean()
        nifty_bull = (c > s50) & (s50 > s50.shift(5))

    summary = {}
    for h_key, cfg in HORIZONS.items():
        sig_col = f"sig_{h_key.lower()}"
        trades = []
        for df in processed.values():
            idx = np.where(df[sig_col].values)[0]
            last = -999
            for i in idx:
                if i - last < cfg["max_hold"] or i + 1 >= len(df):
                    continue
                sig_date = df.index[i]
                if nifty_bull is not None and sig_date in nifty_bull.index and not bool(nifty_bull.loc[sig_date]):
                    continue
                prev_c = df["close"].iloc[i]
                entry = df["open"].iloc[i + 1]
                if (entry - prev_c) / prev_c > 0.025:
                    continue
                atr = df["atr"].iloc[i]
                stop = entry - cfg["stop_atr"] * atr
                tgt = entry + cfg["target_atr"] * atr
                if ((tgt - entry) / entry) * 100 < cfg["min_target_pct"]:
                    continue

                last = i
                partial_trig = entry * 1.10  # Book 50% at +10% & lock breakeven on runner
                partial_booked = False
                realized_ret = None
                end_idx = min(i + cfg["max_hold"], len(df) - 1)

                for j in range(i + 1, end_idx + 1):
                    if df["low"].iloc[j] <= stop:
                        rem_ret = (stop - entry) / entry
                        realized_ret = (0.5 * 0.10 + 0.5 * rem_ret) if partial_booked else rem_ret
                        break
                    if not partial_booked and df["high"].iloc[j] >= partial_trig:
                        partial_booked = True
                        stop = max(stop, entry)
                    if df["high"].iloc[j] >= tgt:
                        rem_ret = (tgt - entry) / entry
                        realized_ret = (0.5 * 0.10 + 0.5 * rem_ret) if partial_booked else rem_ret
                        break

                if realized_ret is None:
                    rem_ret = (df["close"].iloc[end_idx] - entry) / entry
                    realized_ret = (0.5 * 0.10 + 0.5 * rem_ret) if partial_booked else rem_ret

                trades.append(realized_ret)

        if not trades:
            summary[h_key] = {"trades": 0, "win_rate": 0.0, "expectancy": 0.0}
        else:
            s = pd.Series(trades)
            summary[h_key] = {
                "trades": int(len(s)),
                "win_rate": round(float((s > 0).mean() * 100), 1),
                "expectancy": round(float(s.mean() * 100), 2),
            }
    return summary
