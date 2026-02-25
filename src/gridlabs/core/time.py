"""Time utilities, timezone normalization, and interval handling for 15-min ERCOT data."""

from datetime import datetime
from typing import Optional

import pandas as pd


# ERCOT default
DEFAULT_TZ = "America/Chicago"
INTERVAL_MINUTES = 15
INTERVALS_PER_DAY = 24 * 60 // INTERVAL_MINUTES  # 96


def normalize_tz(ts: pd.Timestamp | datetime, tz: str = DEFAULT_TZ) -> pd.Timestamp:
    """Convert to timezone-aware Timestamp in given tz (default America/Chicago)."""
    if isinstance(ts, datetime):
        ts = pd.Timestamp(ts)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC").tz_convert(tz)
    else:
        ts = ts.tz_convert(tz)
    return ts


def to_interval_index(
    start: pd.Timestamp | datetime,
    end: pd.Timestamp | datetime,
    freq: str = "15min",
    tz: Optional[str] = DEFAULT_TZ,
) -> pd.DatetimeIndex:
    """Build a uniform 15-min interval index from start to end (inclusive of end)."""
    start = normalize_tz(start, tz) if tz else pd.Timestamp(start)
    end = normalize_tz(end, tz) if tz else pd.Timestamp(end)
    return pd.date_range(start=start, end=end, freq=freq, inclusive="both")


def interval_hours(minutes: int = INTERVAL_MINUTES) -> float:
    """Return timestep in hours (e.g. 15 min -> 0.25)."""
    return minutes / 60.0
