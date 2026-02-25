"""Matplotlib plots for prices, SOC, dispatch."""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd


def plot_prices(
    prices: pd.Series,
    title: str = "LMP",
    path: Optional[str | Path] = None,
) -> None:
    """Plot price series (index = timestamp)."""
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(prices.index, prices.values)
    ax.set_title(title)
    ax.set_ylabel("$/MWh")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path)
    plt.close(fig)


def plot_soc_and_dispatch(
    backtest_df: pd.DataFrame,
    title: str = "SOC and dispatch",
    path: Optional[str | Path] = None,
) -> None:
    """Plot SOC and charge/discharge from backtest DataFrame (timestamp, soc_mwh, charge_mw, discharge_mw)."""
    if backtest_df.empty or "soc_mwh" not in backtest_df.columns:
        return
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
    ts = pd.to_datetime(backtest_df["timestamp"])
    axes[0].fill_between(ts, backtest_df["soc_mwh"], alpha=0.7)
    axes[0].set_ylabel("SOC (MWh)")
    axes[0].set_title(title)
    axes[0].grid(True, alpha=0.3)
    if "charge_mw" in backtest_df.columns:
        axes[1].step(ts, backtest_df["charge_mw"], where="post", label="Charge (MW)")
    if "discharge_mw" in backtest_df.columns:
        axes[2].step(ts, backtest_df["discharge_mw"], where="post", label="Discharge (MW)")
    axes[1].set_ylabel("Charge (MW)")
    axes[2].set_ylabel("Discharge (MW)")
    for ax in axes[1:]:
        ax.legend(loc="upper right")
        ax.grid(True, alpha=0.3)
    fig.tight_layout()
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path)
    plt.close(fig)
