import pandas as pd
import pytest

from gradelens.analytics import (
    apply_filters, cohort_summary, grade_distribution, grade_for, headline_kpis,
    student_profile, student_summary, subject_summary, term_trend,
)
from gradelens.charts import (
    cohort_chart_data, distribution_chart_data, overall_trend_data,
    subject_chart_data, trend_chart_data,
)
from gradelens.report import dataframe_to_csv_bytes, summary_markdown


@pytest.mark.parametrize("percentage,grade", [
    (100, "A+"), (90, "A+"), (89.9, "A"), (80, "A"), (70, "B"),
    (60, "C"), (50, "D"), (40, "E"), (39.9, "F"), (0, "F"),
])
def test_grade_bands(percentage, grade):
    assert grade_for(percentage) == grade


def test_headline_kpis_exact(results):
    kpis = headline_kpis(results)
    assert kpis["students"] == 3
    assert kpis["subjects"] == 2
    assert kpis["cohorts"] == 2
    assert kpis["records"] == 12
    assert kpis["mean_percentage"] == 60.0
    assert kpis["pass_rate"] == 83.3
    assert kpis["failing_records"] == 2


def test_headline_kpis_empty_frame(results):
    kpis = headline_kpis(results.iloc[0:0])
    assert kpis["records"] == 0
    assert kpis["mean_percentage"] == 0.0


def test_filter_by_cohort(results):
    filtered = apply_filters(results, cohorts=["Grade 9"])
    assert len(filtered) == 4
    assert set(filtered["student_id"]) == {"STU-3"}


def test_filter_by_subject_and_term(results):
    filtered = apply_filters(results, subjects=["English"], terms=["Term 2"])
    assert len(filtered) == 3
    assert headline_kpis(filtered)["mean_percentage"] == 66.7


def test_empty_filter_means_all(results):
    assert len(apply_filters(results, cohorts=[], subjects=None, terms=[])) == len(results)


def test_grade_distribution_all_bands_and_shares(results):
    dist = grade_distribution(results)
    assert list(dist["grade"]) == ["A+", "A", "B", "C", "D", "E", "F"]
    assert dist["records"].sum() == len(results)
    assert dist.loc[dist["grade"] == "F", "records"].iloc[0] == 2
    assert abs(dist["share_percent"].sum() - 100) < 0.5


def test_subject_summary_hardest_first(results):
    summary = subject_summary(results)
    assert summary.iloc[0]["subject"] == "Mathematics"
    maths = summary.set_index("subject").loc["Mathematics"]
    assert maths["mean_percentage"] == 53.3
    assert maths["difference_from_overall"] == -6.7
    assert maths["pass_rate"] == 66.7


def test_cohort_summary_grade_order(results):
    summary = cohort_summary(results)
    assert list(summary["cohort"]) == ["Grade 9", "Grade 10"]


def test_cohort_summary_same_scope_numbers(results):
    summary = cohort_summary(results).set_index("cohort")
    assert summary.loc["Grade 9", "mean_percentage"] == 60.0
    assert summary.loc["Grade 10", "students"] == 2
    assert summary.loc["Grade 10", "records"] == 8


def test_term_trend_change(results):
    trend = term_trend(results)
    assert list(trend["term"]) == ["Term 1", "Term 2"]
    assert trend.iloc[0]["mean_percentage"] == 61.7
    assert pd.isna(trend.iloc[0]["change_from_previous"])
    assert trend.iloc[1]["change_from_previous"] == -3.4


def test_term_trend_single_term(results):
    trend = term_trend(apply_filters(results, terms=["Term 1"]))
    assert len(trend) == 1


def test_student_summary_order_and_subjects(results):
    summary = student_summary(results)
    assert summary.iloc[0]["student_id"] == "STU-2"
    top = summary.set_index("student_id").loc["STU-1"]
    assert top["mean_percentage"] == 85.0
    assert top["grade"] == "A"
    assert top["best_subject"] == "English"
    assert top["weakest_subject"] == "Mathematics"


def test_student_profile(results):
    profile = student_profile(results, "STU-2")
    assert profile["summary"]["failing_records"] == 2
    assert len(profile["records"]) == 4


def test_student_profile_unknown_id(results):
    with pytest.raises(KeyError):
        student_profile(results, "STU-999")


def test_chart_data_shapes(results):
    assert list(distribution_chart_data(results).index)[:2] == ["A+", "A"]
    assert set(subject_chart_data(results).index) == {"Mathematics", "English"}
    assert list(cohort_chart_data(results).index) == ["Grade 9", "Grade 10"]
    assert list(overall_trend_data(results).index) == ["Term 1", "Term 2"]


def test_trend_chart_data_pivot(results):
    pivot = trend_chart_data(results)
    assert pivot.loc["Term 1", "Grade 9"] == 60.0
    assert list(pivot.columns) == ["Grade 9", "Grade 10"]


def test_trend_chart_data_empty(results):
    assert trend_chart_data(results.iloc[0:0]).empty


def test_csv_bytes_round_trip(results):
    text = dataframe_to_csv_bytes(subject_summary(results)).decode("utf-8")
    assert text.splitlines()[0].startswith("subject,records,students")
    assert "Mathematics" in text


def test_summary_markdown_contents(results):
    quality = {"total_rows": 12, "valid_rows": 12, "dropped_rows": 0,
               "missing_value_rows": 0, "invalid_score_rows": 0, "out_of_range_rows": 0,
               "invalid_max_score_rows": 0, "duplicate_rows": 0}
    text = summary_markdown(headline_kpis(results), quality, "all cohorts")
    assert "Scope: all cohorts" in text
    assert "Students: 3" in text
    assert "Rows dropped: 0" in text
