"""Attribution: which intervals drove PnL; spike capture; missed opportunities vs ceiling."""

import pandas as pd


def interval_contributions(backtest_df: pd.DataFrame) -> pd.DataFrame:
    """Per-interval PnL and price for attribution (e.g. top 10 revenue intervals)."""
    if backtest_df.empty or "pnl" not in backtest_df.columns:
        return pd.DataFrame()
    out = backtest_df[["timestamp", "price", "pnl"]].copy()
    out = out.sort_values("pnl", ascending=False).reset_index(drop=True)
    return out


def missed_spike_revenue(
    actual_pnl: pd.Series,
    ceiling_pnl: pd.Series,
    prices: pd.Series,
    spike_threshold: float = 300.0,
) -> float:
    """Revenue difference (ceiling - actual) during spike intervals; proxy for 'missed' opportunity."""
    spike_mask = prices >= spike_threshold
    if not spike_mask.any():
        return 0.0
    return float((ceiling_pnl.loc[spike_mask].sum() - actual_pnl.loc[spike_mask].sum()))
