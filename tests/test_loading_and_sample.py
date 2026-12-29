import pandas as pd
import pytest

from gradelens.loading import SchemaError, load_csv_bytes, load_csv_text, validate_dataframe
from gradelens.sample_data import COHORTS, SUBJECTS, TERMS, generate_sample_data, student_roster

HEADER = "student_id,student_name,cohort,subject,term,score\n"
GOOD = HEADER + "STU-1,Ahmed Khan,Grade 10,Mathematics,Term 1,72\n"


def test_sample_shape_and_coverage():
    df = generate_sample_data()
    assert len(df) == 160 * len(SUBJECTS) * len(TERMS)
    assert df["student_id"].nunique() == 160
    assert sorted(df["cohort"].unique()) == sorted(COHORTS)


def test_sample_is_deterministic():
    pd.testing.assert_frame_equal(generate_sample_data(), generate_sample_data())


def test_sample_scores_in_range():
    df = generate_sample_data()
    assert df["score"].between(0, 100).all()
    assert (df["max_score"] == 100).all()


def test_sample_every_student_every_subject_term():
    df = generate_sample_data()
    counts = df.groupby("student_id").size()
    assert (counts == len(SUBJECTS) * len(TERMS)).all()


def test_roster_split_evenly_across_cohorts():
    roster = student_roster(10)
    assert len(roster) == 40
    assert [r["cohort"] for r in roster].count("Grade 9") == 10


def test_roster_names_unique():
    roster = student_roster()
    assert len({r["student_name"] for r in roster}) == len(roster)


def test_roster_rejects_non_positive_size():
    with pytest.raises(ValueError):
        student_roster(0)


def test_sample_passes_validation_cleanly():
    df, quality = validate_dataframe(generate_sample_data())
    assert quality["valid_rows"] == quality["total_rows"] == len(df)
    assert quality["dropped_rows"] == 0


def test_load_good_csv_defaults():
    df, quality = load_csv_text(GOOD)
    assert quality["valid_rows"] == 1
    assert df.iloc[0]["percentage"] == 72.0
    assert df.iloc[0]["max_score"] == 100
    assert df.iloc[0]["city"] == "Unknown"


def test_percentage_uses_max_score():
    text = ("student_id,student_name,cohort,subject,term,score,max_score\n"
            "STU-1,Ahmed Khan,Grade 10,Mathematics,Term 1,36,50\n")
    df, _ = load_csv_text(text)
    assert df.iloc[0]["percentage"] == 72.0


def test_missing_column_names_the_column():
    with pytest.raises(SchemaError, match="score"):
        load_csv_text("student_id,student_name,cohort,subject,term\nSTU-1,A,Grade 10,Maths,Term 1\n")


def test_empty_file_rejected():
    with pytest.raises(SchemaError, match="empty"):
        load_csv_bytes(b"")


def test_header_only_rejected():
    with pytest.raises(SchemaError, match="no data rows"):
        load_csv_text(HEADER)


def test_column_names_case_and_space_tolerant():
    text = ("Student ID,Student Name,Cohort,Subject,Term,Score\n"
            "STU-1,Ahmed Khan,Grade 10,Mathematics,Term 1,72\n")
    df, _ = load_csv_text(text)
    assert df.iloc[0]["student_id"] == "STU-1"


def test_blank_score_counted_as_missing():
    df, quality = load_csv_text(GOOD + "STU-2,Fatima Malik,Grade 10,English,Term 1,\n")
    assert quality["missing_value_rows"] == 1
    assert quality["valid_rows"] == 1
    assert len(df) == 1


def test_blank_name_counted_as_missing():
    _, quality = load_csv_text(GOOD + "STU-2,,Grade 10,English,Term 1,50\n")
    assert quality["missing_value_rows"] == 1


def test_non_numeric_score_counted():
    _, quality = load_csv_text(GOOD + "STU-2,Fatima Malik,Grade 10,English,Term 1,absent\n")
    assert quality["invalid_score_rows"] == 1
    assert quality["valid_rows"] == 1


@pytest.mark.parametrize("score", ["101", "-5"])
def test_out_of_range_score_counted(score):
    _, quality = load_csv_text(GOOD + f"STU-2,Fatima Malik,Grade 10,English,Term 1,{score}\n")
    assert quality["out_of_range_rows"] == 1


def test_bad_max_score_counted():
    text = ("student_id,student_name,cohort,subject,term,score,max_score\n"
            "STU-1,Ahmed Khan,Grade 10,Mathematics,Term 1,72,100\n"
            "STU-2,Fatima Malik,Grade 10,English,Term 1,50,0\n")
    _, quality = load_csv_text(text)
    assert quality["invalid_max_score_rows"] == 1
    assert quality["valid_rows"] == 1


def test_duplicate_rows_counted_and_first_kept():
    df, quality = load_csv_text(GOOD + "STU-1,Ahmed Khan,Grade 10,Mathematics,Term 1,99\n")
    assert quality["duplicate_rows"] == 1
    assert df.iloc[0]["score"] == 72


def test_quality_counts_add_up():
    text = GOOD + (
        "STU-2,,Grade 10,English,Term 1,50\n"
        "STU-3,Ali Raza,Grade 9,English,Term 1,absent\n"
        "STU-4,Sana Hussain,Grade 9,English,Term 1,140\n"
        "STU-1,Ahmed Khan,Grade 10,Mathematics,Term 1,72\n"
    )
    _, quality = load_csv_text(text)
    assert quality["total_rows"] == 5
    assert quality["valid_rows"] == 1
    assert quality["dropped_rows"] == 4


def test_all_rows_invalid_raises():
    with pytest.raises(SchemaError, match="No usable rows"):
        load_csv_text(HEADER + "STU-1,Ahmed Khan,Grade 10,Mathematics,Term 1,999\n")


def test_whitespace_trimmed():
    df, _ = load_csv_text(HEADER + " STU-1 , Ahmed Khan , Grade 10 , Mathematics , Term 1 ,72\n")
    assert df.iloc[0]["student_name"] == "Ahmed Khan"
    assert df.iloc[0]["cohort"] == "Grade 10"


def test_example_csv_loads():
    with open("data/example_results.csv", "rb") as handle:
        df, quality = load_csv_bytes(handle.read())
    assert quality["valid_rows"] == 12
    assert df["student_id"].nunique() == 3
