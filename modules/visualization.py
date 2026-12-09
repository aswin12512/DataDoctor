import streamlit as st
from utils import calculations as calc
from utils.chart_utils import CHART_TYPES, build_chart, fig_html
from utils.state import select_dataset, page_header, show_fig, is_dark, log


def render():
    page_header("Visualization Studio", "Build, filter and export interactive charts")
    name, e = select_dataset()
    if not e: return
    df = e["df"]; cols = list(df.columns); nums = calc.numeric_cols(df)
    c1, c2 = st.columns([1, 2.2])
    with c1:
        kind = st.selectbox("Chart type", CHART_TYPES)
        x = y = color = None; agg = "sum"; top_n = None
        if kind in ("Bar", "Line", "Area", "Pie", "Donut"):
            x = st.selectbox("Category / X", cols); y = st.selectbox("Value (Y)", ["(count rows)"] + nums); y = None if y == "(count rows)" else y
            agg = st.selectbox("Aggregation", ["sum", "mean", "median", "min", "max", "count"], disabled=y is None)
            if kind in ("Bar", "Line", "Area"): color = st.selectbox("Color by", ["(none)"] + cols); color = None if color == "(none)" else color
            if kind in ("Bar", "Pie", "Donut"): top_n = st.slider("Top N (0 = all)", 0, 50, 0) or None
        elif kind == "Scatter":
            if len(nums) < 2: st.warning("Need two numeric columns.")
            x = st.selectbox("X", nums); y = st.selectbox("Y", nums, index=min(1, len(nums) - 1)); color = st.selectbox("Color by", ["(none)"] + cols); color = None if color == "(none)" else color
        elif kind == "Histogram": x = st.selectbox("Column", nums or cols)
        elif kind == "Box": y = st.selectbox("Numeric column", nums); x = st.selectbox("Group by", ["(none)"] + cols); x = None if x == "(none)" else x
        title = st.text_input("Chart title", f"{kind} chart")
        with st.expander("Filter data"):
            fc = st.selectbox("Filter column", ["(none)"] + cols)
            if fc != "(none)":
                if fc in nums:
                    lo, hi = float(df[fc].min()), float(df[fc].max())
                    if lo < hi: rng = st.slider("Range", lo, hi, (lo, hi)); df = df[df[fc].between(*rng)]
                else:
                    vals = st.multiselect("Keep values", sorted(df[fc].dropna().astype(str).unique())); df = df[df[fc].astype(str).isin(vals)] if vals else df
    with c2:
        try:
            fig = build_chart(kind, df, x, y, color, agg, title, is_dark(), top_n=top_n)
            show_fig(fig, "viz_main")
            a, b, c = st.columns(3)
            a.download_button("⬇ HTML", fig_html(fig).encode(), f"{title}.html", "text/html")
            try: b.download_button("⬇ PNG", fig.to_image(format="png"), f"{title}.png", "image/png")
            except Exception: b.caption("PNG needs `pip install kaleido`")
            if c.button("💾 Save to project"):
                st.session_state.saved_charts.append({"dataset": name, "kind": kind, "x": x, "y": y, "color": color, "agg": agg, "title": title})
                log(f"Saved chart '{title}'"); st.success("Chart saved to the project.")
        except Exception as ex:
            st.error(f"Cannot build this chart: {ex}")
