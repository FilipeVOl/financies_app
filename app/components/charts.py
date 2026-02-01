import streamlit as st


def bar_chart(
    df,
    x,
    y,
    color=None,
    title="",
    currency=False,
    decimals=0,
    barmode=None,
    orientation="v",
):
    if df.empty:
        st.info("No data to chart.")
        return
    try:
        import plotly.express as px

        fig = px.bar(df, x=x, y=y, color=color, title=title, orientation=orientation)
        if barmode:
            fig.update_layout(barmode=barmode)
        # Choose axis for labels based on orientation
        value_field = "x" if orientation == "h" else "y"
        if currency:
            tickformat = f",.{decimals}f" if decimals is not None else ",.0f"
            fig.update_layout(
                yaxis_tickprefix="R$ " if orientation == "v" else None,
                xaxis_tickprefix="R$ " if orientation == "h" else None,
                yaxis_tickformat=tickformat if orientation == "v" else None,
                xaxis_tickformat=tickformat if orientation == "h" else None,
            )
            texttemplate = f"R$ %{{{value_field}:,{'.'+str(decimals)+'f' if decimals is not None else '0f'}}}"
        else:
            texttemplate = f"%{{{value_field}:,.0f}}"
        fig.update_traces(texttemplate=texttemplate, textposition="inside", textfont_color="white")
        st.plotly_chart(fig, use_container_width=True)
    except Exception:
        st.bar_chart(df.set_index(x)[y], use_container_width=True)


def pie_chart(df, names, values, title=""):
    if df.empty:
        st.info("No data to chart.")
        return
    try:
        import plotly.express as px

        fig = px.pie(df, names=names, values=values, title=title, hole=0.2)
        fig.update_traces(textposition="outside", textinfo="label+percent")
        st.plotly_chart(fig, use_container_width=True)
    except Exception:
        st.write("Pie chart not available without plotly.")
