import numpy as np
import pandas as pd

def calc_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    dn = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def compute_indicators(df: pd.DataFrame, min_price: float, min_turnover: float) -> pd.DataFrame:
    o, h, l, c, v = df["Open"], df["High"], df["Low"], df["Close"], df["Volume"]
    x = pd.DataFrame(index=df.index)
    x["open"], x["high"], x["low"], x["close"] = o, h, l, c

    x["sma20"] = c.rolling(20).mean()
    x["sma50"] = c.rolling(50).mean()
    x["sma200"] = c.rolling(200).mean()
    x["ema20"] = c.ewm(span=20, adjust=False).mean()
    x["rsi14"] = calc_rsi(c, 14)

    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    x["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()

    up, dn = h.diff(), -l.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    pdi = 100 * pd.Series(pdm, index=df.index).ewm(alpha=1 / 14, adjust=False).mean() / x["atr"]
    mdi = 100 * pd.Series(mdm, index=df.index).ewm(alpha=1 / 14, adjust=False).mean() / x["atr"]
    x["adx"] = (100 * (pdi - mdi).abs() / (pdi + mdi)).ewm(alpha=1 / 14, adjust=False).mean()

    bbw = 4 * c.rolling(20).std() / x["sma20"]
    x["bbw_pctl"] = bbw.rolling(100).rank(pct=True)
    x["vol_ratio"] = v / v.rolling(20).mean().shift(1)
    x["turnover"] = (c * v).rolling(20).mean()
    x["hi20"] = h.rolling(20).max().shift(1)
    x["hi252"] = h.rolling(252).max()
    x["close_pos"] = (c - l) / (h - l).replace(0, np.nan)
    x["ret63"] = c.pct_change(63)

    # Stage-2 Institutional Uptrend + Liquidity Filter
    trend = (
        (c > x["sma50"])
        & (x["sma50"] > x["sma200"])
        & (x["sma50"] > x["sma50"].shift(10))
        & (c >= x["hi252"] * 0.80)
        & (x["adx"] > 18)
        & (c > min_price)
        & (x["turnover"] > min_turnover)
    )

    # Setup A: NSE Volatility Contraction Breakout (20d breakout + 1.8x volume + top 30% close)
    x["breakout"] = (
        trend
        & (c > x["hi20"])
        & (c > o)
        & (x["vol_ratio"] > 1.8)
        & (x["close_pos"] > 0.70)
        & (x["bbw_pctl"].shift(1) < 0.45)
        & x["rsi14"].between(58, 75)
    )

    # Setup B: Institutional 20-EMA Pullback Reversal (touches 20 EMA, closes green above 20 EMA)
    x["pullback"] = (
        trend
        & (x["low"] <= x["ema20"] * 1.01)
        & (c >= x["ema20"])
        & (c > o)
        & (c > c.shift(1))
        & (x["close_pos"] > 0.60)
        & x["rsi14"].between(40, 56)
    )

    x["signal"] = x["breakout"] | x["pullback"]
    return x
