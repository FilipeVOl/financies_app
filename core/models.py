from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, validator


class TransactionIn(BaseModel):
    date: date
    amount: float
    description: Optional[str] = None
    type: Optional[str] = None
    category: Optional[str] = None
    account: Optional[str] = None

    @validator("amount")
    def normalize_amount(cls, v: float) -> float:
        return float(v)


class RuleIn(BaseModel):
    pattern: str = Field(..., description="Keyword or regex pattern")
    category: str
    priority: int = 0
