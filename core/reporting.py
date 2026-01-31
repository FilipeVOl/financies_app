from __future__ import annotations

import pandas as pd


def _ensure_datetime(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"])
    return out


def monthly_by_category(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df = _ensure_datetime(df)
    df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
    grouped = (
        df.groupby(["month", "category"], as_index=False)["amount"]
        .sum()
        .sort_values(["month", "category"])
    )
    return grouped


def totals_by_category(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    grouped = df.groupby("category", as_index=False)["amount"].sum().sort_values(
        "amount", ascending=False
    )
    return grouped
