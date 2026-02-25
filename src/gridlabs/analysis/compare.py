"""Strategy comparisons, regime slice comparisons."""

import pandas as pd


def compare_strategies_by_regime(
    results: dict[str, pd.DataFrame],
    regime_labels: pd.Series,
    power_mw: float = 1.0,
) -> pd.DataFrame:
    """
    results: dict mapping strategy name -> backtest DataFrame with columns timestamp, pnl, price.
    regime_labels: Series indexed by date (or same length as each result) with regime label per day.
    Returns summary DataFrame: strategy, regime, total_revenue, mean_daily_revenue, etc.
    """
    from gridlabs.metrics.performance import mean_daily_revenue, std_daily_revenue, total_revenue

    rows = []
    for name, df in results.items():
        if df.empty or "pnl" not in df.columns:
            continue
        df = df.copy()
        df["date"] = pd.to_datetime(df["timestamp"]).dt.date
        for regime in regime_labels.unique():
            mask = regime_labels == regime
            dates_in_regime = regime_labels[mask].index
            sub = df.loc[df["date"].isin(dates_in_regime)]
            if sub.empty:
                continue
            rows.append({
                "strategy": name,
                "regime": regime,
                "total_revenue": total_revenue(sub["pnl"]),
                "mean_daily_revenue": mean_daily_revenue(sub["pnl"], sub["timestamp"]),
                "std_daily_revenue": std_daily_revenue(sub["pnl"], sub["timestamp"]),
            })
    return pd.DataFrame(rows)


def compare_strategies_summary(results: dict[str, pd.DataFrame], power_mw: float) -> pd.DataFrame:
    """Summary table: strategy, total_revenue, revenue_per_mw, mean_daily, std_daily, max_drawdown, cvar_95."""
    from gridlabs.metrics.performance import revenue_per_mw, std_daily_revenue, total_revenue
    from gridlabs.metrics.risk import cvar_95, max_drawdown
    from gridlabs.metrics.performance import mean_daily_revenue

    rows = []
    for name, df in results.items():
        if df.empty or "pnl" not in df.columns:
            continue
        pnl = df["pnl"]
        ts = df["timestamp"] if "timestamp" in df.columns else None
        rows.append({
            "strategy": name,
            "total_revenue": total_revenue(pnl),
            "revenue_per_mw": revenue_per_mw(pnl, power_mw),
            "mean_daily_revenue": mean_daily_revenue(pnl, ts),
            "std_daily_revenue": std_daily_revenue(pnl, ts),
            "max_drawdown": max_drawdown(pnl),
            "cvar_95": cvar_95(pnl),
        })
    return pd.DataFrame(rows)
