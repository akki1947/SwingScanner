import numpy as np
import pandas as pd

def calc_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    dn = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def compute_indicators(df: pd.DataFrame, min_price: float, min_turnover: float, vol_scale: float = 1.0) -> pd.DataFrame:
    o, h, l, c = df["Open"], df["High"], df["Low"], df["Close"]
    v = df["Volume"].astype(float)
    if vol_scale > 1.0:
        v.iloc[-1] = v.iloc[-1] * vol_scale
    x = pd.DataFrame(index=df.index)
    x["open"], x["high"], x["low"], x["close"] = o, h, l, c

    x["sma20"] = c.rolling(20).mean()
    x["sma50"] = c.rolling(50).mean()
    x["sma200"] = c.rolling(200).mean()
    x["ema10"] = c.ewm(span=10, adjust=False).mean()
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
    x["vol_accum"] = v.rolling(5).mean() / v.rolling(20).mean()

    # Institutional Up-Day vs Down-Day Volume Dominance (10-session window)
    up_vol = v.where(c > c.shift(1), 0.0).rolling(10).sum()
    dn_vol = v.where(c < c.shift(1), 0.0).rolling(10).sum().replace(0, 1.0)
    x["up_dn_vol"] = up_vol / dn_vol

    x["turnover"] = (c * v).rolling(20).mean()
    x["hi20"] = h.rolling(20).max().shift(1)
    x["hi252"] = h.rolling(252).max()
    x["close_pos"] = (c - l) / (h - l).replace(0, np.nan)
    x["ret21"] = c.pct_change(21)
    x["ret63"] = c.pct_change(63)

    # Core Stage-2 Institutional Uptrend + Liquidity Filter
    base_trend = (
        (c > x["sma50"])
        & (x["sma50"] > x["sma200"])
        & (x["sma50"] > x["sma50"].shift(10))
        & (x["adx"] > 16)
        & (x["up_dn_vol"] > 1.10)
        & (c > min_price)
        & (x["turnover"] > min_turnover)
    )

    # 1. SWING (2-10 Days): 20d Breakout on 1.45x Volume OR 20-EMA Green Bounce
    swing_bo = (
        base_trend
        & (c >= x["hi252"] * 0.80)
        & (c > x["hi20"])
        & (c > o)
        & (x["vol_ratio"] > 1.45)
        & (x["close_pos"] > 0.60)
        & x["rsi14"].between(55, 78)
    )
    swing_pb = (
        base_trend
        & (c >= x["hi252"] * 0.80)
        & (x["low"] <= x["ema20"] * 1.015)
        & (c >= x["ema20"])
        & (c > o)
        & (x["close_pos"] > 0.55)
        & x["rsi14"].between(42, 60)
    )
    x["sig_swing"] = swing_bo | swing_pb
    x["swing_type"] = np.where(swing_bo, "BREAKOUT", np.where(swing_pb, "PULLBACK", ""))

    # 2. MONTHLY (1 Month / 21d): Stage-2 EMA Stack Breakout + Accumulation
    x["sig_monthly"] = (
        base_trend
        & (x["ema10"] > x["ema20"])
        & (x["ema20"] > x["sma50"])
        & (c >= x["hi252"] * 0.84)
        & (c > x["hi20"])
        & (c > o)
        & (x["vol_ratio"] > 1.25)
        & (x["up_dn_vol"] > 1.20)
        & (x["close_pos"] > 0.58)
        & x["rsi14"].between(54, 75)
    )

    # 3. POSITIONAL (3 Months / 63d): Rising 200-SMA Leader Pullback-to-Strength
    x["sig_positional"] = (
        base_trend
        & (x["sma200"] > x["sma200"].shift(20))
        & (x["ema20"] > x["sma50"])
        & (c >= x["hi252"] * 0.88)
        & (x["low"] <= x["ema20"] * 1.02)
        & (c > x["ema20"])
        & (c > o)
        & (x["up_dn_vol"] > 1.20)
        & x["rsi14"].between(48, 68)
    )

    return x
