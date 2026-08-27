"""
Everything that stands between a "signal" and an actual order: position
sizing, stop loss / take profit calculation, and account-level circuit
breakers (daily loss limit, max drawdown, max open positions).
"""
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import config

logger = logging.getLogger("mt5_ai_trader.risk")


@dataclass
class SizingResult:
    volume: float
    sl_price: float
    tp_price: float
    risk_amount: float


class RiskManager:
    def __init__(self):
        self.day_start_equity = None
        self.day_start_date = None
        self.peak_equity = None

    # ------------------------------------------------------------------
    def _refresh_daily_baseline(self, current_equity: float):
        today = datetime.now(timezone.utc).date()
        if self.day_start_date != today:
            self.day_start_date = today
            self.day_start_equity = current_equity
        if self.peak_equity is None or current_equity > self.peak_equity:
            self.peak_equity = current_equity

    def daily_loss_limit_hit(self, current_equity: float) -> bool:
        self._refresh_daily_baseline(current_equity)
        if self.day_start_equity <= 0:
            return False
        loss_pct = (self.day_start_equity - current_equity) / self.day_start_equity * 100
        hit = loss_pct >= config.MAX_DAILY_LOSS_PCT
        if hit:
            logger.warning("Daily loss limit hit: -%.2f%% (limit %.2f%%)", loss_pct, config.MAX_DAILY_LOSS_PCT)
        return hit

    def max_drawdown_hit(self, current_equity: float) -> bool:
        self._refresh_daily_baseline(current_equity)
        if self.peak_equity <= 0:
            return False
        dd_pct = (self.peak_equity - current_equity) / self.peak_equity * 100
        hit = dd_pct >= config.MAX_TOTAL_DRAWDOWN_PCT
        if hit:
            logger.critical("MAX DRAWDOWN HIT: -%.2f%% from peak. Kill switch engaged.", dd_pct)
        return hit

    def can_open_new_position(self, open_positions_count: int, symbol_positions_count: int) -> bool:
        if open_positions_count >= config.MAX_OPEN_POSITIONS:
            logger.info("Max total open positions reached (%d).", config.MAX_OPEN_POSITIONS)
            return False
        if symbol_positions_count >= config.MAX_POSITIONS_PER_SYMBOL:
            logger.info("Max positions for this symbol reached (%d).", config.MAX_POSITIONS_PER_SYMBOL)
            return False
        return True

    def spread_acceptable(self, spread_points: int) -> bool:
        return spread_points <= config.MAX_SPREAD_POINTS

    # ------------------------------------------------------------------
    def calculate_sl_tp(self, entry_price: float, atr_value: float, direction: str) -> tuple[float, float]:
        sl_dist = atr_value * config.ATR_SL_MULTIPLIER
        tp_dist = atr_value * config.ATR_TP_MULTIPLIER
        if direction == "BUY":
            sl = entry_price - sl_dist
            tp = entry_price + tp_dist
        else:
            sl = entry_price + sl_dist
            tp = entry_price - tp_dist
        return round(sl, 5), round(tp, 5)

    def calculate_trailing_stop(self, current_price: float, atr_value: float, direction: str) -> float:
        dist = atr_value * config.TRAILING_ATR_MULTIPLIER
        return round(current_price - dist, 5) if direction == "BUY" else round(current_price + dist, 5)

    def position_size(self, equity: float, entry_price: float, sl_price: float,
                       symbol_info) -> SizingResult:
        """
        Volume sized so that a stop-loss hit loses ~RISK_PER_TRADE_PCT of equity.
        symbol_info: the MT5 symbol_info object (needs trade_tick_value, trade_tick_size,
        volume_min, volume_max, volume_step).
        """
        risk_amount = equity * (config.RISK_PER_TRADE_PCT / 100)
        price_risk = abs(entry_price - sl_price)
        if price_risk <= 0:
            return SizingResult(volume=symbol_info.volume_min, sl_price=sl_price,
                                 tp_price=0, risk_amount=risk_amount)

        tick_value = getattr(symbol_info, "trade_tick_value", 1.0) or 1.0
        tick_size = getattr(symbol_info, "trade_tick_size", 0.0001) or 0.0001
        value_per_unit_price = tick_value / tick_size  # $ per 1.0 lot per 1.0 price unit

        raw_volume = risk_amount / (price_risk * value_per_unit_price)

        step = symbol_info.volume_step or 0.01
        volume = max(symbol_info.volume_min, min(symbol_info.volume_max, raw_volume))
        volume = round(volume / step) * step
        volume = round(volume, 2)

        return SizingResult(volume=volume, sl_price=sl_price, tp_price=0, risk_amount=risk_amount)
