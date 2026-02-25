"""Download/parsing adapters for ERCOT price data. Placeholder for real API/file ingestion."""

from pathlib import Path
from typing import Optional

import pandas as pd

from gridlabs.core.logging import get_logger
from gridlabs.data.clean import fill_missing_intervals, normalize_prices
from gridlabs.data.schemas import validate_prices
from gridlabs.data.store import write_parquet

log = get_logger(__name__)


def load_ercot_csv(path: str | Path) -> pd.DataFrame:
    """
    Load ERCOT LMP from a CSV. Expects columns that can be mapped to timestamp, node, lmp.
    If your CSV uses different names (e.g. SettlementPoint, LMP), override in a wrapper.
    """
    df = pd.read_csv(path)
    # Common ERCOT names -> canonical
    renames = {}
    if "SettlementPoint" in df.columns and "node" not in df.columns:
        renames["SettlementPoint"] = "node"
    if "LMP" in df.columns and "lmp" not in df.columns:
        renames["LMP"] = "lmp"
    if "DeliveryDate" in df.columns and "timestamp" not in df.columns:
        renames["DeliveryDate"] = "timestamp"
    # If there's DeliveryHour + DeliveryInterval, build timestamp
    if renames:
        df = df.rename(columns=renames)
    if "timestamp" not in df.columns and "DeliveryDate" in df.columns:
        df["timestamp"] = pd.to_datetime(df["DeliveryDate"])
    df = df[["timestamp", "node", "lmp"]].copy()
    return df


def ingest_ercot(
    source: str = "ercot",
    start: Optional[str] = None,
    end: Optional[str] = None,
    nodes: Optional[list[str]] = None,
    raw_dir: str | Path = "data/raw",
    processed_dir: str | Path = "data/processed",
    tz: str = "America/Chicago",
) -> pd.DataFrame:
    """
    Ingest ERCOT data. For v1, looks for existing CSV/parquet in raw_dir; no live API.
    Returns cleaned prices DataFrame and writes to processed_dir.
    """
    raw_dir = Path(raw_dir)
    processed_dir = Path(processed_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)

    # Try to find any raw file (CSV or parquet)
    found = list(raw_dir.glob("*.csv")) or list(raw_dir.glob("*.parquet"))
    if not found:
        log.warning("No raw files in %s; returning empty DataFrame. Add CSV/parquet for ingestion.", raw_dir)
        return pd.DataFrame(columns=["timestamp", "node", "lmp"])

    dfs = []
    for f in found:
        if f.suffix.lower() == ".csv":
            df = load_ercot_csv(f)
        else:
            df = pd.read_parquet(f)
        if "timestamp" not in df.columns:
            continue
        dfs.append(df)
    if not dfs:
        return pd.DataFrame(columns=["timestamp", "node", "lmp"])
    df = pd.concat(dfs, ignore_index=True)
    df = df.drop_duplicates(subset=["timestamp", "node"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    if nodes:
        df = df.loc[df["node"].isin(nodes)].copy()
    if start:
        df = df.loc[pd.to_datetime(df["timestamp"]) >= start].copy()
    if end:
        df = df.loc[pd.to_datetime(df["timestamp"]) <= end].copy()

    df = normalize_prices(df, tz=tz)
    # Per-node fill for missing intervals
    if not df.empty and "node" in df.columns:
        pieces = []
        for node in df["node"].unique():
            sub = df.loc[df["node"] == node].copy()
            sub = fill_missing_intervals(sub, tz=tz)
            pieces.append(sub)
        df = pd.concat(pieces, ignore_index=True).sort_values(["node", "timestamp"]).reset_index(drop=True)

    ok, errs = validate_prices(df)
    if not ok:
        log.warning("Validation issues: %s", errs)
    else:
        log.info("Validated prices: %d rows", len(df))

    out_path = processed_dir / "prices.parquet"
    write_parquet(df, out_path)
    log.info("Wrote %s", out_path)
    return df
