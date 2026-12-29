# GradeLens

Exam-results analytics for schools and colleges, built with Streamlit.
Upload a results CSV — or explore the seeded sample data — then compare
cohorts and subjects, follow trends across terms, and see exactly which
students are at risk and why.

Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Then open the local address Streamlit prints (usually
`http://localhost:8501`). The sample data loads by default: 160 invented
students across Grade 9 to Grade 12, six subjects and three terms,
generated from a fixed seed so every run shows the same numbers.

## CSV format

One row per student, subject and term:

| Column | Required | Notes |
|---|---|---|
| `student_id` | yes | Any stable id, e.g. `STU-001` |
| `student_name` | yes | |
| `cohort` | yes | Class or year group, e.g. `Grade 10` |
| `subject` | yes | |
| `term` | yes | e.g. `Term 1` |
| `score` | yes | Numeric, 0 to `max_score` |
| `max_score` | no | Defaults to 100 |
| `city` | no | Defaults to `Unknown` |

A small example is in `data/example_results.csv`. Column names are
matched case-insensitively and spaces are treated as underscores.

Rows that cannot be used are never dropped silently: the Data quality
tab counts missing values, non-numeric scores, scores outside
0 to `max_score`, bad `max_score` values and duplicate
student/subject/term rows separately. A file missing a required column
is rejected with a message naming the missing column.

## What it shows

- **Headline** — students, subjects, overall mean and pass rate, all from
  the same filtered scope (cohort, subject and term filters in the
  sidebar). Charts and comparisons use that exact scope too, so both
  sides of a comparison always cover the same subjects and terms.
- **Overview** — grade distribution (A+ from 90% down to F below 40%;
  pass mark 40%) and the lowest student means.
- **Subjects / Cohorts** — mean, median, pass rate, range and difference
  from the overall mean for the filtered scope.
- **Trends** — mean and pass rate per term, overall and by cohort.
- **At-risk** — students tripping transparent rules: mean below 50%,
  failing two or more subjects (below 40%), any result below 30%, or a
  mean fall of 15+ points from the first to the last selected term.
  Every flag names the rule that fired, and the list downloads as CSV.
  The drop rule needs at least two terms selected.
- **Student lookup** — one student's mean, grade, best and weakest
  subject, and full record in the current scope.
- **Data quality** — row counts by drop reason, plus subject-summary CSV
  and Markdown summary downloads for the current scope.

## Project layout

- `app.py` — Streamlit page only; all calculations live in the package.
- `gradelens/sample_data.py` — seeded sample students and scores.
- `gradelens/loading.py` — CSV parsing, schema checks, data-quality counts.
- `gradelens/analytics.py` — filters, KPIs, distributions, comparisons, trends.
- `gradelens/risk.py` — at-risk rules and severity.
- `gradelens/charts.py` — chart-ready frames.
- `gradelens/report.py` — CSV and Markdown report builders.
- `tests/` — pytest suite for the logic modules.

## Tests

```bash
pip install pytest
python -m pytest -q
```

## Honest limits

- The sample data is invented and seeded; it proves the app works, not
  anything about real students.
- At-risk flags are simple stated rules, not a prediction model. They
  are a prompt for a teacher to look closer, nothing more.
- One row per student, subject and term is assumed; duplicates keep the
  first row and are counted in Data quality.
- Term order is alphabetical (`Term 1`, `Term 2`, `Term 3`), so name
  terms so they sort in the order they happened.
- No accounts, database or saved uploads: closing the app discards the
  uploaded file.
