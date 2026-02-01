import streamlit as st
import pandas as pd

from app.components import charts
from core.db import get_engine, init_db, list_reports
from core.reporting import (
    expense_category_totals,
    monthly_by_category,
    monthly_income_expense,
    totals_by_category,
)


def get_engine_from_state():
    if "engine" not in st.session_state:
        engine = get_engine()
        init_db(engine)
        st.session_state["engine"] = engine
    return st.session_state["engine"]


def apply_filters(df: pd.DataFrame, start, end, account):
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"], errors="coerce").dt.date
    if start:
        out = out[out["date"] >= start]
    if end:
        out = out[out["date"] <= end]
    if account:
        out = out[out["account"] == account]
    return out


def main():
    st.sidebar.title("Reports history")
    col_header, col_delete = st.columns([4, 1])
    with col_header:
        st.title("Saved reports")
    engine = get_engine_from_state()

    reports = list_reports(engine)
    if not reports:
        st.info("No saved reports yet.")
        return

    options = [f"{r.name} — {r.created_at.strftime('%Y-%m-%d %H:%M')}" for r in reports]
    idx = st.selectbox("Select a saved report", options=range(len(options)), format_func=lambda i: options[i])
    selected = reports[idx]

    with col_delete:
        if st.button("Delete this snapshot", type="primary"):
            from core.db import get_session  # local import to avoid circular issues

            SessionLocal = get_session(engine)
            session = SessionLocal()
            try:
                obj = session.get(type(selected), selected.id)
                if obj:
                    session.delete(obj)
                    session.commit()
                    st.success("Snapshot deleted. Refresh to update list.")
                    st.stop()
            except Exception as exc:
                session.rollback()
                st.error(f"Failed to delete snapshot: {exc}")
            finally:
                session.close()

    st.caption(f"Saved at: {selected.created_at.strftime('%d/%m/%Y %H:%M')}")

    payload = selected.payload or {}
    transactions = pd.DataFrame(payload.get("transactions", []))
    if transactions.empty:
        st.info("This report has no transaction snapshot stored.")
        return

    accounts = sorted([acc for acc in transactions["account"].dropna().unique()]) if not transactions.empty else []
    col1, col2, col3 = st.columns(3)
    with col1:
        start = st.date_input("Start date", value=None, format="DD/MM/YYYY")
    with col2:
        end = st.date_input("End date", value=None, format="DD/MM/YYYY")
    with col3:
        account = st.selectbox("Account", options=["All"] + accounts, index=0)
        account = None if account == "All" else account

    filtered = apply_filters(transactions, start, end, account)

    st.subheader("Summary")
    col1, col2 = st.columns(2)
    with col1:
        totals = totals_by_category(filtered)
        st.write("Totals by category")
        st.dataframe(totals, use_container_width=True, hide_index=True)
    with col2:
        st.write(f"Transactions: {len(filtered)}")

    st.subheader("Monthly by category")
    monthly = monthly_by_category(filtered[filtered["type"] != "income"])
    if monthly.empty:
        st.info("No expenses to display.")
    else:
        monthly["month"] = monthly["month"].astype(str)
        charts.bar_chart(
            monthly,
            x="amount",
            y="month",
            color="category",
            title="Monthly totals",
            currency=True,
            decimals=0,
            barmode="group",
            orientation="h",
        )

    st.subheader("Income vs Expenses (monthly)")
    inc_exp = monthly_income_expense(filtered)
    if inc_exp.empty:
        st.info("No data to show income vs expenses.")
    else:
        charts.bar_chart(
            inc_exp,
            x="month",
            y="amount",
            color="type",
            title="Income vs Expenses",
            currency=True,
            decimals=0,
            barmode="group",
        )

    st.subheader("Expenses by category (share)")
    exp_pie = expense_category_totals(filtered)
    if exp_pie.empty:
        st.info("No expenses to show.")
    else:
        charts.pie_chart(exp_pie, names="category", values="amount", title="Expense share")

    st.subheader("Raw data")
    table_df = filtered.copy()
    desired = ["id", "amount", "category", "type", "date", "description", "account"]
    table_cols = [c for c in desired if c in table_df.columns] + [
        c for c in table_df.columns if c not in desired
    ]
    table_df = table_df[table_cols]
    filter_cols = list(table_df.columns)
    col_a, col_b = st.columns([1, 2])
    with col_a:
        selected_col = st.selectbox("Filter column", options=filter_cols, index=0)
    with col_b:
        query = st.text_input("Contains", placeholder="e.g. uber, salary, 2026-01")

    if query and selected_col:
        mask = (
            table_df[selected_col]
            .astype(str)
            .str.contains(query, case=False, na=False)
        )
        table_df = table_df[mask]

    display_df = table_df.copy()
    if "date" in display_df.columns:
        display_df["date"] = pd.to_datetime(
            display_df["date"], errors="coerce"
        ).dt.strftime("%d/%m/%Y")
    if "amount" in display_df.columns:
        def _format_brl(val):
            if pd.isna(val):
                return ""
            s = f"{val:,.2f}"
            s = s.replace(",", "X").replace(".", ",").replace("X", ".")
            return f"R$ {s}"
        display_df["amount"] = display_df["amount"].apply(_format_brl)

    st.dataframe(display_df, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
