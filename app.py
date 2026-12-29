"""GradeLens - exam-results analytics for schools and colleges."""
import streamlit as st

from gradelens.analytics import (
    apply_filters, cohort_summary, grade_distribution, headline_kpis,
    student_profile, student_summary, subject_summary, term_trend,
)
from gradelens.charts import (
    cohort_chart_data, distribution_chart_data, overall_trend_data,
    subject_chart_data, trend_chart_data,
)
from gradelens.loading import SchemaError, load_csv_bytes, validate_dataframe
from gradelens.report import dataframe_to_csv_bytes, summary_markdown
from gradelens.risk import AtRiskConfig, flag_at_risk
from gradelens.sample_data import generate_sample_data

st.set_page_config(page_title="GradeLens", page_icon="🎓", layout="wide")


@st.cache_data
def sample_results():
    """Seeded sample data, validated through the same path as uploads."""
    return validate_dataframe(generate_sample_data())


def load_source():
    """Sidebar choice between the sample data and an uploaded CSV."""
    st.sidebar.header("Data")
    choice = st.sidebar.radio("Source", ["Sample data", "Upload CSV"])
    if choice == "Sample data":
        df, quality = sample_results()
        return df, quality, "Sample data (160 invented students, seeded)"
    uploaded = st.sidebar.file_uploader("Results CSV", type=["csv"])
    st.sidebar.caption(
        "Required columns: student_id, student_name, cohort, subject, term, score. "
        "Optional: max_score (default 100), city."
    )
    if uploaded is None:
        st.info("Upload a CSV in the sidebar, or switch back to the sample data.")
        st.stop()
    try:
        df, quality = load_csv_bytes(uploaded.getvalue())
    except SchemaError as exc:
        st.error(str(exc))
        st.stop()
    return df, quality, f"Uploaded file: {uploaded.name}"


def sidebar_filters(df):
    """Cohort, subject and term filters. Everything below uses this scope."""
    st.sidebar.header("Filters")
    cohorts = st.sidebar.multiselect(
        "Cohorts", sorted(df["cohort"].unique()), default=sorted(df["cohort"].unique()))
    subjects = st.sidebar.multiselect(
        "Subjects", sorted(df["subject"].unique()), default=sorted(df["subject"].unique()))
    terms = st.sidebar.multiselect(
        "Terms", sorted(df["term"].unique()), default=sorted(df["term"].unique()))
    filtered = apply_filters(df, cohorts, subjects, terms)
    scope = (
        f"{len(cohorts)} cohort(s), {len(subjects)} subject(s), {len(terms)} term(s) "
        f"· {len(filtered)} records"
    )
    return filtered, scope


def render_headline(filtered, scope) -> None:
    """Headline numbers, all from the same filtered scope."""
    kpis = headline_kpis(filtered)
    st.caption(f"Showing: {scope}. Headline, charts and comparisons all use this scope.")
    if kpis["records"] == 0:
        st.warning("No records match the current filters. Widen a filter in the sidebar.")
        st.stop()
    cols = st.columns(4)
    cols[0].metric("Students", kpis["students"])
    cols[1].metric("Subjects", kpis["subjects"])
    cols[2].metric("Overall mean", f"{kpis['mean_percentage']}%")
    cols[3].metric("Pass rate", f"{kpis['pass_rate']}%")
    st.caption(
        f"Median {kpis['median_percentage']}% · {kpis['records']} result records · "
        f"{kpis['failing_records']} failing records (below 40%)"
    )
    return kpis


def render_overview(filtered) -> None:
    st.subheader("Grade distribution")
    st.bar_chart(distribution_chart_data(filtered))
    st.dataframe(grade_distribution(filtered), use_container_width=True, hide_index=True)
    st.subheader("Lowest student means in this scope")
    st.dataframe(student_summary(filtered).head(10), use_container_width=True, hide_index=True)


def render_subjects(filtered) -> None:
    st.subheader("Subject comparison (same cohorts and terms for every subject)")
    st.bar_chart(subject_chart_data(filtered))
    st.dataframe(subject_summary(filtered), use_container_width=True, hide_index=True)
    st.caption("difference_from_overall compares each subject with the overall mean "
               "of this exact filtered scope.")


def render_cohorts(filtered) -> None:
    st.subheader("Cohort comparison (same subjects and terms for every cohort)")
    st.bar_chart(cohort_chart_data(filtered))
    st.dataframe(cohort_summary(filtered), use_container_width=True, hide_index=True)


