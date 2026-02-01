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
    grouped["month"] = grouped["month"].dt.strftime("%Y-%m")
    return grouped


def monthly_income_expense(df: pd.DataFrame) -> pd.DataFrame:
    """Return monthly totals split by type (income vs expense)."""
    if df.empty or "type" not in df.columns:
        return pd.DataFrame(columns=["month", "type", "amount"])
    df = _ensure_datetime(df)
    df["month"] = df["date"].dt.to_period("M").dt.strftime("%Y-%m")
    grouped = (
        df.groupby(["month", "type"], as_index=False)["amount"]
        .sum()
        .sort_values(["month", "type"])
    )
    return grouped


def expense_category_totals(df: pd.DataFrame) -> pd.DataFrame:
    """Totals by category for expenses only."""
    if df.empty:
        return df
    expenses = df[df.get("type") != "income"]
    if expenses.empty:
        return expenses
    grouped = (
        expenses.groupby("category", as_index=False)["amount"]
        .sum()
        .sort_values("amount", ascending=False)
    )
    return grouped


def totals_by_category(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    grouped = df.groupby("category", as_index=False)["amount"].sum().sort_values(
        "amount", ascending=False
    )
    return grouped
