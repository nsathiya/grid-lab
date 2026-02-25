"""DuckDB / SQLite I/O and parquet writers for processed prices."""

from pathlib import Path
from typing import Optional

import pandas as pd


def write_parquet(df: pd.DataFrame, path: str | Path) -> None:
    """Write prices (or any DataFrame) to parquet."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


def read_parquet(path: str | Path) -> pd.DataFrame:
    """Read parquet to DataFrame."""
    return pd.read_parquet(path)


def get_duckdb_path(base_dir: str | Path = "data/duckdb") -> Path:
    """Return path to default DuckDB file."""
    return Path(base_dir) / "gridlabs.duckdb"


def write_duckdb(
    df: pd.DataFrame,
    table: str = "prices",
    path: Optional[str | Path] = None,
    if_exists: str = "replace",
) -> None:
    """Write DataFrame to DuckDB table."""
    try:
        import duckdb
    except ImportError:
        raise ImportError("duckdb is required for write_duckdb")
    db_path = path or get_duckdb_path()
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.register("df", df)
    con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM df")
    con.close()


def read_duckdb(
    table: str = "prices",
    path: Optional[str | Path] = None,
    where: Optional[str] = None,
) -> pd.DataFrame:
    """Read DuckDB table to DataFrame. Optional SQL WHERE clause."""
    try:
        import duckdb
    except ImportError:
        raise ImportError("duckdb is required for read_duckdb")
    db_path = path or get_duckdb_path()
    if not Path(db_path).exists():
        return pd.DataFrame()
    con = duckdb.connect(str(db_path), read_only=True)
    q = f"SELECT * FROM {table}"
    if where:
        q += f" WHERE {where}"
    df = con.execute(q).fetchdf()
    con.close()
    return df
