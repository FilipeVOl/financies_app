import streamlit as st
import pandas as pd

from app.components import charts
from app.components.filters import date_account_filters
from core.db import fetch_transactions, get_engine, init_db, reset_database, seed_defaults
from core.reporting import monthly_by_category, totals_by_category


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
    if start:
        out = out[out["date"] >= pd.to_datetime(start)]
    if end:
        out = out[out["date"] <= pd.to_datetime(end)]
    if account:
        out = out[out["account"] == account]
    return out


def main():
    st.title("Reports")
    engine = get_engine_from_state()

    with st.expander("Database maintenance", expanded=False):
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

    st.subheader("Summary")
    col1, col2 = st.columns(2)
    with col1:
        totals = totals_by_category(filtered)
        st.write("Totals by category")
        st.dataframe(totals, use_container_width=True, hide_index=True)
    with col2:
        st.write(f"Transactions: {len(filtered)}")

    st.subheader("Monthly by category")
    monthly = monthly_by_category(filtered)
    charts.bar_chart(monthly, x="month", y="amount", color="category", title="Monthly totals")

    st.subheader("Raw data")
    table_df = filtered.copy()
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
