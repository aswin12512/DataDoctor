import streamlit as st
import pandas as pd
import plotly.express as px
from utils import calculations as calc
from utils.state import select_dataset, page_header, show_df, show_fig, is_dark
from utils.chart_utils import style, correlation_heatmap


def render():
    page_header("Exploratory Data Analysis", "Descriptive statistics, distributions and relationships")
    name, e = select_dataset()
    if not e: return
    df, dk = e["df"], is_dark()
    nums = calc.numeric_cols(df)
    t1, t2, t3, t4 = st.tabs(["Summary statistics", "Distributions", "Correlation", "Categorical"])
    with t1:
        d = calc.describe_numeric(df)
        if d.empty: st.info("No numeric columns.")
        else:
            st.dataframe(d.style.format("{:,.3f}"), width="stretch")
            c = st.selectbox("Percentiles for", nums, key="pc"); show_df(calc.percentiles(df[c]))
            nt = calc.normality_test(df[c])
            if nt: st.caption(f"Normality test (D'Agostino-Pearson): p = {nt['p_value']:.4g} → {'looks normal' if nt['normal'] else 'not normal'}")
    with t2:
        if not nums: st.info("No numeric columns.")
        else:
            c = st.selectbox("Column", nums, key="dc"); a, b = st.columns(2)
            with a: show_fig(style(px.histogram(df, x=c, nbins=30, marginal="rug"), f"Histogram of {c}", dk), "eda_h")
            with b: show_fig(style(px.box(df, y=c), f"Box plot of {c}", dk), "eda_b")
            if len(nums) > 1:
                x, y = st.columns(2)
                xs = x.selectbox("Scatter X", nums, key="sx"); ys = y.selectbox("Scatter Y", nums, index=1, key="sy")
                show_fig(style(px.scatter(df, x=xs, y=ys, opacity=.6, trendline=None), f"{ys} vs {xs}", dk), "eda_s")
    with t3:
        if len(nums) < 2: st.info("Need at least two numeric columns.")
        else:
            m = st.radio("Method", ["pearson", "spearman", "kendall"], horizontal=True)
            c = calc.correlation(df, m); show_fig(style(px.imshow(c, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1), f"{m.title()} correlation", dk), "eda_c")
            st.markdown("**Strongest relationships**")
            for a, b, r in calc.top_correlations(df, 5): st.markdown(f"- {a} ↔ {b}: **{r:.3f}**")
    with t4:
        cats = [c for c in df.columns if c not in nums]
        if not cats: st.info("No categorical columns.")
        else:
            c = st.selectbox("Column", cats, key="cc"); ft = calc.frequency_table(df[c]); a, b = st.columns(2)
            with a: show_df(ft)
            with b: show_fig(style(px.bar(ft, x="value", y="count"), f"Frequency of {c}", dk), "eda_f")
