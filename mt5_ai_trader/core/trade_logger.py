"""
Persists every trade and every raw signal to CSV so results can be audited
and later fed back into ai/online_learner.py for continuous training.
"""
import os
import csv
import logging
from datetime import datetime, timezone

import pandas as pd

import config

logger = logging.getLogger("mt5_ai_trader.tradelog")

TRADE_FIELDS = [
    "timestamp", "symbol", "direction", "volume", "entry_price",
    "sl", "tp", "confidence", "reason", "ticket", "status",
]
SIGNAL_FIELDS = [
    "timestamp", "symbol", "signal", "confidence", "rsi", "adx",
    "macd_hist", "price",
]


class TradeLogger:
    def __init__(self):
        os.makedirs(config.LOG_DIR, exist_ok=True)
        self._ensure_csv(config.TRADE_LOG_CSV, TRADE_FIELDS)
        self._ensure_csv(config.SIGNAL_LOG_CSV, SIGNAL_FIELDS)

    @staticmethod
    def _ensure_csv(path: str, fields: list[str]):
        if not os.path.exists(path):
            with open(path, "w", newline="") as f:
                csv.writer(f).writerow(fields)

    def log_trade(self, **kwargs):
        kwargs.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
        row = [kwargs.get(field, "") for field in TRADE_FIELDS]
        with open(config.TRADE_LOG_CSV, "a", newline="") as f:
            csv.writer(f).writerow(row)
        logger.info("Trade logged: %s %s %s vol=%s", kwargs.get("symbol"),
                    kwargs.get("direction"), kwargs.get("status"), kwargs.get("volume"))

    def log_signal(self, **kwargs):
        kwargs.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
        row = [kwargs.get(field, "") for field in SIGNAL_FIELDS]
        with open(config.SIGNAL_LOG_CSV, "a", newline="") as f:
            csv.writer(f).writerow(row)

    def get_stats(self) -> dict:
        if not os.path.exists(config.TRADE_LOG_CSV):
            return {}
        df = pd.read_csv(config.TRADE_LOG_CSV)
        filled = df[df["status"] == "FILLED"]
        if filled.empty:
            return {"total_trades": 0}
        return {
            "total_trades": len(filled),
            "by_symbol": filled["symbol"].value_counts().to_dict(),
            "by_direction": filled["direction"].value_counts().to_dict(),
        }
