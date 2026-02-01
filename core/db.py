from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, List, Optional
from datetime import datetime

from sqlalchemy import Column, Date, Float, Integer, String, Text, DateTime, JSON, create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, index=True)
    amount = Column(Float, nullable=False)
    description = Column(Text, nullable=True)
    type = Column(String(50), nullable=True)
    category = Column(String(100), nullable=True, index=True)
    account = Column(String(100), nullable=True, index=True)



class Rule(Base):
    __tablename__ = "rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pattern = Column(String(255), nullable=False, index=True)
    category = Column(String(100), nullable=False)
    priority = Column(Integer, default=0, nullable=False, index=True)


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    payload = Column(JSON, nullable=False)


def _load_secrets_db_path() -> Optional[str]:
    """Best-effort read of Streamlit secrets without importing streamlit."""
    secrets_file = Path(".streamlit") / "secrets.toml"
    if not secrets_file.exists():
        return None
    try:
        import tomllib  # py3.11+
    except ModuleNotFoundError:  # pragma: no cover - fallback for py3.10
        try:
            import tomli as tomllib  # type: ignore
        except ModuleNotFoundError:
            return None
    try:
        secrets = tomllib.loads(secrets_file.read_text())
        return secrets.get("db_path")
    except Exception:
        return None


def get_default_db_path() -> Path:
    env_path = os.environ.get("FINANCE_DB_PATH")
    if env_path:
        return Path(env_path)
    secrets_path = _load_secrets_db_path()
    if secrets_path:
        return Path(secrets_path)
    return Path("data") / "finances.db"


def get_engine(db_path: Optional[str | Path] = None) -> Engine:
    path = Path(db_path) if db_path else get_default_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{path}", future=True)


def init_db(engine: Optional[Engine] = None) -> None:
    eng = engine or get_engine()
    Base.metadata.create_all(eng)


def get_session(engine: Optional[Engine] = None):
    eng = engine or get_engine()
    SessionLocal = sessionmaker(eng, expire_on_commit=False, future=True)
    return SessionLocal


@contextmanager
def session_scope(engine: Optional[Engine] = None):
    SessionLocal = get_session(engine)
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise
    finally:
        session.close()


def insert_transactions(
    records: Iterable[dict],
    engine: Optional[Engine] = None,
) -> int:
    """Insert iterable of transaction dicts; returns number inserted."""
    SessionLocal = get_session(engine)
    session = SessionLocal()
    try:
        objs = [Transaction(**rec) for rec in records]
        session.add_all(objs)
        session.commit()
        return len(objs)
    except SQLAlchemyError:
        session.rollback()
        raise
    finally:
        session.close()


def upsert_rule(rule_data: dict, engine: Optional[Engine] = None) -> Rule:
    SessionLocal = get_session(engine)
    session = SessionLocal()
    try:
        rule_id = rule_data.get("id")
        if rule_id:
            rule = session.get(Rule, rule_id)
            if not rule:
                raise ValueError(f"Rule {rule_id} not found")
            for key, val in rule_data.items():
                if key != "id" and hasattr(rule, key):
                    setattr(rule, key, val)
        else:
            rule = Rule(**{k: v for k, v in rule_data.items() if k != "id"})
            session.add(rule)
        session.commit()
        session.refresh(rule)
        return rule
    except SQLAlchemyError:
        session.rollback()
        raise
    finally:
        session.close()


def list_rules(engine: Optional[Engine] = None) -> List[Rule]:
    SessionLocal = get_session(engine)
    session = SessionLocal()
    try:
        stmt = select(Rule).order_by(Rule.priority.desc(), Rule.id.asc())
        return list(session.scalars(stmt).all())
    finally:
        session.close()


def create_report(name: str, payload: dict, engine: Optional[Engine] = None) -> Report:
    SessionLocal = get_session(engine)
    session = SessionLocal()
    try:
        report = Report(name=name, payload=payload, created_at=datetime.utcnow())
        session.add(report)
        session.commit()
        session.refresh(report)
        return report
    except SQLAlchemyError:
        session.rollback()
        raise
    finally:
        session.close()


def list_reports(engine: Optional[Engine] = None) -> List[Report]:
    SessionLocal = get_session(engine)
    session = SessionLocal()
    try:
        stmt = select(Report).order_by(Report.created_at.desc())
        return list(session.scalars(stmt).all())
    finally:
        session.close()


def delete_rule(rule_id: int, engine: Optional[Engine] = None) -> None:
    SessionLocal = get_session(engine)
    session = SessionLocal()
    try:
        rule = session.get(Rule, rule_id)
        if rule:
            session.delete(rule)
            session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise
    finally:
        session.close()


def fetch_transactions(
    engine: Optional[Engine] = None,
    start_date=None,
    end_date=None,
    account: Optional[str] = None,
):
    SessionLocal = get_session(engine)
    session = SessionLocal()
    try:
        stmt = select(Transaction)
        if start_date:
            stmt = stmt.where(Transaction.date >= start_date)
        if end_date:
            stmt = stmt.where(Transaction.date <= end_date)
        if account:
            stmt = stmt.where(Transaction.account == account)
        return list(session.scalars(stmt).all())
    finally:
        session.close()


def seed_defaults(engine: Optional[Engine] = None) -> None:
    """Seed the rules table with a few example keyword categories."""
    defaults = [
        {"pattern": "market", "category": "Groceries", "priority": 1},
        {"pattern": "uber", "category": "Transport", "priority": 1},
        {"pattern": "salary", "category": "Income", "priority": 1},
    ]
    SessionLocal = get_session(engine)
    session = SessionLocal()
    try:
        count = session.query(Rule).count()
        if count == 0:
            session.add_all([Rule(**item) for item in defaults])
            session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise
    finally:
        session.close()


def reset_database(
    engine: Optional[Engine] = None,
    reseed: bool = True,
    drop_rules: bool = True,
) -> None:
    """
    Drop and recreate tables. If drop_rules is False, only transactions are reset.
    """
    eng = engine or get_engine()
    if drop_rules:
        Base.metadata.drop_all(eng)
        Base.metadata.create_all(eng)
        if reseed:
            seed_defaults(eng)
        return

    # Only reset transactions table
    Transaction.__table__.drop(eng, checkfirst=True)
    Transaction.__table__.create(eng, checkfirst=True)
