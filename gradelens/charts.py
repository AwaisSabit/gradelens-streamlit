"""Chart-ready frames. Kept separate so the shapes can be tested
without rendering anything in Streamlit."""
from __future__ import annotations

import pandas as pd

from .analytics import _natural_key, cohort_summary, grade_distribution, subject_summary, term_trend


def distribution_chart_data(df: pd.DataFrame) -> pd.DataFrame:
    return grade_distribution(df).set_index("grade")[["records"]]


def subject_chart_data(df: pd.DataFrame) -> pd.DataFrame:
    return subject_summary(df).set_index("subject")[["mean_percentage", "pass_rate"]]


def cohort_chart_data(df: pd.DataFrame) -> pd.DataFrame:
    return cohort_summary(df).set_index("cohort")[["mean_percentage", "pass_rate"]]


def trend_chart_data(df: pd.DataFrame) -> pd.DataFrame:
    """Mean percentage per term, one column per cohort."""
    if len(df) == 0:
        return pd.DataFrame()
    pivot = df.pivot_table(index="term", columns="cohort", values="percentage", aggfunc="mean")
    pivot = pivot.reindex(columns=sorted(pivot.columns, key=_natural_key))
    return pivot.sort_index().round(1)


def overall_trend_data(df: pd.DataFrame) -> pd.DataFrame:
    return term_trend(df).set_index("term")[["mean_percentage", "pass_rate"]]
