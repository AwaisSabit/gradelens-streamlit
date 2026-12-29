"""Downloadable reports built from the same filtered scope as the page."""
from __future__ import annotations

import pandas as pd


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def summary_markdown(kpis: dict, quality: dict, scope: str) -> str:
    """A short plain-text summary a teacher can paste into a report."""
    lines = [
        "# GradeLens summary",
        "",
        f"Scope: {scope}",
        "",
        f"- Students: {kpis['students']}",
        f"- Subjects: {kpis['subjects']}",
        f"- Result records: {kpis['records']}",
        f"- Overall mean: {kpis['mean_percentage']}%",
        f"- Median: {kpis['median_percentage']}%",
        f"- Pass rate: {kpis['pass_rate']}%",
        f"- Failing records: {kpis['failing_records']}",
        "",
        "## Data quality",
        "",
        f"- Rows received: {quality['total_rows']}",
        f"- Rows used: {quality['valid_rows']}",
        f"- Rows dropped: {quality['dropped_rows']} "
        f"(missing {quality['missing_value_rows']}, invalid score "
        f"{quality['invalid_score_rows']}, out of range {quality['out_of_range_rows']}, "
        f"bad max score {quality['invalid_max_score_rows']}, "
        f"duplicates {quality['duplicate_rows']})",
        "",
    ]
    return "\n".join(lines)
