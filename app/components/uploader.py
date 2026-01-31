import streamlit as st


def upload_statement():
    st.caption("Supported formats: OFX, CSV, XLSX")
    uploaded = st.file_uploader(
        "Select a statement file",
        type=["ofx", "csv", "xlsx", "xls"],
        accept_multiple_files=False,
    )
    account = st.text_input("Account name (optional)", placeholder="Checking / Credit Card")
    return uploaded, account.strip() or None
