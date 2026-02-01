import streamlit as st
import pandas as pd
from datetime import datetime

from app.components.uploader import upload_statement
from core import rules as rule_engine
from core.db import get_engine, init_db, insert_transactions, list_rules
from core.ingest import to_records


def get_engine_from_state():
    if "engine" not in st.session_state:
        engine = get_engine()
        init_db(engine)
        st.session_state["engine"] = engine
    return st.session_state["engine"]


def main():
    st.sidebar.title("Upload statements")
    st.title("Upload statements")
    engine = get_engine_from_state()

    st.subheader("Add a single transaction")
    with st.form("single_tx_form"):
        col1, col2, col3 = st.columns(3)
        with col1:
            tx_date = st.date_input("Date")
            tx_type = st.selectbox("Type", options=["expense", "income"], index=0)
        with col2:
            tx_amount = st.number_input("Amount (R$)", min_value=0.0, step=1.0, format="%.2f")
            tx_account = st.text_input("Account", value="")
        with col3:
            tx_category = st.text_input("Category (optional)", placeholder="Expenses/Income")
            tx_desc = st.text_input("Description", placeholder="Short note")
        submit_single = st.form_submit_button("Add transaction")

    if submit_single:
        try:
            if float(tx_amount) == 0:
                st.error("Amount must be greater than zero.")
                return
            if not st.session_state.get("confirm_add_tx", False):
                st.session_state["confirm_add_tx"] = True
                st.info("Click 'Add transaction' again to confirm.")
                return
            st.session_state["confirm_add_tx"] = False

            record = {
                "date": tx_date,
                "amount": float(tx_amount),
                "description": tx_desc or None,
                "type": tx_type,
                "account": tx_account or None,
                "category": tx_category or None,
            }
            # Always apply rules toggle state (default True if not set)
            apply_rules_flag = st.session_state.get("upload_apply_rules", True)
            if apply_rules_flag:
                single_df = pd.DataFrame([record])
                current_rules = list_rules(engine)
                record = rule_engine.apply_rules(single_df, current_rules).iloc[0].to_dict()
            inserted = insert_transactions([record], engine=engine)
            st.success(f"Inserted {inserted} transaction.")
        except Exception as exc:
            st.error(f"Failed to add transaction: {exc}")

    uploaded, account = upload_statement()

    # Restore previous upload from session if available
    if "upload_df" in st.session_state:
        df = st.session_state["upload_df"]
        file_type = st.session_state.get("upload_file_type")
        account = st.session_state.get("upload_account")
    else:
        df = pd.DataFrame()
        file_type = None

    if uploaded:
        file_type = uploaded.name.split(".")[-1].lower()
        records = to_records(uploaded.getvalue(), file_type=file_type, account_name=account)
        df = pd.DataFrame(records)
        st.session_state["upload_df"] = df
        st.session_state["upload_file_type"] = file_type
        st.session_state["upload_account"] = account

    if df.empty:
        st.info("Upload a file to preview and save.")
        st.stop()

    st.subheader("Preview")
    display_df = df.copy()
    if "date" in display_df.columns:
        display_df["date"] = pd.to_datetime(display_df["date"], errors="coerce").dt.strftime(
            "%d/%m/%Y"
        )
    desired =["id", "amount", "category", "type", "date", "description", "account"]
    display_cols = [c for c in desired if c in display_df.columns] + [
        c for c in display_df.columns if c not in desired
    ]
    display_df = display_df[display_cols]
    st.dataframe(display_df.head(50), use_container_width=True)

    apply_rules = st.toggle(
        "Apply category rules before saving",
        value=st.session_state.get("upload_apply_rules", True),
    )
    st.session_state["upload_apply_rules"] = apply_rules

    if st.button("Save to database", type="primary", disabled=df.empty):
        try:
            to_save = df
            if apply_rules:
                current_rules = list_rules(engine)
                to_save = rule_engine.apply_rules(df, current_rules)
            inserted = insert_transactions(
                to_save.to_dict(orient="records"), engine=engine
            )
            st.success(f"Inserted {inserted} transactions.")
        except Exception as exc:
            st.error(f"Failed to save: {exc}")


if __name__ == "__main__":
    main()
