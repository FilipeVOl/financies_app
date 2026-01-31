import streamlit as st
import pandas as pd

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
    st.title("Upload statements")
    engine = get_engine_from_state()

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
    st.dataframe(df.head(50), use_container_width=True)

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
