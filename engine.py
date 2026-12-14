import numpy as np
import pandas as pd
from config import HORIZONS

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

            fund = fundamentals.get(t, {"pass": True, "roe": 0.0, "mcap_cr": 0.0, "rev_growth": 0.0})
            if not fund.get("pass", True):
                continue

            entry = float(r["close"])
            atr = float(r["atr"])
            stop = entry - cfg["stop_atr"] * atr
            target = entry + cfg["target_atr"] * atr
            reward_pct = ((target - entry) / entry) * 100
            risk_pct = ((entry - stop) / entry) * 100

            # Enforce minimum 10%+ target gain potential
            if reward_pct < cfg["min_target_pct"]:
                continue

            sub_type = r["swing_type"] if h_key == "SWING" else ("BASE BREAKOUT" if h_key == "MONTHLY" else "52W LEADER")
            score = (
                min(float(r["adx"]), 40) / 40 * 25
                + float(pctl[t]) / 100 * 30
                + min(float(r["vol_ratio"]), 3) / 3 * 25
                + (20 if fund.get("roe", 0) >= 15 else 12)
            )

            clean_sym = t.replace(".NS", "").replace(".BO", "")
            exchange = "BSE" if t.endswith(".BO") else "NSE"

            out[h_key].append({
                "ticker": clean_sym,
                "exchange": exchange,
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
                "roe": fund.get("roe", 0.0),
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
                be_trig = entry + (1.5 * atr)
                exit_p = df["close"].iloc[min(i + cfg["max_hold"], len(df) - 1)]
                for j in range(i + 1, min(i + 1 + cfg["max_hold"], len(df))):
                    if df["low"].iloc[j] <= stop:
                        exit_p = stop
                        break
                    if df["high"].iloc[j] >= tgt:
                        exit_p = tgt
                        break
                    if df["high"].iloc[j] >= be_trig:
                        stop = max(stop, entry)
                trades.append((exit_p - entry) / entry)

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
