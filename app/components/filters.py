import streamlit as st


def date_account_filters(transactions_df):
    col1, col2, col3 = st.columns(3)
    start = end = None
    accounts = sorted([acc for acc in transactions_df["account"].dropna().unique()]) if not transactions_df.empty else []
    with col1:
        start = st.date_input("Start date", value=None, format="DD/MM/YYYY")
    with col2:
        end = st.date_input("End date", value=None, format="DD/MM/YYYY")
    with col3:
        account = st.selectbox("Account", options=["All"] + accounts, index=0)
        account = None if account == "All" else account
    return start, end, account
