"""Strategy 1: Naive threshold arbitrage — charge if price < X, discharge if price > Y, else idle."""

from gridlabs.core.types import StepAction, StepState
from gridlabs.strategies.base import Strategy


class ThresholdArbitrage(Strategy):
    """
    If price < charge_threshold -> charge at max power.
    If price > discharge_threshold -> discharge at max power.
    Else -> idle.
    """

    def __init__(
        self,
        power_mw: float,
        charge_threshold: float,
        discharge_threshold: float,
    ):
        self.power_mw = power_mw
        self.charge_threshold = charge_threshold
        self.discharge_threshold = discharge_threshold

    def step(self, state: StepState) -> StepAction:
        if state.price < self.charge_threshold:
            return StepAction(charge_mw=self.power_mw, discharge_mw=0.0)
        if state.price > self.discharge_threshold:
            return StepAction(charge_mw=0.0, discharge_mw=self.power_mw)
        return StepAction(charge_mw=0.0, discharge_mw=0.0)
