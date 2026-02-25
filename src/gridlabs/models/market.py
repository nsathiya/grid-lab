"""Price series helpers and slicing for backtest horizon."""

from typing import Optional

import pandas as pd


def get_prices_for_node(
    prices: pd.DataFrame,
    node: str,
    start: Optional[pd.Timestamp] = None,
    end: Optional[pd.Timestamp] = None,
) -> pd.DataFrame:
    """Filter prices to single node and optional time range. Returns DataFrame with timestamp index and 'lmp' column."""
    df = prices.loc[prices["node"] == node].copy()
    if start is not None:
        df = df.loc[pd.to_datetime(df["timestamp"]) >= start]
    if end is not None:
        df = df.loc[pd.to_datetime(df["timestamp"]) <= end]
    df = df.sort_values("timestamp").reset_index(drop=True)
    return df


def slice_prices(
    prices: pd.DataFrame,
    node: str,
    start_ts: pd.Timestamp,
    end_ts: pd.Timestamp,
) -> pd.Series:
    """
    Return a single Series of LMP indexed by timestamp for the given node and [start_ts, end_ts].
    """
    df = get_prices_for_node(prices, node, start=start_ts, end=end_ts)
    if df.empty:
        return pd.Series(dtype=float)
    df = df.set_index("timestamp")["lmp"]
    return df
