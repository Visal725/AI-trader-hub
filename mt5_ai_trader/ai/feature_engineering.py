"""
Turns an indicator-enriched OHLCV dataframe into an (X, y) supervised
learning dataset. The label is the forward direction of price several bars
ahead, filtered by a minimum-move threshold so "noise" bars are dropped
from training (this reduces the flat/choppy label class dominating).
"""
import numpy as np
import pandas as pd

import config

FEATURE_COLUMNS = [
    "ema_trend", "rsi", "macd", "macd_signal", "macd_hist",
    "bb_width", "atr", "stoch_k", "stoch_d", "adx", "adx_pos", "adx_neg",
    "returns", "volatility",
]


def add_lag_features(df: pd.DataFrame, lags=(1, 2, 3)) -> pd.DataFrame:
    out = df.copy()
    for lag in lags:
        out[f"returns_lag{lag}"] = out["returns"].shift(lag)
        out[f"rsi_lag{lag}"] = out["rsi"].shift(lag)
    return out


def make_labels(df: pd.DataFrame, horizon: int = None, threshold_pct: float = None) -> pd.Series:
    horizon = horizon or config.FUTURE_BARS_LABEL
    threshold_pct = threshold_pct or config.LABEL_THRESHOLD_PCT

    future_return = df["close"].shift(-horizon) / df["close"] - 1
    future_return_pct = future_return * 100

    labels = pd.Series(0, index=df.index)  # 0 = flat/hold
    labels[future_return_pct > threshold_pct] = 1    # up
    labels[future_return_pct < -threshold_pct] = -1  # down
    return labels


def build_feature_matrix(indicator_df: pd.DataFrame, for_training: bool = True):
    """
    Returns (X, y, feature_names). When for_training is False, y will be all
    NaN/None — used for live inference where the future is unknown, and the
    caller should only use X.iloc[[-1]].
    """
    df = add_lag_features(indicator_df)
    lag_cols = [c for c in df.columns if "_lag" in c]
    feature_cols = FEATURE_COLUMNS + lag_cols

    if for_training:
        df["label"] = make_labels(df)
        df.dropna(subset=feature_cols + ["label"], inplace=True)
        X = df[feature_cols].reset_index(drop=True)
        y = df["label"].reset_index(drop=True)
        return X, y, feature_cols
    else:
        df.dropna(subset=feature_cols, inplace=True)
        X = df[feature_cols].reset_index(drop=True)
        return X, None, feature_cols
