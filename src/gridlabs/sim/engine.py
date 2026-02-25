"""Simulation loop: iterate prices, call strategy.step(), enforce constraints, update SOC, compute PnL."""

from typing import Optional

import pandas as pd

from gridlabs.core.types import BatteryConfig, StepAction, StepState
from gridlabs.models.battery import Battery
from gridlabs.sim.constraints import clamp_action_to_bounds
from gridlabs.sim.pnl import compute_pnl
from gridlabs.strategies.base import Strategy


def run_backtest(
    prices: pd.DataFrame,
    strategy: Strategy,
    battery_config: BatteryConfig,
    node: str,
    initial_soc_mwh: Optional[float] = None,
) -> pd.DataFrame:
    """
    Run backtest: one row per timestep with timestamp, price, soc, charge_mw, discharge_mw, pnl.
    prices must have columns: timestamp, node, lmp (filter to node before or pass pre-filtered).
    """
    battery = Battery(battery_config)
    df = prices.loc[prices["node"] == node].sort_values("timestamp").reset_index(drop=True)
    if df.empty:
        return pd.DataFrame(
            columns=["timestamp", "price", "soc_mwh", "charge_mw", "discharge_mw", "pnl"]
        )

    soc = initial_soc_mwh if initial_soc_mwh is not None else battery.soc_min
    dt = battery_config.timestep_hours
    cycle_cost = battery_config.cycle_cost_per_mwh
    strategy.reset()

    rows = []
    for _, row in df.iterrows():
        ts = row["timestamp"]
        price = float(row["lmp"])
        state = StepState(ts=ts, price=price, soc_mwh=soc)
        action = strategy.step(state)
        action = clamp_action_to_bounds(battery, soc, action)
        pnl = compute_pnl(price, action.charge_mw, action.discharge_mw, dt, cycle_cost)
        soc = battery.soc_step(soc, action.charge_mw, action.discharge_mw)
        soc = battery.clamp_soc(soc)
        rows.append({
            "timestamp": ts,
            "price": price,
            "soc_mwh": soc,
            "charge_mw": action.charge_mw,
            "discharge_mw": action.discharge_mw,
            "pnl": pnl,
        })
    return pd.DataFrame(rows)
