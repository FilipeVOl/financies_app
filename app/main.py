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
    st.title("Finances Analyzer")
    st.write(
        "Upload OFX/CSV/Excel statements, apply keyword rules, and view monthly "
        "reports by category."
    )
    st.info(
        "Use the sidebar pages: Upload → Rules → Reports. "
        "Database path is set via FINANCE_DB_PATH or .streamlit/secrets.toml."
    )
    engine = bootstrap()
    st.session_state["engine"] = engine

    st.subheader("Quick links")
    st.page_link("pages/01_upload.py", label="1) Upload statements", icon="📤")
    st.page_link("pages/02_rules.py", label="2) Manage rules", icon="🧠")
    st.page_link("pages/03_reports.py", label="3) View reports", icon="📊")


if __name__ == "__main__":
    main()
