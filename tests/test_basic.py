import pandas as pd

from core import ingest
from core.rules import apply_rules
from core.reporting import monthly_by_category, totals_by_category


class DummyRule:
    def __init__(self, pattern, category, priority=0, id=1):
        self.pattern = pattern
        self.category = category
        self.priority = priority
        self.id = id


def test_ingest_csv_normalizes_columns():
    csv_bytes = b"date,amount,description,payee\\n2024-01-05,-50.25,Grocery,Store\\n"
    records = ingest.to_records(csv_bytes, file_type="csv", account_name="Checking")
    assert len(records) == 1
    rec = records[0]
    assert rec["account"] == "Checking"
    assert rec["amount"] == 50.25
    assert rec["description"] == "Grocery"
    assert rec["type"] == "expense"


def test_rules_apply_keyword_first_match():
    df = pd.DataFrame([{"description": "Supermarket purchase", "category": None}])
    rules = [DummyRule("market", "Groceries", priority=1)]
    out = apply_rules(df, rules)
    assert out.iloc[0]["category"] == "Groceries"


def test_reporting_monthly_and_totals():
    df = pd.DataFrame(
        [
            {"date": "2024-01-01", "amount": 100, "category": "Salary"},
            {"date": "2024-01-15", "amount": -50, "category": "Groceries"},
        ]
    )
    monthly = monthly_by_category(df)
    assert len(monthly) == 2
    totals = totals_by_category(df)
    assert set(totals["category"]) == {"Salary", "Groceries"}


def test_rules_support_regex_by_default():
    df = pd.DataFrame([{"description": "Uber trip to airport", "category": None}])
    rules = [DummyRule("^uber", "Transport", priority=1)]
    out = apply_rules(df, rules)
    assert out.iloc[0]["category"] == "Transport"
