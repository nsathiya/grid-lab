"""Tests for perfect-foresight LP."""

import numpy as np
import pytest

from gridlabs.strategies.foresight_lp import solve_foresight_lp


def test_foresight_lp_simple() -> None:
    # One high price, one low: should charge at low, discharge at high
    p = np.array([10.0, 100.0])
    dt = 0.25
    P, E = 10.0, 20.0
    eta = np.sqrt(0.9)
    s0 = 0.0
    x, y, s, obj = solve_foresight_lp(p, dt, P, E, eta, eta, s0)
    assert x[0] >= 0 and y[0] >= 0
    assert x[1] >= 0 and y[1] >= 0
    assert abs(s[0] - s0) < 1e-10
    assert np.all(s >= 0) and np.all(s <= E)
    assert np.all(x <= P) and np.all(y <= P)
    # Should make money: discharge when high, charge when low
    assert obj > 0


def test_foresight_lp_soc_dynamics() -> None:
    p = np.array([0.0, 0.0, 50.0])
    dt = 0.25
    P, E = 10.0, 25.0
    eta = 1.0  # no loss
    s0 = 0.0
    x, y, s, _ = solve_foresight_lp(p, dt, P, E, eta, eta, s0)
    # s1 = s0 + eta*x0*dt - y0/eta*dt = 0 + x0*0.25
    # s2 = s1 + x1*0.25
    # s3 = s2 - y2*0.25. We expect charge in 0,1 and discharge in 2
    assert s[3] >= 0 and s[3] <= E
