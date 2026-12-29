"""Filtering and headline numbers. Every figure in the app comes from
the same filtered frame, so headline, charts and comparisons always
describe the same students, subjects and terms."""
from __future__ import annotations

import re

import pandas as pd

from .constants import GRADE_BANDS, PASS_MARK



def _natural_key(text: str) -> tuple:
    """Sort key so 'Grade 9' comes before 'Grade 10'."""
    return tuple(int(part) if part.isdigit() else part for part in re.split(r"(\d+)", str(text)))


def apply_filters(df, cohorts=None, subjects=None, terms=None) -> pd.DataFrame:
    """Filter by cohort, subject and term. None or empty means 'all'."""
    out = df
    if cohorts:
        out = out[out["cohort"].isin(list(cohorts))]
    if subjects:
        out = out[out["subject"].isin(list(subjects))]
    if terms:
        out = out[out["term"].isin(list(terms))]
    return out.reset_index(drop=True)


def headline_kpis(df: pd.DataFrame) -> dict:
    """Headline numbers for one filtered frame. Safe on an empty frame."""
    if len(df) == 0:
        return {"students": 0, "subjects": 0, "cohorts": 0, "records": 0,
                "mean_percentage": 0.0, "median_percentage": 0.0,
                "pass_rate": 0.0, "failing_records": 0}
    return {
        "students": int(df["student_id"].nunique()),
        "subjects": int(df["subject"].nunique()),
        "cohorts": int(df["cohort"].nunique()),
        "records": int(len(df)),
        "mean_percentage": round(float(df["percentage"].mean()), 1),
        "median_percentage": round(float(df["percentage"].median()), 1),
        "pass_rate": round(float((df["percentage"] >= PASS_MARK).mean() * 100), 1),
        "failing_records": int((df["percentage"] < PASS_MARK).sum()),
    }


def grade_for(percentage: float) -> str:
    """Letter grade for a percentage, using the bands in constants."""
    for label, minimum in GRADE_BANDS:
        if percentage >= minimum:
            return label
    return "F"


def grade_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Count and share per grade band. Every band appears, even at zero."""
    counts = df["percentage"].map(grade_for).value_counts() if len(df) else pd.Series(dtype=int)
    rows = []
    for label, minimum in GRADE_BANDS:
        count = int(counts.get(label, 0))
        rows.append({
            "grade": label,
            "minimum_percentage": minimum,
            "records": count,
            "share_percent": round(count / len(df) * 100, 1) if len(df) else 0.0,
        })
    return pd.DataFrame(rows)


def _group_summary(df: pd.DataFrame, column: str) -> pd.DataFrame:
    rows = []
    overall = float(df["percentage"].mean()) if len(df) else 0.0
    for name, group in df.groupby(column):
        rows.append({
            column: name,
            "records": int(len(group)),
            "students": int(group["student_id"].nunique()),
            "mean_percentage": round(float(group["percentage"].mean()), 1),
            "median_percentage": round(float(group["percentage"].median()), 1),
            "pass_rate": round(float((group["percentage"] >= PASS_MARK).mean() * 100), 1),
            "lowest": round(float(group["percentage"].min()), 1),
            "highest": round(float(group["percentage"].max()), 1),
            "difference_from_overall": round(float(group["percentage"].mean()) - overall, 1),
        })
    return pd.DataFrame(rows)


def subject_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per-subject results within the filtered scope, hardest first."""
    if len(df) == 0:
        return pd.DataFrame(columns=["subject", "records", "students", "mean_percentage",
                                     "median_percentage", "pass_rate", "lowest", "highest",
                                     "difference_from_overall"])
    return _group_summary(df, "subject").sort_values("mean_percentage").reset_index(drop=True)


def cohort_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per-cohort results within the filtered scope, sorted by cohort name.

    Both sides of every comparison come from the same filtered frame, so
    cohorts are always compared over the same subjects and terms.
    """
    if len(df) == 0:
        return pd.DataFrame(columns=["cohort", "records", "students", "mean_percentage",
                                     "median_percentage", "pass_rate", "lowest", "highest",
                                     "difference_from_overall"])
    summary = _group_summary(df, "cohort")
    summary["_order"] = summary["cohort"].map(_natural_key)
    return summary.sort_values("_order").drop(columns="_order").reset_index(drop=True)


def term_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Mean and pass rate per term, with change from the previous term."""
    if len(df) == 0:
        return pd.DataFrame(columns=["term", "records", "students", "mean_percentage",
                                     "pass_rate", "change_from_previous"])
    rows = []
    previous = None
    for term in sorted(df["term"].unique()):
        group = df[df["term"] == term]
        mean = round(float(group["percentage"].mean()), 1)
        rows.append({
            "term": term,
            "records": int(len(group)),
            "students": int(group["student_id"].nunique()),
            "mean_percentage": mean,
            "pass_rate": round(float((group["percentage"] >= PASS_MARK).mean() * 100), 1),
            "change_from_previous": None if previous is None else round(mean - previous, 1),
        })
        previous = mean
    return pd.DataFrame(rows)


def student_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per student in the filtered scope, lowest mean first."""
    rows = []
    for (sid, name, cohort), group in df.groupby(["student_id", "student_name", "cohort"]):
        by_subject = group.groupby("subject")["percentage"].mean()
        rows.append({
            "student_id": sid,
            "student_name": name,
            "cohort": cohort,
            "records": int(len(group)),
            "mean_percentage": round(float(group["percentage"].mean()), 1),
            "grade": grade_for(float(group["percentage"].mean())),
            "failing_records": int((group["percentage"] < PASS_MARK).sum()),
            "best_subject": str(by_subject.idxmax()),
            "weakest_subject": str(by_subject.idxmin()),
        })
    if not rows:
        return pd.DataFrame(columns=["student_id", "student_name", "cohort", "records",
                                     "mean_percentage", "grade", "failing_records",
                                     "best_subject", "weakest_subject"])
    return pd.DataFrame(rows).sort_values("mean_percentage").reset_index(drop=True)


def student_profile(df: pd.DataFrame, student_id: str) -> dict:
    """Full record for one student. Raises KeyError for an unknown id."""
    records = df[df["student_id"] == student_id].sort_values(["term", "subject"])
    if len(records) == 0:
        raise KeyError(f"No records found for student {student_id}")
    summary = student_summary(records).iloc[0].to_dict()
    return {"summary": summary, "records": records.reset_index(drop=True)}
