"""Daily features: max, mean, std, % negative, % > $300 for regime tagging."""

import pandas as pd


def daily_features(prices: pd.Series) -> dict:
    """
    Compute per-day features from a price Series (index = timestamp, values = LMP).
    Returns dict with max_price, mean_price, std_price, pct_negative, pct_above_300.
    """
    if prices.empty:
        return {
            "max_price": 0.0,
            "mean_price": 0.0,
            "std_price": 0.0,
            "pct_negative": 0.0,
            "pct_above_300": 0.0,
        }
    n = len(prices)
    return {
        "max_price": float(prices.max()),
        "mean_price": float(prices.mean()),
        "std_price": float(prices.std()) if n > 1 else 0.0,
        "pct_negative": float((prices < 0).sum() / n) if n else 0.0,
        "pct_above_300": float((prices > 300).sum() / n) if n else 0.0,
    }


def daily_features_from_df(prices_df: pd.DataFrame, node: str) -> pd.DataFrame:
    """
    For each day in prices_df (columns timestamp, node, lmp), compute features.
    Returns DataFrame with date index and columns max_price, mean_price, std_price, pct_negative, pct_above_300.
    """
    df = prices_df.loc[prices_df["node"] == node].copy()
    if df.empty:
        return pd.DataFrame()
    df["date"] = pd.to_datetime(df["timestamp"]).dt.date
    out = []
    for date, g in df.groupby("date"):
        feats = daily_features(g.set_index("timestamp")["lmp"])
        feats["date"] = date
        out.append(feats)
    return pd.DataFrame(out).set_index("date")
