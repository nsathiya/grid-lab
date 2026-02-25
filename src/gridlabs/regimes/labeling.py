"""Rule-based regime labeling (Scarcity, High wind, Volatile, Normal)."""

from typing import Any


def label_regime(
    max_price: float,
    mean_price: float,
    std_price: float,
    pct_negative: float,
    pct_above_300: float,
    *,
    scarcity_threshold: float = 1000.0,
    high_wind_neg_pct: float = 0.15,
    volatile_std_threshold: float = 50.0,
) -> str:
    """
    Label regime from daily features.
    - Scarcity: max_price > scarcity_threshold
    - High wind: pct_negative > high_wind_neg_pct
    - Volatile: std_price > volatile_std_threshold (and not already scarcity/high_wind)
    - Normal: else
    """
    if max_price > scarcity_threshold:
        return "scarcity"
    if pct_negative > high_wind_neg_pct:
        return "high_wind"
    if std_price > volatile_std_threshold:
        return "volatile"
    return "normal"


def label_regime_from_features(features: dict, **kwargs: Any) -> str:
    """Label from a features dict (e.g. from daily_features())."""
    return label_regime(
        features.get("max_price", 0),
        features.get("mean_price", 0),
        features.get("std_price", 0),
        features.get("pct_negative", 0),
        features.get("pct_above_300", 0),
        **kwargs,
    )
