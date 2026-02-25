"""Table schemas and validation rules for prices and derived data."""

import pandas as pd

# prices table: timestamp (datetime), node (str), lmp (float)
# Requirements: uniform 15-min intervals, tz normalized, no missing intervals, chronological

PRICES_COLUMNS = ["timestamp", "node", "lmp"]
PRICES_DTYPES = {"timestamp": "datetime64[ns]", "node": "string", "lmp": "float64"}


def validate_prices(df: pd.DataFrame) -> tuple[bool, list[str]]:
    """
    Validate prices DataFrame. Returns (ok, list of error messages).
    """
    errors: list[str] = []

    if not all(c in df.columns for c in PRICES_COLUMNS):
        errors.append(f"Missing columns; expected {PRICES_COLUMNS}")
        return False, errors

    if df.empty:
        errors.append("DataFrame is empty")
        return False, errors

    if df["timestamp"].isna().any():
        errors.append("timestamp has NaT")

    if df["lmp"].isna().any():
        errors.append("lmp has NaN")

    if not pd.api.types.is_numeric_dtype(df["lmp"]):
        errors.append("lmp must be numeric")

    # Check chronological order
    if not df["timestamp"].is_monotonic_increasing:
        errors.append("timestamp must be strictly chronological")

    # Check 15-min spacing (allow for one interval)
    if len(df) > 1:
        diffs = df["timestamp"].diff().dropna()
        expected = pd.Timedelta(minutes=15)
        if not (diffs == expected).all():
            bad = (diffs != expected).sum()
            errors.append(f"Expected uniform 15-min intervals; {bad} gaps deviate")

    return len(errors) == 0, errors


# For downstream code that expects a "schema" object
PRICES_SCHEMA = {
    "columns": PRICES_COLUMNS,
    "dtypes": PRICES_DTYPES,
    "validate": validate_prices,
}
