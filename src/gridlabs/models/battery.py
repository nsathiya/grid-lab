"""Battery physics, SOC constraints, and SOC update equations."""

import math
from dataclasses import dataclass
from typing import Optional

from gridlabs.core.types import BatteryConfig


@dataclass
class Battery:
    """Battery state and parameters. SOC update: charging/discharging with efficiency."""

    config: BatteryConfig

    @property
    def P(self) -> float:
        """Max charge/discharge power (MW)."""
        return self.config.power_mw

    @property
    def E(self) -> float:
        """Energy capacity (MWh)."""
        return self.config.energy_mwh

    @property
    def eta_c(self) -> float:
        return self.config.eta_c

    @property
    def eta_d(self) -> float:
        return self.config.eta_d

    @property
    def dt_hours(self) -> float:
        return self.config.timestep_hours

    @property
    def soc_min(self) -> float:
        return self.config.soc_min_mwh

    @property
    def soc_max(self) -> float:
        return self.config.soc_max_mwh

    def soc_after_charge(self, soc_mwh: float, charge_mw: float) -> float:
        """SOC at t+1 when charging: s_{t+1} = s_t + eta_c * charge_mw * dt."""
        return soc_mwh + self.eta_c * charge_mw * self.dt_hours

    def soc_after_discharge(self, soc_mwh: float, discharge_mw: float) -> float:
        """SOC at t+1 when discharging: s_{t+1} = s_t - (discharge_mw * dt / eta_d)."""
        return soc_mwh - (discharge_mw * self.dt_hours / self.eta_d)

    def soc_step(self, soc_mwh: float, charge_mw: float, discharge_mw: float) -> float:
        """Combined SOC update: s_{t+1} = s_t + eta_c * x * dt - (y * dt / eta_d)."""
        next_soc = soc_mwh
        next_soc += self.eta_c * charge_mw * self.dt_hours
        next_soc -= (discharge_mw * self.dt_hours) / self.eta_d
        return next_soc

    def clamp_soc(self, soc_mwh: float) -> float:
        """Clamp SOC to [soc_min, soc_max]."""
        return max(self.soc_min, min(self.soc_max, soc_mwh))

    def clamp_action(
        self,
        soc_mwh: float,
        charge_mw: float,
        discharge_mw: float,
    ) -> tuple[float, float]:
        """
        Clamp charge/discharge so that next SOC stays within bounds and power <= P.
        Returns (charge_mw, discharge_mw) feasible.
        """
        charge_mw = max(0.0, min(self.P, charge_mw))
        discharge_mw = max(0.0, min(self.P, discharge_mw))
        next_soc = self.soc_step(soc_mwh, charge_mw, discharge_mw)
        if next_soc > self.soc_max:
            # Reduce charge or increase discharge to cap SOC
            excess = next_soc - self.soc_max
            # s + eta_c*x*dt - y*dt/eta_d = E => reduce x or increase y
            charge_reduce = excess / (self.eta_c * self.dt_hours)
            charge_mw = max(0.0, charge_mw - charge_reduce)
            next_soc = self.soc_step(soc_mwh, charge_mw, discharge_mw)
            if next_soc > self.soc_max:
                discharge_increase = (next_soc - self.soc_max) * self.eta_d / self.dt_hours
                discharge_mw = min(self.P, discharge_mw + discharge_increase)
        if next_soc < self.soc_min:
            excess = self.soc_min - next_soc
            discharge_reduce = excess / (self.dt_hours / self.eta_d)
            discharge_mw = max(0.0, discharge_mw - discharge_reduce)
            next_soc = self.soc_step(soc_mwh, charge_mw, discharge_mw)
            if next_soc < self.soc_min:
                charge_increase = (self.soc_min - next_soc) / (self.eta_c * self.dt_hours)
                charge_mw = min(self.P, charge_mw + charge_increase)
        return charge_mw, discharge_mw
