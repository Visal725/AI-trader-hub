"""
Technical indicator calculations, built on top of pandas + the `ta` library
where convenient, with a few hand-rolled implementations for transparency.
"""
import numpy as np
import pandas as pd
import ta

import config


def sma(series: pd.Series, period: int) -> pd.Series:
    return series.rolling(period).mean()


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    return ta.momentum.RSIIndicator(close=series, window=period).rsi()


def macd(series: pd.Series, fast=12, slow=26, signal=9) -> pd.DataFrame:
    m = ta.trend.MACD(close=series, window_slow=slow, window_fast=fast, window_sign=signal)
    return pd.DataFrame({
        "macd": m.macd(),
        "macd_signal": m.macd_signal(),
        "macd_hist": m.macd_diff(),
    })


def bollinger_bands(series: pd.Series, period: int = 20, std: float = 2.0) -> pd.DataFrame:
    bb = ta.volatility.BollingerBands(close=series, window=period, window_dev=std)
    return pd.DataFrame({
        "bb_upper": bb.bollinger_hband(),
        "bb_mid": bb.bollinger_mavg(),
        "bb_lower": bb.bollinger_lband(),
        "bb_width": bb.bollinger_wband(),
    })


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    return ta.volatility.AverageTrueRange(
        high=df["high"], low=df["low"], close=df["close"], window=period
    ).average_true_range()


def stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> pd.DataFrame:
    stoch = ta.momentum.StochasticOscillator(
        high=df["high"], low=df["low"], close=df["close"],
        window=k_period, smooth_window=d_period,
    )
    return pd.DataFrame({"stoch_k": stoch.stoch(), "stoch_d": stoch.stoch_signal()})


def adx(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    a = ta.trend.ADXIndicator(high=df["high"], low=df["low"], close=df["close"], window=period)
    return pd.DataFrame({"adx": a.adx(), "adx_pos": a.adx_pos(), "adx_neg": a.adx_neg()})


def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Takes an OHLCV dataframe and appends every indicator used by the
    signal generator and the AI feature pipeline. Returns a new dataframe."""
    out = df.copy()

    out["ema_fast"] = ema(out["close"], config.EMA_FAST)
    out["ema_slow"] = ema(out["close"], config.EMA_SLOW)
    out["ema_trend"] = np.where(out["ema_fast"] > out["ema_slow"], 1, -1)

    out["rsi"] = rsi(out["close"], config.RSI_PERIOD)

    macd_df = macd(out["close"], config.MACD_FAST, config.MACD_SLOW, config.MACD_SIGNAL)
    out = pd.concat([out, macd_df], axis=1)

    bb_df = bollinger_bands(out["close"], config.BB_PERIOD, config.BB_STD)
    out = pd.concat([out, bb_df], axis=1)

    out["atr"] = atr(out, config.ATR_PERIOD)

    stoch_df = stochastic(out)
    out = pd.concat([out, stoch_df], axis=1)

    adx_df = adx(out, config.ADX_PERIOD)
    out = pd.concat([out, adx_df], axis=1)

    out["returns"] = out["close"].pct_change()
    out["volatility"] = out["returns"].rolling(20).std()

    out.dropna(inplace=True)
    out.reset_index(drop=True, inplace=True)
    return out
