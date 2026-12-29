"""Transparent at-risk rules. Every flag names the rule that fired, so a
teacher can see exactly why a student is on the list."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .constants import PASS_MARK


@dataclass(frozen=True)
class AtRiskConfig:
    mean_threshold: float = 50.0        # overall mean below this flags
    pass_mark: float = PASS_MARK        # a subject below this is failing
    failing_subject_limit: int = 2      # this many failing subjects flags
    critical_mark: float = 30.0         # any single result below this flags
    drop_threshold: float = 15.0        # term-mean fall of this size flags


def _base_reasons(group: pd.DataFrame, config: AtRiskConfig) -> tuple[list[str], dict]:
    mean = float(group["percentage"].mean())
    failing_subjects = sorted(group.loc[group["percentage"] < config.pass_mark, "subject"].unique())
    lowest = float(group["percentage"].min())
    reasons = []
    if mean < config.mean_threshold:
        reasons.append(f"Mean {mean:.1f}% is below {config.mean_threshold:.0f}%")
    if len(failing_subjects) >= config.failing_subject_limit:
        reasons.append(
            f"Failing {len(failing_subjects)} subjects: " + ", ".join(failing_subjects))
    if lowest < config.critical_mark:
        reasons.append(f"Lowest result {lowest:.1f}% is below {config.critical_mark:.0f}%")
    facts = {"mean": mean, "failing_subjects": failing_subjects, "lowest": lowest}
    return reasons, facts


def _term_drop(group: pd.DataFrame) -> float | None:
    """Fall from the first term mean to the last, or None with one term."""
    means = group.groupby("term")["percentage"].mean().sort_index()
    if len(means) < 2:
        return None
    return round(float(means.iloc[0] - means.iloc[-1]), 1)


def flag_at_risk(df: pd.DataFrame, config: AtRiskConfig = AtRiskConfig()) -> pd.DataFrame:
    """Students in the filtered scope who trip at least one rule.

    The drop rule needs at least two terms in the current filter; with a
    single term selected it simply cannot fire, which the app states.
    """
    rows = []
    for (sid, name, cohort), group in df.groupby(["student_id", "student_name", "cohort"]):
        reasons, facts = _base_reasons(group, config)
        drop = _term_drop(group)
        if drop is not None and drop >= config.drop_threshold:
            reasons.append(f"Mean fell {drop:.1f} points from first to last term")
        if not reasons:
            continue
        severity = "High" if (
            facts["mean"] < config.pass_mark
            or len(facts["failing_subjects"]) >= 3
            or len(reasons) >= 3
        ) else "Medium"
        rows.append({
            "student_id": sid,
            "student_name": name,
            "cohort": cohort,
            "mean_percentage": round(facts["mean"], 1),
            "records": int(len(group)),
            "failing_subjects": len(facts["failing_subjects"]),
            "lowest_percentage": round(facts["lowest"], 1),
            "term_drop": drop,
            "severity": severity,
            "reasons": "; ".join(reasons),
        })
    columns = ["student_id", "student_name", "cohort", "mean_percentage", "records",
               "failing_subjects", "lowest_percentage", "term_drop", "severity", "reasons"]
    if not rows:
        return pd.DataFrame(columns=columns)
    out = pd.DataFrame(rows)
    out["_rank"] = (out["severity"] != "High").astype(int)
    return out.sort_values(["_rank", "mean_percentage"]).drop(columns="_rank").reset_index(drop=True)
