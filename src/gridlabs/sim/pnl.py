"""PnL computation: revenue from discharge, cost from charge, efficiency, optional cycle cost."""

from gridlabs.core.types import BatteryConfig


def compute_pnl(
    price: float,
    charge_mw: float,
    discharge_mw: float,
    timestep_hours: float,
    cycle_cost_per_mwh: float = 0.0,
) -> float:
    """
    Single-interval PnL ($).
    Revenue from discharge: price * discharge_mw * dt (energy sold at LMP).
    Cost from charge: price * charge_mw * dt (energy bought at LMP).
    Optional: subtract cycle_cost_per_mwh * (charge_mw*dt + discharge_mw*dt) for degradation proxy.
    """
    revenue = price * discharge_mw * timestep_hours
    cost = price * charge_mw * timestep_hours
    throughput_mwh = (charge_mw + discharge_mw) * timestep_hours
    degradation_cost = cycle_cost_per_mwh * throughput_mwh
    return revenue - cost - degradation_cost
