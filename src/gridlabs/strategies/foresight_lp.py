"""Strategy 3: Perfect-foresight LP/MILP upper bound — max revenue over horizon under constraints."""

from typing import Optional

import numpy as np

from gridlabs.core.types import StepAction, StepState
from gridlabs.strategies.base import Strategy


def solve_foresight_lp(
    p: np.ndarray,
    dt: float,
    P: float,
    E: float,
    eta_c: float,
    eta_d: float,
    s0: float,
    c_deg: float = 0.0,
    use_milp: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """
    Solve perfect-foresight arbitrage LP (or MILP if use_milp).
    p = price vector ($/MWh), length T.
    Returns (x, y, s, objective): charge MW, discharge MW, SOC at end of each period, obj value.
    """
    try:
        import cvxpy as cp
    except ImportError:
        raise ImportError("cvxpy is required for foresight_lp")
    T = len(p)
    x = cp.Variable(T, nonneg=True)
    y = cp.Variable(T, nonneg=True)
    s = cp.Variable(T + 1, nonneg=True)
    constraints = [
        s[0] == s0,
        x <= P,
        y <= P,
        s <= E,
    ]
    for t in range(T):
        constraints.append(
            s[t + 1] == s[t] + eta_c * x[t] * dt - (1.0 / eta_d) * y[t] * dt
        )
    revenue = cp.sum(cp.multiply(p, y) * dt) - cp.sum(cp.multiply(p, x) * dt)
    if c_deg > 0:
        revenue -= c_deg * cp.sum(x + y) * dt
    if use_milp:
        z = cp.Variable(T, boolean=True)
        for t in range(T):
            constraints.append(x[t] <= P * z[t])
            constraints.append(y[t] <= P * (1 - z[t]))
    prob = cp.Problem(cp.Maximize(revenue), constraints)
    try:
        prob.solve(solver=cp.ECOS if not use_milp else cp.GLPK_MI, verbose=False)
    except cp.error.SolverError:
        prob.solve(verbose=False)  # use CVXPy default solver (e.g. CLARABEL, SCS)
    x_val = np.maximum(0.0, x.value) if x.value is not None else np.zeros(T)
    y_val = np.maximum(0.0, y.value) if y.value is not None else np.zeros(T)
    s_val = s.value if s.value is not None else np.zeros(T + 1)
    return x_val, y_val, s_val, float(prob.value) if prob.value is not None else 0.0


class ForesightLPStrategy(Strategy):
    """
    Perfect-foresight: solve LP for the current day (or window), then execute the first action.
    For daily ceiling benchmark, the engine typically runs one LP per day and replays (x_t, y_t).
    This wrapper is used when the engine passes a pre-solved schedule; step() looks up action by index.
    """

    def __init__(
        self,
        power_mw: float,
        energy_mwh: float,
        eta_c: float,
        eta_d: float,
        timestep_hours: float,
        cycle_cost_per_mwh: float = 0.0,
    ):
        self.power_mw = power_mw
        self.energy_mwh = energy_mwh
        self.eta_c = eta_c
        self.eta_d = eta_d
        self.timestep_hours = timestep_hours
        self.cycle_cost_per_mwh = cycle_cost_per_mwh
        self._schedule_x: Optional[np.ndarray] = None
        self._schedule_y: Optional[np.ndarray] = None
        self._t: int = 0

    def set_schedule(self, x: np.ndarray, y: np.ndarray) -> None:
        """Set the pre-solved charge/discharge schedule for the current window."""
        self._schedule_x = np.asarray(x)
        self._schedule_y = np.asarray(y)
        self._t = 0

    def reset(self) -> None:
        self._t = 0

    def step(self, state: StepState) -> StepAction:
        if self._schedule_x is None or self._schedule_y is None:
            return StepAction(0.0, 0.0)
        if self._t >= len(self._schedule_x):
            return StepAction(0.0, 0.0)
        cx = float(self._schedule_x[self._t])
        cy = float(self._schedule_y[self._t])
        self._t += 1
        return StepAction(charge_mw=cx, discharge_mw=cy)
