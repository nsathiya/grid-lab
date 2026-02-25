"""Tests for battery model and SOC update."""

import math
import pytest

from gridlabs.core.types import BatteryConfig
from gridlabs.models.battery import Battery


@pytest.fixture
def config() -> BatteryConfig:
    return BatteryConfig(
        power_mw=100,
        energy_mwh=200,
        round_trip_eff=0.9,
        soc_min_mwh=0,
        soc_max_mwh=200,
        timestep_minutes=15,
        cycle_cost_per_mwh=0.0,
    )


@pytest.fixture
def battery(config: BatteryConfig) -> Battery:
    return Battery(config)


def test_eta_c_eta_d(battery: Battery) -> None:
    assert abs(battery.eta_c - math.sqrt(0.9)) < 1e-6
    assert battery.eta_c == battery.eta_d


def test_soc_after_charge(battery: Battery) -> None:
    soc = 0.0
    next_soc = battery.soc_after_charge(soc, 100.0)
    # 0 + sqrt(0.9) * 100 * 0.25
    expected = math.sqrt(0.9) * 100 * 0.25
    assert abs(next_soc - expected) < 1e-6


def test_soc_after_discharge(battery: Battery) -> None:
    soc = 100.0
    next_soc = battery.soc_after_discharge(soc, 100.0)
    # 100 - (100 * 0.25 / sqrt(0.9))
    expected = 100 - (100 * 0.25 / math.sqrt(0.9))
    assert abs(next_soc - expected) < 1e-6


def test_soc_step_combined(battery: Battery) -> None:
    soc = 50.0
    next_soc = battery.soc_step(soc, 50.0, 0.0)
    assert next_soc > 50.0
    next_soc2 = battery.soc_step(50.0, 0.0, 50.0)
    assert next_soc2 < 50.0


def test_clamp_soc(battery: Battery) -> None:
    assert battery.clamp_soc(-10.0) == 0.0
    assert battery.clamp_soc(300.0) == 200.0
    assert battery.clamp_soc(100.0) == 100.0
