"""Revenue, per-MW, drawdown, spike capture, negative price capture, concentration."""

import pandas as pd


def total_revenue(pnl_series: pd.Series) -> float:
    """Sum of PnL over all intervals."""
    return float(pnl_series.sum())


def revenue_per_mw(pnl_series: pd.Series, power_mw: float) -> float:
    """Total revenue / power_mw ($/MW)."""
    if power_mw <= 0:
        return 0.0
    return total_revenue(pnl_series) / power_mw


def mean_daily_revenue(pnl_series: pd.Series, timestamps: pd.Series | None = None) -> float:
    """Mean of daily total revenue. If timestamps not provided, assumes pnl_series has DatetimeIndex."""
    if pnl_series.empty:
        return 0.0
    if timestamps is not None:
        daily = pd.DataFrame({"pnl": pnl_series.values, "date": pd.to_datetime(timestamps).date()})
    else:
        daily = pd.DataFrame({"pnl": pnl_series.values}, index=pnl_series.index)
        idx = pd.to_datetime(daily.index)
        daily["date"] = idx.date if hasattr(idx, "date") else pd.Series(idx).dt.date.values
    by_day = daily.groupby("date")["pnl"].sum()
    return float(by_day.mean())


def std_daily_revenue(pnl_series: pd.Series, timestamps: pd.Series | None = None) -> float:
    """Std dev of daily total revenue."""
    if pnl_series.empty or len(pnl_series) < 2:
        return 0.0
    if timestamps is not None:
        daily = pd.DataFrame({"pnl": pnl_series.values, "date": pd.to_datetime(timestamps).date()})
    else:
        daily = pd.DataFrame({"pnl": pnl_series.values}, index=pnl_series.index)
        idx = pd.to_datetime(daily.index)
        daily["date"] = idx.date if hasattr(idx, "date") else pd.Series(idx).dt.date.values
    by_day = daily.groupby("date")["pnl"].sum()
    return float(by_day.std())


def spike_capture_rate(
    pnl_series: pd.Series,
    prices: pd.Series,
    spike_threshold: float = 300.0,
) -> float:
    """Fraction of revenue earned during intervals where price > spike_threshold."""
    total = pnl_series.sum()
    if total <= 0:
        return 0.0
    spike_mask = prices >= spike_threshold
    if not spike_mask.any():
        return 0.0
    spike_revenue = pnl_series.loc[spike_mask].sum()
    return float(spike_revenue / total)


def negative_price_capture_rate(pnl_series: pd.Series, prices: pd.Series) -> float:
    """Fraction of revenue (or cost savings) from intervals where price < 0."""
    total = pnl_series.sum()
    if total <= 0:
        return 0.0
    neg_mask = prices < 0
    if not neg_mask.any():
        return 0.0
    neg_revenue = pnl_series.loc[neg_mask].sum()
    return float(neg_revenue / total)


def revenue_concentration(pnl_series: pd.Series, timestamps: pd.Series | None = None, top_n_days: int = 5) -> float:
    """Fraction of total revenue from top N days."""
    if pnl_series.empty:
        return 0.0
    if timestamps is not None:
        daily = pd.DataFrame({"pnl": pnl_series.values, "date": pd.to_datetime(timestamps).dt.date})
    else:
        daily = pd.DataFrame({"pnl": pnl_series.values}, index=pnl_series.index)
        idx = pd.to_datetime(daily.index)
        daily["date"] = idx.date if hasattr(idx, "date") else pd.Series(idx).dt.date.values
    by_day = daily.groupby("date")["pnl"].sum()
    total = by_day.sum()
    if total <= 0:
        return 0.0
    top = by_day.nlargest(top_n_days).sum()
    return float(top / total)