def render_trends(filtered) -> None:
    st.subheader("Trend across terms")
    if filtered["term"].nunique() < 2:
        st.info("Select at least two terms in the sidebar to see a trend.")
        return
    st.line_chart(overall_trend_data(filtered))
    st.dataframe(term_trend(filtered), use_container_width=True, hide_index=True)
    st.subheader("Mean percentage by cohort and term")
    st.line_chart(trend_chart_data(filtered))


def render_at_risk(filtered) -> None:
    st.subheader("At-risk students")
    config = AtRiskConfig()
    st.caption(
        f"Rules: mean below {config.mean_threshold:.0f}%, failing "
        f"{config.failing_subject_limit}+ subjects (below {config.pass_mark:.0f}%), "
        f"any result below {config.critical_mark:.0f}%, or a mean fall of "
        f"{config.drop_threshold:.0f}+ points from first to last selected term. "
        "The drop rule needs at least two terms selected."
    )
    at_risk = flag_at_risk(filtered, config)
    st.metric("Students flagged", len(at_risk))
    if len(at_risk) == 0:
        st.success("No student trips an at-risk rule in this scope.")
        return
    st.dataframe(at_risk, use_container_width=True, hide_index=True)
    st.download_button(
        "Download at-risk report (CSV)",
        dataframe_to_csv_bytes(at_risk),
        file_name="gradelens-at-risk.csv",
        mime="text/csv",
    )


def render_student_lookup(filtered) -> None:
    st.subheader("Student lookup")
    students = (
        filtered[["student_id", "student_name", "cohort"]]
        .drop_duplicates()
        .sort_values(["student_name", "student_id"])
    )
    labels = {
        f"{row.student_name} ({row.student_id}, {row.cohort})": row.student_id
        for row in students.itertuples()
    }
    chosen = st.selectbox("Student", list(labels))
    profile = student_profile(filtered, labels[chosen])
    summary = profile["summary"]
    cols = st.columns(4)
    cols[0].metric("Mean", f"{summary['mean_percentage']}%")
    cols[1].metric("Grade", summary["grade"])
    cols[2].metric("Failing records", summary["failing_records"])
    cols[3].metric("Records", summary["records"])
    st.caption(f"Best subject: {summary['best_subject']} · "
               f"Weakest subject: {summary['weakest_subject']}")
    st.dataframe(
        profile["records"][["term", "subject", "score", "max_score", "percentage"]],
        use_container_width=True, hide_index=True,
    )


def render_data_quality(filtered, quality, kpis, scope) -> None:
    st.subheader("Data quality")
    st.caption("Rows are never dropped silently. Every dropped row is counted by reason.")
    cols = st.columns(3)
    cols[0].metric("Rows received", quality["total_rows"])
    cols[1].metric("Rows used", quality["valid_rows"])
    cols[2].metric("Rows dropped", quality["dropped_rows"])
    st.dataframe(
        [
            {"reason": "Missing values", "rows": quality["missing_value_rows"]},
            {"reason": "Non-numeric score", "rows": quality["invalid_score_rows"]},
            {"reason": "Score outside 0 to max_score", "rows": quality["out_of_range_rows"]},
            {"reason": "Missing or non-positive max_score", "rows": quality["invalid_max_score_rows"]},
            {"reason": "Duplicate student, subject and term", "rows": quality["duplicate_rows"]},
        ],
        use_container_width=True, hide_index=True,
    )
    st.subheader("Downloads for this scope")
    st.download_button(
        "Subject summary (CSV)",
        dataframe_to_csv_bytes(subject_summary(filtered)),
        file_name="gradelens-subject-summary.csv",
        mime="text/csv",
    )
    st.download_button(
        "Summary report (Markdown)",
        summary_markdown(kpis, quality, scope).encode("utf-8"),
        file_name="gradelens-summary.md",
        mime="text/markdown",
    )


def main() -> None:
    st.title("🎓 GradeLens")
    st.caption("Exam-results analytics: cohorts, subjects, trends and at-risk students.")
    df, quality, source = load_source()
    st.caption(f"Source: {source} · {quality['valid_rows']} usable records")
    filtered, scope = sidebar_filters(df)
    kpis = render_headline(filtered, scope)
    tabs = st.tabs(["Overview", "Subjects", "Cohorts", "Trends", "At-risk", "Student lookup", "Data quality"])
    with tabs[0]:
        render_overview(filtered)
    with tabs[1]:
        render_subjects(filtered)
    with tabs[2]:
        render_cohorts(filtered)
    with tabs[3]:
        render_trends(filtered)
    with tabs[4]:
        render_at_risk(filtered)
    with tabs[5]:
        render_student_lookup(filtered)
    with tabs[6]:
        render_data_quality(filtered, quality, kpis, scope)


if __name__ == "__main__":
    main()
