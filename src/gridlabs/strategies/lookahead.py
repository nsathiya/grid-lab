"""Strategy 2: Rolling lookahead — use simple forecast proxy over next N hours to allocate SOC."""

from typing import Optional

import numpy as np

from gridlabs.core.types import StepAction, StepState
from gridlabs.strategies.base import Strategy


class LookaheadStrategy(Strategy):
    """
    Look ahead 12–24 hours; use rolling mean or lag-based proxy.
    Allocate SOC: charge when price below forecast mean, discharge when above.
    """

    def __init__(
        self,
        power_mw: float,
        lookahead_intervals: int = 48,  # 12 hours at 15-min
        charge_quantile: float = 0.33,
        discharge_quantile: float = 0.67,
    ):
        self.power_mw = power_mw
        self.lookahead_intervals = lookahead_intervals
        self.charge_quantile = charge_quantile
        self.discharge_quantile = discharge_quantile
        self._future_prices: Optional[list[float]] = []

    def set_future_prices(self, prices: list[float]) -> None:
        """Set the next N prices (for simulation: engine passes lookahead window)."""
        self._future_prices = list(prices)

    def reset(self) -> None:
        self._future_prices = []

    def step(self, state: StepState) -> StepAction:
        if not self._future_prices or len(self._future_prices) < 2:
            return StepAction(0.0, 0.0)
        arr = np.array(self._future_prices[: self.lookahead_intervals])
        low = np.quantile(arr, self.charge_quantile)
        high = np.quantile(arr, self.discharge_quantile)
        if state.price < low:
            return StepAction(charge_mw=self.power_mw, discharge_mw=0.0)
        if state.price > high:
            return StepAction(charge_mw=0.0, discharge_mw=self.power_mw)
        return StepAction(0.0, 0.0)
