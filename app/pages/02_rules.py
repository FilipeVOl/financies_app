import streamlit as st
import pandas as pd

from core.db import (
    Transaction,
    delete_rule,
    fetch_transactions,
    get_engine,
    init_db,
    list_rules,
    session_scope,
    upsert_rule,
)
from core.rules import apply_rules, preview_rule


def get_engine_from_state():
    if "engine" not in st.session_state:
        engine = get_engine()
        init_db(engine)
        st.session_state["engine"] = engine
    return st.session_state["engine"]


def main():
    st.title("Manage category rules")
    engine = get_engine_from_state()

    with st.form("new_rule"):
        st.subheader("Add a rule")
        cols = st.columns([3, 2, 1])
        pattern = cols[0].text_input("Regex pattern", placeholder="e.g. supermarket or ^uber")
        category = cols[1].text_input("Category", placeholder="Groceries")
        priority = cols[2].number_input("Priority", value=0, step=1)
        submitted = st.form_submit_button("Save rule", type="primary")
        if submitted and pattern and category:
            try:
                upsert_rule(
                    {
                        "pattern": pattern.strip(),
                        "category": category.strip(),
                        "priority": int(priority),
                    },
                    engine=engine,
                )
                _reapply_rules(engine)
                st.success("Rule saved and transactions re-categorized.")
            except Exception as exc:
                st.error(f"Failed to save rule: {exc}")

    rules = list_rules(engine)
    if rules:
        st.subheader("Current rules")
        df = pd.DataFrame(
            [
                {
                    "id": r.id,
                    "pattern": r.pattern,
                    "category": r.category,
                    "priority": r.priority,
                }
                for r in rules
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

        delete_id = st.number_input("Rule ID to delete", value=0, step=1)
        if st.button("Delete rule") and delete_id > 0:
            try:
                delete_rule(int(delete_id), engine=engine)
                _reapply_rules(engine)
                st.success(f"Deleted rule {int(delete_id)} and re-categorized.")
            except Exception as exc:
                st.error(f"Delete failed: {exc}")
    else:
        st.info("No rules defined yet.")

    st.subheader("Test a description")
    sample = st.text_input("Sample description", placeholder="Grocery store purchase")
    if sample:
        match = preview_rule(sample, rules)
        if match:
            st.success(f"Matched category: {match}")
        else:
            st.warning("No rules matched.")


def _reapply_rules(engine):
    rules = list_rules(engine)
    tx = fetch_transactions(engine)
    if not tx or not rules:
        return
    df = pd.DataFrame(
        [{"id": t.id, "description": t.description, "category": t.category} for t in tx]
    )
    updated_df = apply_rules(df, rules)
    with session_scope(engine) as session:
        for _, row in updated_df.iterrows():
            obj = session.get(Transaction, row["id"])
            if obj and obj.category != row["category"]:
                obj.category = row["category"]


if __name__ == "__main__":
    main()
