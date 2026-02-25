"""Tests for ingest and clean (schemas, validation)."""

import pandas as pd
import pytest

from gridlabs.data.schemas import validate_prices


def test_validate_prices_empty() -> None:
    ok, errs = validate_prices(pd.DataFrame(columns=["timestamp", "node", "lmp"]))
    assert not ok
    assert "empty" in str(errs).lower()


def test_validate_prices_ok() -> None:
    ts = pd.date_range("2024-01-01 00:00", periods=4, freq="15min")
    df = pd.DataFrame({"timestamp": ts, "node": ["HB_NORTH"] * 4, "lmp": [1.0, 2.0, 3.0, 4.0]})
    ok, errs = validate_prices(df)
    assert ok
    assert len(errs) == 0


def test_validate_prices_missing_columns() -> None:
    df = pd.DataFrame({"a": [1], "b": [2]})
    ok, errs = validate_prices(df)
    assert not ok


def test_validate_prices_chronological() -> None:
    ts = pd.date_range("2024-01-01 00:00", periods=4, freq="15min")
    df = pd.DataFrame({"timestamp": list(reversed(ts)), "node": ["N"] * 4, "lmp": [1.0] * 4})
    ok, errs = validate_prices(df)
    assert not ok
    assert any("chronological" in e.lower() for e in errs)
