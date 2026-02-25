"""Strategy interface: step(state) -> action."""

from gridlabs.core.types import StepAction, StepState


class Strategy:
    """Base strategy: receives current time, price, SOC; returns charge/discharge action."""

    def reset(self) -> None:
        """Reset any internal state (e.g. lookahead buffer)."""
        pass

    def step(self, state: StepState) -> StepAction:
        """Return charge_mw and discharge_mw for this timestep. Engine enforces feasibility."""
        raise NotImplementedError
