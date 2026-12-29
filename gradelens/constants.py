"""Shared constants for GradeLens."""

PASS_MARK = 40.0
# (label, minimum percentage), highest first.
GRADE_BANDS = [
    ("A+", 90.0),
    ("A", 80.0),
    ("B", 70.0),
    ("C", 60.0),
    ("D", 50.0),
    ("E", 40.0),
    ("F", 0.0),
]
REQUIRED_COLUMNS = ["student_id", "student_name", "cohort", "subject", "term", "score"]
OPTIONAL_COLUMNS = ["max_score", "city"]
