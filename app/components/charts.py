import streamlit as st


def bar_chart(df, x, y, color=None, title=""):
    if df.empty:
        st.info("No data to chart.")
        return
    try:
        import plotly.express as px

        fig = px.bar(df, x=x, y=y, color=color, title=title)
        st.plotly_chart(fig, use_container_width=True)
    except Exception:
        st.bar_chart(df.set_index(x)[y], use_container_width=True)
