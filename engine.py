import numpy as np
import pandas as pd
from config import STOP_ATR, TARGET_ATR, MAX_HOLD, RS_MIN_PCTL

def get_regime_series(nifty_df: pd.DataFrame | None) -> pd.Series | None:
    if nifty_df is None or nifty_df.empty:
        return None
    c = nifty_df["Close"]
    sma50 = c.rolling(50).mean()
    return (c > sma50) & (sma50 > sma50.shift(5))

def scan_signals(processed: dict[str, pd.DataFrame], nifty_df: pd.DataFrame | None = None) -> list[dict]:
    if not processed:
        return []
    regime = get_regime_series(nifty_df)
    if regime is not None and not bool(regime.iloc[-1]):
        return []  # Nifty 50 below 50 SMA: preserve capital in weak regime

    rows = [(t, df.iloc[-1], df.iloc[-1]["ret63"]) for t, df in processed.items()]
    pctl = pd.Series({t: r for t, _, r in rows}).rank(pct=True) * 100

    results = []
    for t, r, _ in rows:
        if not r["signal"] or pctl[t] < RS_MIN_PCTL:
            continue
        setup = "BREAKOUT" if r["breakout"] else "PULLBACK"
        score = (
            min(r["adx"], 40) / 40 * 25
            + pctl[t] / 100 * 25
            + (min(r["vol_ratio"], 3) / 3 * 25 if r["breakout"] else 15)
            + (25 * (1 - r["bbw_pctl"]) if r["breakout"] else 25 * (1 - abs(r["rsi14"] - 48) / 15))
        )
        entry = float(r["close"])
        stop = float(entry - STOP_ATR * r["atr"])
        target = float(entry + TARGET_ATR * r["atr"])
        clean_symbol = t.replace(".NS", "").replace(".BO", "")
        exchange = "BSE" if t.endswith(".BO") else "NSE"

        results.append({
            "ticker": clean_symbol,
            "exchange": exchange,
            "setup": setup,
            "score": round(float(score), 1),
            "close": round(entry, 2),
            "rsi14": round(float(r["rsi14"]), 1),
            "adx": round(float(r["adx"]), 1),
            "vol_x": round(float(r["vol_ratio"]), 2),
            "rs_pctl": int(round(float(pctl[t]))),
            "stop": round(stop, 2),
            "target": round(target, 2),
            "risk_pct": round(((entry - stop) / entry) * 100, 2),
            "reward_pct": round(((target - entry) / entry) * 100, 2),
        })
    return sorted(results, key=lambda x: x["score"], reverse=True)

def run_backtest(processed: dict[str, pd.DataFrame], nifty_df: pd.DataFrame | None = None) -> dict:
    regime = get_regime_series(nifty_df)
    trades = []
    for df in processed.values():
        idx = np.where(df["signal"].values)[0]
        last = -99
        for i in idx:
            if i - last < MAX_HOLD or i + 1 >= len(df):
                continue
            sig_date = df.index[i]
            if regime is not None and sig_date in regime.index and not bool(regime.loc[sig_date]):
                continue
            prev_close = df["close"].iloc[i]
            entry = df["open"].iloc[i + 1]
            # Skip chasing >2.0% overnight gaps
            if (entry - prev_close) / prev_close > 0.02:
                continue
            last = i
            atr = df["atr"].iloc[i]
            stop, tgt = entry - STOP_ATR * atr, entry + TARGET_ATR * atr
            be_trigger = entry + (1.5 * atr)
            exit_p = df["close"].iloc[min(i + MAX_HOLD, len(df) - 1)]
            for j in range(i + 1, min(i + 1 + MAX_HOLD, len(df))):
                if df["low"].iloc[j] <= stop:
                    exit_p = stop
                    break
                if df["high"].iloc[j] >= tgt:
                    exit_p = tgt
                    break
                if df["high"].iloc[j] >= be_trigger:
                    stop = max(stop, entry)
            trades.append((exit_p - entry) / entry)

    if not trades:
        return {"trades": 0, "win_rate": 0.0, "expectancy": 0.0}
    s = pd.Series(trades)
    return {
        "trades": int(len(s)),
        "win_rate": round(float((s > 0).mean() * 100), 1),
        "expectancy": round(float(s.mean() * 100), 2),
    }
