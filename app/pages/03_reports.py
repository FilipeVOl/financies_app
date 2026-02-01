import streamlit as st
import pandas as pd

from datetime import datetime

from app.components import charts
from app.components.filters import date_account_filters
from core.db import (
    create_report,
    fetch_transactions,
    get_engine,
    init_db,
    reset_database,
    seed_defaults,
)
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


def transactions_to_df(transactions):
    if not transactions:
        return pd.DataFrame()
    return pd.DataFrame(
        [
            {
                "id": t.id,
                "date": t.date,
                "amount": t.amount,
                "description": t.description,
                "type": t.type,
                "account": t.account,
                "category": t.category,
            }
            for t in transactions
        ]
    )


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
    col_header, col_save = st.columns([4, 1])
    with col_header:
        st.title("Reports")
    engine = get_engine_from_state()

    with st.expander("Reset database", expanded=False):
        st.warning("This will delete ALL transactions. Rules are kept.")
        if st.button("Reset transactions", type="secondary"):
            try:
                reset_database(engine, drop_rules=False)
                st.success("Transactions reset.")
                st.stop()
            except Exception as exc:
                st.error(f"Reset failed: {exc}")

    tx = fetch_transactions(engine)
    df = transactions_to_df(tx)
    if df.empty:
        st.info("No transactions stored yet. Upload statements first.")
        st.stop()

    start, end, account = date_account_filters(df)
    filtered = apply_filters(df, start, end, account)

    with col_save:
        default_name = datetime.now().strftime("%B %Y")
        if st.button("Save this report"):
            try:
                tx_serialized = filtered.copy()
                if "date" in tx_serialized.columns:
                    tx_serialized["date"] = pd.to_datetime(
                        tx_serialized["date"], errors="coerce"
                    ).dt.strftime("%Y-%m-%d")
                payload = {
                    "transactions": tx_serialized.to_dict(orient="records"),
                    "monthly_by_category": monthly_by_category(filtered).to_dict(orient="records"),
                    "income_expense": monthly_income_expense(filtered).to_dict(orient="records"),
                    "expense_categories": expense_category_totals(filtered).to_dict(orient="records"),
                    "totals_by_category": totals_by_category(filtered).to_dict(orient="records"),
                }
                create_report(
                    name=default_name,
                    payload=payload,
                    engine=engine,
                )
                st.success(f"Report saved as {default_name}.")
            except Exception as exc:
                st.error(f"Failed to save report: {exc}")

    st.subheader("Summary")
    col1, col2 = st.columns(2)
    with col1:
        totals = totals_by_category(filtered)
        st.write("Totals by category")
        st.dataframe(totals, use_container_width=True, hide_index=True)
    with col2:
        st.write(f"Transactions: {len(filtered)}")

    st.subheader("Monthly by category")
    expenses_only = filtered[filtered["type"] != "income"]
    monthly = monthly_by_category(expenses_only)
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
    exp_pie = expense_category_totals(expenses_only)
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

    # Format date and amount for display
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
    st.download_button(
        "Download CSV",
        data=table_df.to_csv(index=False).encode("utf-8"),
        file_name="transactions.csv",
        mime="text/csv",
    )


if __name__ == "__main__":
    main()
