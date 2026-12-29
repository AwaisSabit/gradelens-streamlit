"""Deterministic sample exam results.

The sample is invented data for trying the app. It is generated from a
fixed seed so every run shows exactly the same students and scores.
"""
from __future__ import annotations

import random

import pandas as pd

FIRST_NAMES = [
    "Ahmed", "Fatima", "Ali", "Ayesha", "Hassan", "Maryam", "Usman", "Zainab",
    "Bilal", "Hira", "Hamza", "Noor", "Omar", "Iqra", "Yusuf", "Amna",
    "Ibrahim", "Mahnoor", "Talha", "Sana", "Arham", "Laiba", "Shahzaib", "Anaya",
    "Danish", "Rania", "Fahad", "Mehwish", "Adil", "Kiran", "Waqas", "Nimra",
    "Saad", "Hafsa", "Junaid", "Areeba", "Kamran", "Shiza", "Nabeel", "Emaan",
]
LAST_NAMES = [
    "Khan", "Ahmed", "Malik", "Hussain", "Raza", "Iqbal", "Shahid", "Aslam",
    "Chaudhry", "Akhtar", "Mehmood", "Siddiqui", "Farooq", "Aziz", "Qureshi", "Butt",
]
CITIES = ["Lahore", "Karachi", "Islamabad", "Faisalabad", "Multan", "Rawalpindi", "Peshawar", "Quetta"]
COHORTS = ["Grade 9", "Grade 10", "Grade 11", "Grade 12"]
SUBJECTS = ["Mathematics", "English", "Urdu", "Physics", "Chemistry", "Computer Science"]
TERMS = ["Term 1", "Term 2", "Term 3"]
SUBJECT_DIFFICULTY = {
    "Mathematics": -6.0, "English": 2.0, "Urdu": 5.0,
    "Physics": -4.0, "Chemistry": -2.0, "Computer Science": 4.0,
}
COHORT_OFFSET = {"Grade 9": -2.0, "Grade 10": 0.0, "Grade 11": 2.0, "Grade 12": 4.0}


def student_roster(students_per_cohort: int = 40, seed: int = 42) -> list[dict]:
    """Build the sample student list, evenly split across cohorts."""
    if students_per_cohort <= 0:
        raise ValueError("students_per_cohort must be positive")
    rng = random.Random(seed)
    combos = [(f, l) for f in FIRST_NAMES for l in LAST_NAMES]
    rng.shuffle(combos)
    roster = []
    number = 1
    for cohort in COHORTS:
        for _ in range(students_per_cohort):
            first, last = combos[number - 1]
            roster.append({
                "student_id": f"STU-{number:03d}",
                "student_name": f"{first} {last}",
                "cohort": cohort,
                "city": CITIES[(number - 1) % len(CITIES)],
                # A few students struggle overall so the at-risk view has
                # real cases to show; most sit around a normal spread.
                "ability": rng.gauss(66, 13) if number % 13 else rng.gauss(38, 7),
                "declining": number % 17 == 0,
            })
            number += 1
    return roster
