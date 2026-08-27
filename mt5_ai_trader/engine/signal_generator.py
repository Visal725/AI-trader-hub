"""
Combines rule-based technical filters with the AI model's prediction into
one final BUY / SELL / HOLD decision + confidence score.

Design: the AI model proposes a direction, but a trade only fires if
technical context agrees (trend via EMA/ADX, not overbought/oversold against
the signal, and MACD histogram not diverging against it). This "AI proposes,
rules confirm" structure meaningfully cuts down on low-quality trades a
pure ML signal would otherwise take.
"""
import logging
from dataclasses import dataclass

import pandas as pd

import config
from ai.models import AITradingModel
from ai.feature_engineering import build_feature_matrix

logger = logging.getLogger("mt5_ai_trader.signal")


@dataclass
class Signal:
    symbol: str
    direction: str        # "BUY", "SELL", or "HOLD"
    confidence: float
    price: float
    atr: float
    reason: str


class SignalGenerator:
    def __init__(self, model: AITradingModel):
        self.model = model

    def _rule_filters_pass(self, row: pd.Series, direction: str) -> bool:
        if direction == "BUY":
            if row["rsi"] >= config.RSI_OVERBOUGHT:
                return False
            if row["ema_trend"] != 1 and row["adx"] >= config.ADX_TREND_THRESHOLD:
                return False  # trending down while ADX says trend is real -> don't fight it
            if row["macd_hist"] < 0 and row["adx"] >= config.ADX_TREND_THRESHOLD:
                return False
        elif direction == "SELL":
            if row["rsi"] <= config.RSI_OVERSOLD:
                return False
            if row["ema_trend"] != -1 and row["adx"] >= config.ADX_TREND_THRESHOLD:
                return False
            if row["macd_hist"] > 0 and row["adx"] >= config.ADX_TREND_THRESHOLD:
                return False
        return True

    def generate(self, symbol: str, indicator_df: pd.DataFrame) -> Signal:
        X, _, _ = build_feature_matrix(indicator_df, for_training=False)
        if X.empty:
            return Signal(symbol, "HOLD", 0.0, indicator_df["close"].iloc[-1],
                          indicator_df["atr"].iloc[-1], "insufficient data")

        raw_signal, confidence = self.model.predict(X)
        last_row = indicator_df.iloc[-1]
        price = float(last_row["close"])
        atr_val = float(last_row["atr"])

        if raw_signal == 0:
            return Signal(symbol, "HOLD", confidence, price, atr_val, "model predicts flat")

        if confidence < config.MIN_MODEL_CONFIDENCE:
            return Signal(symbol, "HOLD", confidence, price, atr_val,
                          f"confidence {confidence:.2f} below threshold")

        direction = "BUY" if raw_signal == 1 else "SELL"

        if not self._rule_filters_pass(last_row, direction):
            return Signal(symbol, "HOLD", confidence, price, atr_val,
                          "rule-based filters rejected the AI signal")

        return Signal(symbol, direction, confidence, price, atr_val,
                      f"AI={direction} conf={confidence:.2f}, confirmed by trend/RSI/MACD filters")
