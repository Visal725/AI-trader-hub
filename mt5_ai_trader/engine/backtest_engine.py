"""
Bar-by-bar backtest engine. Not vectorized-for-speed — deliberately walks
bar by bar so it can reuse the exact same SignalGenerator + RiskManager
logic that runs live, which keeps backtest and live behaviour consistent
(avoids the classic "backtest lies" trap of separate code paths).
"""
import logging
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

import config
from core.technical_indicators import add_all_indicators
from core.risk_manager import RiskManager
from ai.models import AITradingModel
from ai.feature_engineering import build_feature_matrix
from engine.signal_generator import SignalGenerator

logger = logging.getLogger("mt5_ai_trader.backtest")


@dataclass
class BacktestResult:
    equity_curve: pd.Series
    trades: pd.DataFrame
    metrics: dict = field(default_factory=dict)


class BacktestEngine:
    def __init__(self, initial_balance: float = 10_000.0, spread_points: float = 10,
                 point_value: float = 0.0001):
        self.initial_balance = initial_balance
        self.spread_points = spread_points
        self.point_value = point_value

    def run(self, raw_df: pd.DataFrame, model: AITradingModel, warmup_bars: int = 200) -> BacktestResult:
        df = add_all_indicators(raw_df)
        generator = SignalGenerator(model)

        balance = self.initial_balance
        equity_curve = []
        trades = []
        open_trade = None  # dict: direction, entry, sl, tp, size

        for i in range(warmup_bars, len(df)):
            window = df.iloc[: i + 1]
            row = window.iloc[-1]
            price = row["close"]

            # --- manage open trade ---
            if open_trade:
                hit_tp = (price >= open_trade["tp"]) if open_trade["direction"] == "BUY" else (price <= open_trade["tp"])
                hit_sl = (price <= open_trade["sl"]) if open_trade["direction"] == "BUY" else (price >= open_trade["sl"])
                if hit_tp or hit_sl:
                    exit_price = open_trade["tp"] if hit_tp else open_trade["sl"]
                    pnl = (exit_price - open_trade["entry"]) * open_trade["size"]
                    if open_trade["direction"] == "SELL":
                        pnl = -pnl
                    balance += pnl
                    trades.append({
                        "entry_time": open_trade["entry_time"], "exit_time": row["time"],
                        "direction": open_trade["direction"], "entry": open_trade["entry"],
                        "exit": exit_price, "pnl": pnl, "outcome": "TP" if hit_tp else "SL",
                    })
                    open_trade = None

            # --- look for a new entry if flat ---
            if open_trade is None:
                sig = generator.generate(symbol="BACKTEST", indicator_df=window)
                if sig.direction in ("BUY", "SELL"):
                    risk = RiskManager()
                    sl, tp = risk.calculate_sl_tp(price, row["atr"], sig.direction)
                    risk_amount = balance * (config.RISK_PER_TRADE_PCT / 100)
                    price_risk = abs(price - sl)
                    size = risk_amount / price_risk if price_risk > 0 else 0
                    open_trade = {
                        "direction": sig.direction, "entry": price, "sl": sl, "tp": tp,
                        "size": size, "entry_time": row["time"],
                    }

            equity_curve.append(balance)

        equity_series = pd.Series(equity_curve, index=df["time"].iloc[warmup_bars:].values)
        trades_df = pd.DataFrame(trades)
        result = BacktestResult(equity_curve=equity_series, trades=trades_df)
        result.metrics = self._compute_metrics(equity_series, trades_df)
        return result

    def _compute_metrics(self, equity: pd.Series, trades: pd.DataFrame) -> dict:
        if equity.empty:
            return {}
        returns = equity.pct_change().dropna()
        total_return_pct = (equity.iloc[-1] / self.initial_balance - 1) * 100
        running_max = equity.cummax()
        drawdown = (equity - running_max) / running_max
        max_dd_pct = drawdown.min() * 100

        sharpe = 0.0
        if returns.std() > 0:
            sharpe = (returns.mean() / returns.std()) * np.sqrt(252 * 24 * 4)  # approx for M15 bars

        win_rate = 0.0
        profit_factor = 0.0
        if not trades.empty:
            wins = trades[trades["pnl"] > 0]
            losses = trades[trades["pnl"] <= 0]
            win_rate = len(wins) / len(trades) * 100
            gross_profit = wins["pnl"].sum()
            gross_loss = abs(losses["pnl"].sum())
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

        return {
            "total_return_pct": round(total_return_pct, 2),
            "max_drawdown_pct": round(max_dd_pct, 2),
            "sharpe_ratio": round(sharpe, 2),
            "total_trades": len(trades),
            "win_rate_pct": round(win_rate, 2),
            "profit_factor": round(profit_factor, 2),
            "final_balance": round(equity.iloc[-1], 2),
        }
