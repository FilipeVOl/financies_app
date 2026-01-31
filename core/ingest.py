from __future__ import annotations

import io
from datetime import datetime
from typing import Iterable, List, Optional

import pandas as pd
from ofxparse import OfxParser

NORMALIZED_COLUMNS = [
    "date",
    "amount",
    "description",
    "type",
    "account",
    "category",
]


def _ensure_datetime(value) -> datetime:
    if isinstance(value, datetime):
        return value
    try:
        return pd.to_datetime(value)
    except Exception:
        return pd.NaT


def read_ofx(file_bytes: bytes, account_name: Optional[str] = None) -> pd.DataFrame:
    """Parse OFX bytes into a normalized DataFrame."""
    with io.BytesIO(file_bytes) as buffer:
        ofx = OfxParser.parse(buffer)
    rows = []
    for acct in ofx.accounts:
        acct_name = account_name or getattr(acct, "account_id", None) or "OFX"
        for tx in acct.statement.transactions:
            rows.append(
                {
                    "date": tx.date,
                    "amount": float(tx.amount),
                    "description": tx.memo or tx.payee,
                    "type": tx.type,
                    "account": acct_name,
                    "category": None,
                }
            )
    return pd.DataFrame(rows)


def read_tabular(
    file_bytes: bytes,
    file_type: str,
    account_name: Optional[str] = None,
) -> pd.DataFrame:
    """Read CSV or Excel into DataFrame."""
    if file_type.lower() == "csv":
        df = pd.read_csv(io.BytesIO(file_bytes))
    else:
        df = pd.read_excel(io.BytesIO(file_bytes))
    df = df.rename(columns=str.lower)
    column_map = {
        "transaction date": "date",
        "data": "date",
        "amount": "amount",
        "valor": "amount",
        "description": "description",
        "memo": "description",
        "type": "type",
        "account": "account",
    }
    for src, dst in column_map.items():
        if src in df.columns and dst not in df.columns:
            df[dst] = df[src]
    df["account"] = df.get("account", account_name)
    return df


def normalize_dataframe(df: pd.DataFrame, account_name: Optional[str] = None) -> pd.DataFrame:
    """Ensure required columns exist and types are normalized."""
    df = df.copy()
    for col in NORMALIZED_COLUMNS:
        if col not in df.columns:
            df[col] = None
    if account_name:
        df["account"] = df["account"].fillna(account_name)
    df["date"] = df["date"].apply(_ensure_datetime).dt.date
    numeric_amount = pd.to_numeric(df["amount"], errors="coerce")
    df["type"] = numeric_amount.apply(lambda x: "income" if x > 0 else "expense")
    df["amount"] = numeric_amount.abs()
    return df[NORMALIZED_COLUMNS].dropna(subset=["date", "amount"])


def to_records(file_bytes: bytes, file_type: str, account_name: Optional[str] = None) -> List[dict]:
    """High-level ingestion: parse, normalize, and return list of dicts."""
    file_type = file_type.lower()
    if file_type == "ofx":
        df = read_ofx(file_bytes, account_name=account_name)
    elif file_type in {"csv", "xlsx", "xls"}:
        df = read_tabular(file_bytes, file_type=file_type, account_name=account_name)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")
    normalized = normalize_dataframe(df, account_name=account_name)
    # Convert NaN to None for JSON-serializable dicts
    return normalized.where(pd.notnull(normalized), None).to_dict(orient="records")
