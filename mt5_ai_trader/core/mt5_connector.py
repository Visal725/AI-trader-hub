"""
Thin, defensive wrapper around the MetaTrader5 Python package.
Handles connection, data pulls, and order execution/modification.
"""
import time
import logging
from typing import Optional

import pandas as pd

try:
    import MetaTrader5 as mt5
except ImportError:  # allows backtest/AI modules to be imported on non-Windows CI
    mt5 = None

import config

logger = logging.getLogger("mt5_ai_trader.connector")

TIMEFRAME_MAP = {
    "M1": "TIMEFRAME_M1", "M5": "TIMEFRAME_M5", "M15": "TIMEFRAME_M15",
    "M30": "TIMEFRAME_M30", "H1": "TIMEFRAME_H1", "H4": "TIMEFRAME_H4",
    "D1": "TIMEFRAME_D1",
}


class MT5Connector:
    def __init__(self):
        self.connected = False

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------
    def connect(self) -> bool:
        if mt5 is None:
            raise RuntimeError(
                "MetaTrader5 package unavailable. This module must run on a "
                "machine with the MT5 terminal installed (Windows, or Wine)."
            )

        kwargs = {}
        if config.MT5_TERMINAL_PATH:
            kwargs["path"] = config.MT5_TERMINAL_PATH

        if not mt5.initialize(**kwargs):
            logger.error("MT5 initialize() failed: %s", mt5.last_error())
            return False

        if config.MT5_LOGIN:
            authorized = mt5.login(
                login=config.MT5_LOGIN,
                password=config.MT5_PASSWORD,
                server=config.MT5_SERVER,
            )
            if not authorized:
                logger.error("MT5 login failed: %s", mt5.last_error())
                mt5.shutdown()
                return False

        acc = mt5.account_info()
        if acc is None:
            logger.error("Could not read account info after login.")
            return False

        self.connected = True
        logger.info(
            "Connected to MT5 | account=%s server=%s balance=%.2f demo=%s",
            acc.login, acc.server, acc.balance, bool(acc.trade_mode == 0),
        )
        return True

    def disconnect(self):
        if mt5 is not None:
            mt5.shutdown()
        self.connected = False

    def ensure_connected(self):
        if not self.connected:
            if not self.connect():
                raise ConnectionError("Unable to (re)connect to MT5 terminal.")

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------
    def get_rates(self, symbol: str, timeframe: str, count: int) -> pd.DataFrame:
        self.ensure_connected()
        tf_const = getattr(mt5, TIMEFRAME_MAP[timeframe])
        if not mt5.symbol_select(symbol, True):
            raise ValueError(f"Symbol {symbol} not available / could not be selected.")
        rates = mt5.copy_rates_from_pos(symbol, tf_const, 0, count)
        if rates is None or len(rates) == 0:
            raise ValueError(f"No rate data returned for {symbol} {timeframe}.")
        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        df.rename(columns={"tick_volume": "volume"}, inplace=True)
        return df[["time", "open", "high", "low", "close", "volume", "spread"]]

    def get_account_info(self) -> dict:
        self.ensure_connected()
        acc = mt5.account_info()
        return acc._asdict() if acc else {}

    def get_open_positions(self, symbol: Optional[str] = None) -> pd.DataFrame:
        self.ensure_connected()
        positions = mt5.positions_get(symbol=symbol) if symbol else mt5.positions_get()
        if not positions:
            return pd.DataFrame()
        return pd.DataFrame([p._asdict() for p in positions])

    def get_symbol_info(self, symbol: str):
        self.ensure_connected()
        mt5.symbol_select(symbol, True)
        return mt5.symbol_info(symbol)

    # ------------------------------------------------------------------
    # Orders
    # ------------------------------------------------------------------
    def place_order(self, symbol: str, direction: str, volume: float,
                     sl: float = 0.0, tp: float = 0.0, comment: str = "ai-trader",
                     deviation: int = 20) -> Optional[dict]:
        """
        direction: 'BUY' or 'SELL'
        Returns the order_send result dict, or None on failure.
        """
        self.ensure_connected()
        info = self.get_symbol_info(symbol)
        if info is None:
            logger.error("No symbol info for %s", symbol)
            return None

        tick = mt5.symbol_info_tick(symbol)
        price = tick.ask if direction == "BUY" else tick.bid
        order_type = mt5.ORDER_TYPE_BUY if direction == "BUY" else mt5.ORDER_TYPE_SELL

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": round(volume, 2),
            "type": order_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": deviation,
            "magic": config.MAGIC_NUMBER,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(request)
        if result is None:
            logger.error("order_send returned None: %s", mt5.last_error())
            return None
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.warning("Order rejected [%s]: %s", result.retcode, result.comment)
            return None

        logger.info("Order placed: %s %s %.2f lots @ %.5f (sl=%.5f tp=%.5f)",
                    direction, symbol, volume, price, sl, tp)
        return result._asdict()

    def close_position(self, position) -> bool:
        """position: a row/dict from get_open_positions()"""
        self.ensure_connected()
        symbol = position["symbol"]
        volume = position["volume"]
        pos_type = position["type"]  # 0 = buy, 1 = sell
        tick = mt5.symbol_info_tick(symbol)
        close_type = mt5.ORDER_TYPE_SELL if pos_type == 0 else mt5.ORDER_TYPE_BUY
        price = tick.bid if pos_type == 0 else tick.ask

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": close_type,
            "position": position["ticket"],
            "price": price,
            "deviation": 20,
            "magic": config.MAGIC_NUMBER,
            "comment": "ai-trader-close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(request)
        ok = result is not None and result.retcode == mt5.TRADE_RETCODE_DONE
        logger.info("Close position %s -> %s", position["ticket"], "OK" if ok else "FAILED")
        return ok

    def modify_sl_tp(self, ticket: int, sl: float, tp: float) -> bool:
        self.ensure_connected()
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket,
            "sl": sl,
            "tp": tp,
        }
        result = mt5.order_send(request)
        return result is not None and result.retcode == mt5.TRADE_RETCODE_DONE
