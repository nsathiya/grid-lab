"""Tests for simulation engine."""

import pandas as pd
import pytest

from gridlabs.core.types import BatteryConfig, StepState
from gridlabs.sim.engine import run_backtest
from gridlabs.strategies.threshold import ThresholdArbitrage


@pytest.fixture
def battery_config() -> BatteryConfig:
    return BatteryConfig(
        power_mw=10,
        energy_mwh=20,
        round_trip_eff=0.9,
        soc_min_mwh=0,
        soc_max_mwh=20,
        timestep_minutes=15,
        cycle_cost_per_mwh=0.0,
    )


@pytest.fixture
def prices_df() -> pd.DataFrame:
    ts = pd.date_range("2024-01-01 00:00", periods=96, freq="15min")
    return pd.DataFrame({
        "timestamp": ts,
        "node": ["HB_NORTH"] * 96,
        "lmp": [50.0] * 96,
    })


def test_run_backtest_empty(prices_df: pd.DataFrame, battery_config: BatteryConfig) -> None:
    strategy = ThresholdArbitrage(power_mw=10, charge_threshold=0, discharge_threshold=100)
    result = run_backtest(
        prices_df.loc[prices_df["node"] == "MISSING"],
        strategy,
        battery_config,
        "MISSING",
    )
    assert result.empty
    assert list(result.columns) == ["timestamp", "price", "soc_mwh", "charge_mw", "discharge_mw", "pnl"]


def test_run_backtest_soc_bounds(prices_df: pd.DataFrame, battery_config: BatteryConfig) -> None:
    strategy = ThresholdArbitrage(power_mw=10, charge_threshold=0, discharge_threshold=100)
    result = run_backtest(prices_df, strategy, battery_config, "HB_NORTH")
    assert not result.empty
    assert result["soc_mwh"].min() >= 0
    assert result["soc_mwh"].max() <= 20
    assert (result["charge_mw"] >= 0).all()
    assert (result["discharge_mw"] >= 0).all()
