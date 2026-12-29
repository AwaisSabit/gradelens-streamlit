"""CSV loading, schema validation and honest data-quality counting."""
from __future__ import annotations

import io

import pandas as pd

from .constants import OPTIONAL_COLUMNS, REQUIRED_COLUMNS


class SchemaError(ValueError):
    """Raised when an uploaded file cannot be used at all."""


def normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim and lower-case column names so ' Score ' still matches."""
    out = df.copy()
    out.columns = [str(c).strip().lower().replace(" ", "_") for c in out.columns]
    return out


def check_schema(df: pd.DataFrame) -> None:
    """Raise SchemaError with a clear message if required columns are absent."""
    if df is None or len(df.columns) == 0:
        raise SchemaError("The file has no columns. Expected: " + ", ".join(REQUIRED_COLUMNS))
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise SchemaError(
            "Missing required column(s): " + ", ".join(missing)
            + ". Required columns are: " + ", ".join(REQUIRED_COLUMNS)
            + ". Optional columns are: " + ", ".join(OPTIONAL_COLUMNS) + "."
        )
    if len(df) == 0:
        raise SchemaError("The file has the right columns but no data rows.")
