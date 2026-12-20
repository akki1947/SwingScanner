import numpy as np
import pandas as pd

def calc_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    dn = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def compute_indicators(
    df: pd.DataFrame,
    min_price: float,
    min_turnover: float,
    vol_scale: float = 1.0,
    nifty_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    o, h, l, c = df["Open"], df["High"], df["Low"], df["Close"]
    v = df["Volume"].astype(float).copy()
    if vol_scale > 1.0:
        v.iloc[-1] = v.iloc[-1] * vol_scale
    x = pd.DataFrame(index=df.index)
    x["open"], x["high"], x["low"], x["close"] = o, h, l, c

    x["sma20"] = c.rolling(20).mean()
    x["sma50"] = c.rolling(50).mean()
    x["sma200"] = c.rolling(200).mean()
    x["ema10"] = c.ewm(span=10, adjust=False).mean()
    x["ema20"] = c.ewm(span=20, adjust=False).mean()
    x["ema50"] = c.ewm(span=50, adjust=False).mean()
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

    vol20_prev = v.rolling(20).mean().shift(1)
    vol50_prev = v.rolling(50).mean().shift(1)
    x["vol_ratio"] = v / vol20_prev
    x["vol_ratio_50"] = v / vol50_prev
    x["vol_dry"] = v.rolling(3).mean().shift(1) < vol20_prev * 0.85
    x["vol_accum"] = v.rolling(5).mean() / v.rolling(20).mean()

    up_vol = v.where(c > c.shift(1), 0.0).rolling(10).sum()
    dn_vol = v.where(c < c.shift(1), 0.0).rolling(10).sum().replace(0, 1.0)
    x["up_dn_vol"] = up_vol / dn_vol

    x["turnover"] = (c * v).rolling(20).mean()
    x["hi20"] = h.rolling(20).max().shift(1)
    x["hi30"] = h.rolling(30).max().shift(1)
    x["lo30"] = l.rolling(30).min().shift(1)
    x["hi252"] = h.rolling(252).max()
    x["close_pos"] = (c - l) / (h - l).replace(0, np.nan)
    x["ret21"] = c.pct_change(21)
    x["ret63"] = c.pct_change(63)

    if nifty_df is not None and not nifty_df.empty:
        nc = nifty_df["Close"]
        n21 = nc.pct_change(21).reindex(df.index).ffill().fillna(0.0)
        n63 = nc.pct_change(63).reindex(df.index).ffill().fillna(0.0)
        x["rs21"] = x["ret21"] - n21
        x["rs63"] = x["ret63"] - n63
    else:
        x["rs21"] = x["ret21"]
        x["rs63"] = x["ret63"]

    # Stage-2 Institutional Uptrend + Liquidity + Rising ADX Momentum Gate
    liq = (c > min_price) & (x["turnover"] > min_turnover)
    stage2 = (
        liq
        & (c > x["sma50"])
        & (x["sma50"] > x["sma200"])
        & (x["sma200"] > x["sma200"].shift(20))
        & (x["adx"] > 20)
        & (x["adx"] > x["adx"].shift(3))
        & (x["up_dn_vol"] > 1.15)
    )

    # 1. SWING (2-15 Days): Tight EMA10-aligned 20d Breakout with Dual 20d/50d Volume Surge
    swing_bo = (
        stage2
        & (x["ema10"] > x["ema20"])
        & (x["ema20"] > x["sma50"])
        & (c >= x["hi252"] * 0.85)
        & (c > x["hi20"])
        & (c <= x["ema10"] * 1.055)
        & (c > o)
        & (x["vol_ratio"] > 1.45)
        & (x["vol_ratio_50"] > 1.30)
        & (x["close_pos"] > 0.60)
        & (x["rs21"] > 0.02)
        & x["rsi14"].between(55, 76)
    )
    x["sig_swing"] = swing_bo
    x["swing_type"] = np.where(swing_bo, "BREAKOUT", "")

    # 2. MONTHLY (1 Month): Weekly EMA50 Uptrend + Tight 30d Base Breakout + 63d Nifty Alpha
    range30 = (x["hi30"] - x["lo30"]) / x["hi30"].replace(0, np.nan)
    x["sig_monthly"] = (
        stage2
        & (c > x["ema50"])
        & (x["ema50"] > x["ema50"].shift(10))
        & (c >= x["hi252"] * 0.86)
        & (range30 <= 0.16)
        & (c > x["hi30"])
        & (c <= x["ema10"] * 1.06)
        & (c > o)
        & (x["vol_ratio"] > 1.35)
        & (x["vol_ratio_50"] > 1.25)
        & (x["rs63"] > 0.05)
        & (x["close_pos"] > 0.60)
        & x["rsi14"].between(55, 75)
    )

    # 3. POSITIONAL (3 Months): Separate Stage-2 Base + Higher-Low Structure + 63d Nifty Alpha
    pos_base = (
        liq
        & (c > x["sma50"])
        & (x["sma50"] > x["sma200"])
        & (x["sma200"] > x["sma200"].shift(20))
        & (x["ema20"] > x["sma50"])
        & (x["up_dn_vol"] > 1.20)
    )
    higher_low = l.rolling(15).min() > l.shift(15).rolling(30).min()
    x["sig_positional"] = (
        pos_base
        & (c >= x["hi252"] * 0.88)
        & (x["rs63"] > 0.06)
        & higher_low
        & (l <= x["ema20"] * 1.02)
        & (c > x["ema20"])
        & (c > o)
        & (x["close_pos"] > 0.60)
        & x["rsi14"].between(48, 66)
    )

    return x
