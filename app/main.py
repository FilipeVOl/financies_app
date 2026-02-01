from pathlib import Path
import sys
import streamlit as st
from core.db import get_engine, init_db, seed_defaults


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def bootstrap():
    engine = get_engine()
    init_db(engine)
    seed_defaults(engine)
    return engine


def main():
    st.set_page_config(page_title="Finances Analyzer", layout="wide")

    # Hide default multipage nav and add custom links
    st.markdown(
        """
        <style>
        [data-testid="stSidebarNav"] {display: none;}
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.sidebar.title("Finances Analyzer")
    st.sidebar.page_link("pages/01_upload.py", label="Upload")
    st.sidebar.page_link("pages/02_rules.py", label="Rules")
    st.sidebar.page_link("pages/03_reports.py", label="Reports")
    st.sidebar.page_link("pages/04_reports_history.py", label="Reports history")

    st.title("Finances Analyzer")
    st.write(
        "Upload OFX/CSV/Excel statements, apply keyword rules, and view monthly "
        "reports by category."
    )
    st.info(
        "Use the sidebar pages: Upload → Rules → Reports. "
    )
    engine = bootstrap()
    st.session_state["engine"] = engine


if __name__ == "__main__":
    main()
