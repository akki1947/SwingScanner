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
    x["rsi5"] = calc_rsi(c, 5)
    x["rsi14"] = calc_rsi(c, 14)

    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    x["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    x["atr_pct"] = (x["atr"] / c) * 100.0

    up, dn = h.diff(), -l.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    pdi = 100 * pd.Series(pdm, index=df.index).ewm(alpha=1 / 14, adjust=False).mean() / x["atr"]
    mdi = 100 * pd.Series(mdm, index=df.index).ewm(alpha=1 / 14, adjust=False).mean() / x["atr"]
    x["adx"] = (100 * (pdi - mdi).abs() / (pdi + mdi)).ewm(alpha=1 / 14, adjust=False).mean()

    bbw = 4 * c.rolling(20).std() / x["sma20"]
    x["bbw_pctl"] = bbw.rolling(100).rank(pct=True)

    vol20_prev = v.rolling(20).mean().shift(1)
    x["vol_ratio"] = v / vol20_prev
    x["vol_dry"] = v.rolling(3).mean().shift(1) < vol20_prev * 0.85

    up_vol = v.where(c > c.shift(1), 0.0).rolling(10).sum()
    dn_vol = v.where(c < c.shift(1), 0.0).rolling(10).sum().replace(0, 1.0)
    x["up_dn_vol"] = up_vol / dn_vol

    x["turnover"] = (c * v).rolling(20).mean()
    x["hi10"] = h.rolling(10).max().shift(1)
    x["hi20"] = h.rolling(20).max().shift(1)
    x["hi252"] = h.rolling(252).max()
    x["dd10"] = (c / h.rolling(10).max()) - 1.0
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

    liq = (c > min_price) & (x["turnover"] > min_turnover)
    stage2_core = (
        liq
        & (x["sma50"] > x["sma200"])
        & (x["sma200"] > x["sma200"].shift(20))
    )

    x["rsi2"] = calc_rsi(c, 2)
    x["sma10"] = c.rolling(10).mean()
    turn20_prev = (c * vol20_prev)
    drop3d_prev = (c.shift(1) / c.shift(4)) - 1.0
    swing_pb = (
        (c >= 150.0)
        & (turn20_prev >= 25e7)
        & (x["atr_pct"] <= 3.2)
        & (x["sma50"] > x["sma200"])
        & (x["sma50"] > x["sma50"].shift(5))
        & (c >= x["sma50"] * 0.970)
        & (c >= x["hi252"] * 0.88)
        & (x["ret63"] >= 0.14)
        & (x["rsi2"].shift(1) <= 10.0)
        & (drop3d_prev <= -0.038)
        & (c > o)
        & (c > c.shift(1))
        & (x["close_pos"] >= 0.45)
        & (x["vol_ratio"] >= 1.15)
        & (x["up_dn_vol"] >= 1.0)
        & ((c / c.shift(1)) - 1.0 <= 0.045)
        & (x["rsi14"] <= 62.0)
        & (c <= x["sma20"] * 1.04)
    )
    x["sig_swing"] = swing_pb
    x["swing_type"] = np.where(swing_pb, "RSI2 VALUE SNAPBACK", "")

    x["sig_monthly"] = (
        stage2_core
        & (c > x["sma50"])
        & (c >= x["hi252"] * 0.82)
        & (l.rolling(3).min() <= x["sma50"] * 1.015)
        & (c > o)
        & (x["close_pos"] > 0.60)
        & (x["rs63"] > 0.08)
        & x["rsi14"].between(42, 58)
    )

    x["sig_positional"] = (
        stage2_core
        & (c > x["sma200"] * 1.03)
        & x["dd10"].between(-0.14, -0.06)
        & (c > o)
        & (x["close_pos"] > 0.65)
        & (x["rs63"] > 0.12)
        & x["rsi14"].between(40, 56)
    )

    return x
