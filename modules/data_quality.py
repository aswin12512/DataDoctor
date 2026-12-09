import streamlit as st
import pandas as pd
from utils import calculations as calc
from utils.state import select_dataset, page_header, kpi_row, show_df, show_fig, is_dark
from utils.chart_utils import style
import plotly.express as px


def render():
    page_header("Data Quality", "Automatic detection of data problems")
    name, e = select_dataset()
    if not e: return
    df = e["df"]; r = calc.quality_report(df)
    cls = "good" if r["score"] >= 85 else "warn" if r["score"] >= 65 else "bad"
    kpi_row([("Quality score", f"<span class='{cls}'>{r['score']}</span>", "out of 100"), ("Rows × Cols", f"{r['rows']:,} × {r['cols']}", ""),
             ("Missing cells", f"{r['missing']:,}", f"{r['missing_pct']:.2f}%"), ("Duplicate rows", f"{r['duplicate_rows']:,}", ""),
             ("Outlier columns", len(r["outliers"]), "IQR rule")])
    st.subheader("Detected issues")
    for t in calc.quality_issues_text(r): st.markdown(f"- {t}")
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Missing values by column")
        m = df.isna().sum().reset_index(); m.columns = ["column", "missing"]; m["missing_%"] = (m.missing / max(len(df), 1) * 100).round(2)
        m = m.sort_values("missing", ascending=False)
        if m.missing.sum(): show_fig(style(px.bar(m[m.missing > 0], x="column", y="missing_%"), dark=is_dark()), "mv_bar")
        else: st.success("No missing values.")
    with c2:
        st.subheader("Detected column types")
        show_df(calc.detect_types(df), 360)
    if r["inconsistent_categories"]:
        st.subheader("Inconsistent categories")
        for c, groups in r["inconsistent_categories"].items(): st.write(f"**{c}**: " + "; ".join(" / ".join(repr(v) for v in g) for g in groups))
    if r["outliers"]:
        st.subheader("Outliers")
        show_df(pd.DataFrame({"column": list(r["outliers"]), "outlier_count": list(r["outliers"].values())}))
    st.info("Go to **Data Cleaning** to fix these issues. Original data is never modified.")
