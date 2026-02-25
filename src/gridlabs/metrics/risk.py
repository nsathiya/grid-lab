"""CVaR, VaR, max drawdown, volatility."""

import pandas as pd


def max_drawdown(pnl_series: pd.Series) -> float:
    """Max drawdown from cumulative PnL (peak-to-trough)."""
    if pnl_series.empty or len(pnl_series) < 2:
        return 0.0
    cum = pnl_series.cumsum()
    peak = cum.cummax()
    dd = cum - peak
    return float(dd.min())


def cvar_95(pnl_series: pd.Series, alpha: float = 0.95) -> float:
    """Conditional VaR (expected shortfall) at alpha: mean of worst (1-alpha) fraction of outcomes."""
    if pnl_series.empty:
        return 0.0
    q = 1.0 - alpha
    var = pnl_series.quantile(q)
    tail = pnl_series[pnl_series <= var]
    if tail.empty:
        return float(var)
    return float(tail.mean())
