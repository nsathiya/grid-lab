"""Common feasibility clamps: enforce power and SOC bounds on actions."""

from gridlabs.core.types import BatteryConfig, StepAction
from gridlabs.models.battery import Battery


def clamp_action_to_bounds(
    battery: Battery,
    soc_mwh: float,
    action: StepAction,
) -> StepAction:
    """Clamp charge/discharge so next SOC stays in [soc_min, soc_max] and power <= P."""
    c, d = battery.clamp_action(soc_mwh, action.charge_mw, action.discharge_mw)
    return StepAction(charge_mw=c, discharge_mw=d)
