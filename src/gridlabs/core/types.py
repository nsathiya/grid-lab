"""Dataclasses and type definitions for configs and strategy I/O."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class BatteryConfig:
    """Battery physical and economic parameters (from battery_default.yaml)."""

    power_mw: float
    energy_mwh: float
    round_trip_eff: float
    soc_min_mwh: float
    soc_max_mwh: float
    timestep_minutes: int
    cycle_cost_per_mwh: float = 0.0

    @property
    def eta_c(self) -> float:
        """Charge efficiency (sqrt of round-trip)."""
        import math
        return math.sqrt(self.round_trip_eff)

    @property
    def eta_d(self) -> float:
        """Discharge efficiency (sqrt of round-trip)."""
        return self.eta_c

    @property
    def timestep_hours(self) -> float:
        return self.timestep_minutes / 60.0


@dataclass
class BacktestConfig:
    """Backtest run parameters (from backtest_default.yaml)."""

    start: str | datetime
    end: str | datetime
    node: str
    strategy: str  # threshold | lookahead | foresight_lp
    timezone: str = "America/Chicago"


@dataclass
class StepState:
    """State passed to strategy.step() each timestep."""

    ts: Any  # pd.Timestamp or datetime
    price: float
    soc_mwh: float


@dataclass
class StepAction:
    """Action returned by strategy.step(); engine enforces feasibility."""

    charge_mw: float = 0.0
    discharge_mw: float = 0.0
