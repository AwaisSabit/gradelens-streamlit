import pandas as pd

from gradelens.analytics import apply_filters
from gradelens.loading import validate_dataframe
from gradelens.risk import AtRiskConfig, flag_at_risk
from gradelens.sample_data import generate_sample_data


def frame(rows):
    raw = pd.DataFrame(rows, columns=["student_id", "student_name", "cohort",
                                      "subject", "term", "score"])
    df, _ = validate_dataframe(raw)
    return df


def test_config_defaults_are_the_stated_rules():
    config = AtRiskConfig()
    assert config.mean_threshold == 50.0
    assert config.pass_mark == 40.0
    assert config.failing_subject_limit == 2
    assert config.critical_mark == 30.0
    assert config.drop_threshold == 15.0


def test_good_student_not_flagged(results):
    flagged = flag_at_risk(results)
    assert "STU-1" not in set(flagged["student_id"])
    assert "STU-3" not in set(flagged["student_id"])


def test_struggling_student_flagged_with_reasons(results):
    flagged = flag_at_risk(results).set_index("student_id")
    row = flagged.loc["STU-2"]
    assert row["mean_percentage"] == 35.0
    assert "below 50%" in row["reasons"]
    assert row["severity"] == "High"


def test_failing_subjects_counted_distinctly():
    df = frame([
        ("S1", "Test Student", "Grade 10", "Mathematics", "Term 1", 35),
        ("S1", "Test Student", "Grade 10", "Mathematics", "Term 2", 35),
        ("S1", "Test Student", "Grade 10", "English", "Term 1", 90),
        ("S1", "Test Student", "Grade 10", "English", "Term 2", 90),
    ])
    flagged = flag_at_risk(df)
    # One failing subject repeated is not two failing subjects, and the
    # mean and lowest mark trip no other rule.
    assert len(flagged) == 0


def test_two_failing_subjects_flag():
    df = frame([
        ("S1", "Test Student", "Grade 10", "Mathematics", "Term 1", 35),
        ("S1", "Test Student", "Grade 10", "English", "Term 1", 38),
        ("S1", "Test Student", "Grade 10", "Urdu", "Term 1", 95),
    ])
    flagged = flag_at_risk(df)
    assert len(flagged) == 1
    assert "Failing 2 subjects" in flagged.iloc[0]["reasons"]


def test_critical_mark_flags_on_its_own():
    df = frame([
        ("S1", "Test Student", "Grade 10", "Mathematics", "Term 1", 25),
        ("S1", "Test Student", "Grade 10", "English", "Term 1", 95),
        ("S1", "Test Student", "Grade 10", "Urdu", "Term 1", 95),
    ])
    flagged = flag_at_risk(df)
    assert len(flagged) == 1
    assert "Lowest result" in flagged.iloc[0]["reasons"]
    assert flagged.iloc[0]["severity"] == "Medium"


def test_sharp_drop_flags():
    df = frame([
        ("S1", "Test Student", "Grade 10", "Mathematics", "Term 1", 90),
        ("S1", "Test Student", "Grade 10", "English", "Term 1", 90),
        ("S1", "Test Student", "Grade 10", "Mathematics", "Term 2", 60),
        ("S1", "Test Student", "Grade 10", "English", "Term 2", 60),
    ])
    flagged = flag_at_risk(df)
    assert len(flagged) == 1
    assert flagged.iloc[0]["term_drop"] == 30.0
    assert "fell 30.0 points" in flagged.iloc[0]["reasons"]


def test_drop_rule_needs_two_terms():
    df = frame([
        ("S1", "Test Student", "Grade 10", "Mathematics", "Term 1", 90),
        ("S1", "Test Student", "Grade 10", "Mathematics", "Term 2", 60),
    ])
    one_term = apply_filters(df, terms=["Term 2"])
    assert len(flag_at_risk(one_term)) == 0


def test_custom_threshold_changes_flags(results):
    strict = AtRiskConfig(mean_threshold=90.0)
    flagged = flag_at_risk(results, strict)
    assert "STU-1" in set(flagged["student_id"])


def test_high_severity_sorted_first():
    df = frame([
        ("S1", "Medium Case", "Grade 10", "Mathematics", "Term 1", 25),
        ("S1", "Medium Case", "Grade 10", "English", "Term 1", 95),
        ("S2", "High Case", "Grade 10", "Mathematics", "Term 1", 20),
        ("S2", "High Case", "Grade 10", "English", "Term 1", 25),
    ])
    flagged = flag_at_risk(df)
    assert flagged.iloc[0]["student_id"] == "S2"
    assert flagged.iloc[0]["severity"] == "High"


def test_empty_frame_gives_empty_report(results):
    flagged = flag_at_risk(results.iloc[0:0])
    assert len(flagged) == 0
    assert "reasons" in flagged.columns


def test_sample_data_has_at_risk_students():
    df, _ = validate_dataframe(generate_sample_data())
    flagged = flag_at_risk(df)
    assert len(flagged) == 34
    assert (flagged["severity"] == "High").sum() >= 1
    assert flagged["reasons"].str.len().min() > 0
