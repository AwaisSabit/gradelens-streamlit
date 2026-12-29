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
