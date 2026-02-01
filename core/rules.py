from __future__ import annotations

import re
from typing import Iterable, List, Optional

import pandas as pd

from core.db import Rule


def _matches(text: str, rule: Rule) -> bool:
    if not text:
        return False
    try:
        return re.search(rule.pattern, text, flags=re.IGNORECASE) is not None
    except re.error:
        # Fallback to simple contains if pattern is not a valid regex
        return rule.pattern.lower() in text.lower()


def apply_rules(df: pd.DataFrame, rules: Iterable[Rule]) -> pd.DataFrame:
    """Apply rules to a DataFrame, returning a copy with category filled."""
    out = df.copy()
    sorted_rules = sorted(rules, key=lambda r: (-getattr(r, "priority", 0), r.id))
    for idx, row in out.iterrows():
        row_type = str(row.get("type") or "").lower()
        if row_type == "income":
            out.at[idx, "category"] = "Income"
            continue
        text = str(row.get("description") or "")
        for rule in sorted_rules:
            if _matches(text, rule):
                out.at[idx, "category"] = rule.category
                break
        if pd.isna(out.at[idx, "category"]):
            out.at[idx, "category"] = "Expenses"
    return out


def preview_rule(text: str, rules: Iterable[Rule]) -> Optional[str]:
    """Return the first matching category for a text."""
    for rule in sorted(rules, key=lambda r: (-getattr(r, "priority", 0), r.id)):
        if _matches(text, rule):
            return rule.category
    return None
