import pandas as pd
import pytest

from gradelens.loading import validate_dataframe

ROWS = [
    # student, name, cohort, subject, term, score
    ("STU-1", "Ahmed Khan", "Grade 10", "Mathematics", "Term 1", 80),
    ("STU-1", "Ahmed Khan", "Grade 10", "English", "Term 1", 90),
    ("STU-1", "Ahmed Khan", "Grade 10", "Mathematics", "Term 2", 70),
    ("STU-1", "Ahmed Khan", "Grade 10", "English", "Term 2", 100),
    ("STU-2", "Fatima Malik", "Grade 10", "Mathematics", "Term 1", 30),
    ("STU-2", "Fatima Malik", "Grade 10", "English", "Term 1", 50),
    ("STU-2", "Fatima Malik", "Grade 10", "Mathematics", "Term 2", 20),
    ("STU-2", "Fatima Malik", "Grade 10", "English", "Term 2", 40),
    ("STU-3", "Ali Raza", "Grade 9", "Mathematics", "Term 1", 60),
    ("STU-3", "Ali Raza", "Grade 9", "English", "Term 1", 60),
    ("STU-3", "Ali Raza", "Grade 9", "Mathematics", "Term 2", 60),
    ("STU-3", "Ali Raza", "Grade 9", "English", "Term 2", 60),
]


@pytest.fixture
def results():
    raw = pd.DataFrame(ROWS, columns=["student_id", "student_name", "cohort",
                                      "subject", "term", "score"])
    df, _ = validate_dataframe(raw)
    return df
