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


def validate_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean a raw frame and count every row that had to be dropped.

    Nothing is dropped silently: the returned quality dict counts missing
    values, non-numeric scores, out-of-range scores, bad max scores and
    duplicate student/subject/term rows separately.
    """
    df = normalise_columns(df)
    check_schema(df)
    quality = {
        "total_rows": int(len(df)),
        "valid_rows": 0,
        "dropped_rows": 0,
        "missing_value_rows": 0,
        "invalid_score_rows": 0,
        "out_of_range_rows": 0,
        "invalid_max_score_rows": 0,
        "duplicate_rows": 0,
    }
    work = df.copy()
    for col in ["student_id", "student_name", "cohort", "subject", "term"]:
        work[col] = work[col].astype("string").str.strip()
    if "city" not in work.columns:
        work["city"] = "Unknown"
    else:
        work["city"] = work["city"].astype("string").str.strip().fillna("Unknown")
        work.loc[work["city"] == "", "city"] = "Unknown"
    if "max_score" not in work.columns:
        work["max_score"] = 100.0
    # A blank score is a missing value; a written non-number is invalid.
    # Capture blankness before numeric coercion turns both into NaN.
    score_blank = work["score"].isna() | (work["score"].astype("string").str.strip() == "")
    work["score"] = pd.to_numeric(work["score"], errors="coerce")
    work["max_score"] = pd.to_numeric(work["max_score"], errors="coerce")

    text_columns = ["student_id", "student_name", "cohort", "subject", "term"]
    missing_mask = score_blank | work[text_columns].isna().any(axis=1) | (
        work[text_columns] == ""
    ).any(axis=1)
    quality["missing_value_rows"] = int(missing_mask.sum())
    work = work[~missing_mask]

    invalid_score = work["score"].isna()
    quality["invalid_score_rows"] = int(invalid_score.sum())
    work = work[~invalid_score]

    invalid_max = work["max_score"].isna() | (work["max_score"] <= 0)
    quality["invalid_max_score_rows"] = int(invalid_max.sum())
    work = work[~invalid_max]

    out_of_range = (work["score"] < 0) | (work["score"] > work["max_score"])
    quality["out_of_range_rows"] = int(out_of_range.sum())
    work = work[~out_of_range]

    before = len(work)
    work = work.drop_duplicates(subset=["student_id", "subject", "term"], keep="first")
    quality["duplicate_rows"] = int(before - len(work))

    if len(work) == 0:
        raise SchemaError(
            "No usable rows remained after validation. Check for blank fields, "
            "non-numeric scores, or scores above max_score."
        )
    work = work.copy()
    work["percentage"] = (work["score"] / work["max_score"] * 100).round(2)
    keep = ["student_id", "student_name", "cohort", "city", "subject", "term",
            "score", "max_score", "percentage"]
    work = work[keep].sort_values(["cohort", "student_id", "term", "subject"]).reset_index(drop=True)
    quality["valid_rows"] = int(len(work))
    quality["dropped_rows"] = quality["total_rows"] - quality["valid_rows"]
    return work, quality


def load_csv_bytes(data: bytes) -> tuple[pd.DataFrame, dict]:
    """Parse uploaded CSV bytes, then validate them."""
    if not data:
        raise SchemaError("The uploaded file is empty.")
    try:
        raw = pd.read_csv(io.BytesIO(data))
    except Exception as exc:  # pandas raises several parser error types
        raise SchemaError(f"Could not read that file as CSV: {exc}") from exc
    return validate_dataframe(raw)


def load_csv_text(text: str) -> tuple[pd.DataFrame, dict]:
    """Parse CSV text, then validate it. Handy for tests and examples."""
    return load_csv_bytes(text.encode("utf-8"))
