"""Normalization, gap filling, and validation for price series."""

import pandas as pd

from gridlabs.core.time import DEFAULT_TZ, INTERVAL_MINUTES, normalize_tz, to_interval_index
from gridlabs.data.schemas import validate_prices


def normalize_prices(
    df: pd.DataFrame,
    node: str | None = None,
    tz: str = DEFAULT_TZ,
) -> pd.DataFrame:
    """
    Normalize timestamps to tz, optionally filter by node. Expects columns: timestamp, node, lmp.
    """
    out = df.copy()
    if "timestamp" in out.columns:
        out["timestamp"] = pd.to_datetime(out["timestamp"], utc=False)
        out["timestamp"] = out["timestamp"].apply(lambda t: normalize_tz(t, tz))
    if node is not None and "node" in out.columns:
        out = out.loc[out["node"] == node].copy()
    return out.reset_index(drop=True)


def fill_missing_intervals(
    df: pd.DataFrame,
    freq: str = "15min",
    tz: str = DEFAULT_TZ,
    fill_method: str = "ffill",
) -> pd.DataFrame:
    """
    Reindex to full 15-min grid and fill missing LMP (e.g. ffill). Requires single node or pre-filtered.
    """
    if df.empty:
        return df
    start = df["timestamp"].min()
    end = df["timestamp"].max()
    full_index = to_interval_index(start, end, freq=freq, tz=tz)
    out = df.set_index("timestamp").reindex(full_index)
    if fill_method == "ffill":
        out = out.ffill().bfill()
    elif fill_method == "zero":
        out = out.fillna(0.0)
    out = out.reset_index().rename(columns={"index": "timestamp"})
    if "node" in df.columns and df["node"].nunique() == 1:
        out["node"] = df["node"].iloc[0]
    return out


def count_missing_intervals(df: pd.DataFrame, freq: str = "15min", tz: str = DEFAULT_TZ) -> int:
    """Return number of expected intervals that are missing."""
    if df.empty or len(df) < 2:
        return 0
    start = df["timestamp"].min()
    end = df["timestamp"].max()
    full_index = to_interval_index(start, end, freq=freq, tz=tz)
    existing = df.set_index("timestamp").index
    return pd.DatetimeIndex(full_index).difference(existing).size
