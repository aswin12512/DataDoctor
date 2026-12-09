import streamlit as st
import plotly.express as px
from utils import calculations as calc
from utils.state import select_dataset, page_header, show_df, show_fig, is_dark, kpi_row
from utils.chart_utils import style


def render():
    page_header("Business Intelligence", "KPIs, performance, trends and automatically generated recommendations")
    name, e = select_dataset()
    if not e: return
    df, dk = e["df"], is_dark()
    nums, cats = calc.numeric_cols(df), calc.categorical_cols(df, 60)
    dates = calc.datetime_cols(df)
    c1, c2, c3 = st.columns(3)
    dv = calc.default_value_col(df)
    val = c1.selectbox("Value metric", nums, index=nums.index(dv) if dv in nums else 0) if nums else None
    dim = c2.selectbox("Dimension", cats) if cats else None
    dd = calc.default_date_col(df)
    date = c3.selectbox("Date column", dates, index=dates.index(dd) if dd in dates else 0) if dates else None
    tabs = st.tabs(["KPIs & findings", "Performance", "Time analysis", "Customers", "Churn"])
    with tabs[0]:
        if val:
            s = df[val].dropna()
            kpi_row([(f"Total {val}", f"{s.sum():,.0f}", ""), (f"Average {val}", f"{s.mean():,.2f}", ""), ("Records", f"{len(s):,}", ""), (f"Max {val}", f"{s.max():,.2f}", "")])
            prof = calc.find_col(df, ["profit"], nums); rev = calc.find_col(df, ["revenue", "sales"], nums)
            if prof and rev and df[rev].sum():
                st.metric("Profit margin", f"{df[prof].sum() / df[rev].sum() * 100:.1f}%")
        st.subheader("Findings & recommendations")
        for k, t in calc.bi_findings(df): st.markdown(f"{'💡' if k == 'Recommendation' else '📌' if k == 'Finding' else '🎯'} **{k}:** {t}")
    with tabs[1]:
        if val and dim:
            agg = st.radio("Aggregation", ["sum", "mean", "count"], horizontal=True); g = calc.group_total(df, dim, val, agg)
            a, b = st.columns(2)
            with a: show_fig(style(px.bar(g.head(15), x=dim, y=val), f"{agg.title()} of {val} by {dim}", dk), "bi_bar")
            with b: show_fig(style(px.pie(g.head(10), names=dim, values=val, hole=.45), "Share", dk), "bi_pie")
            g["share_%"] = g[val] / g[val].sum() * 100; show_df(g)
        else: st.info("Needs a numeric and a categorical column.")
    with tabs[2]:
        if val and date:
            fr = st.radio("Period", ["Monthly", "Yearly"], horizontal=True); ps = calc.period_series(df, date, val, "M" if fr == "Monthly" else "Y")
            show_fig(style(px.line(ps, x="period", y=val, markers=True), f"{fr} {val}", dk), "bi_line")
            show_fig(style(px.bar(ps.dropna(), x="period", y="growth_%"), "Period-over-period growth (%)", dk), "bi_growth")
            show_df(ps.round(2))
            if fr == "Monthly" and len(ps) > 12:
                p = ps.set_index("period")[val]; yoy = p.pct_change(12).dropna() * 100
                st.caption(f"Latest year-over-year change: {yoy.iloc[-1]:+.1f}%")
        else: st.info("Needs a numeric and a date column.")
    with tabs[3]:
        idc = calc.find_col(df, ["customer", "client", "user"])
        if idc and val:
            r = calc.retention(df, idc); kpi_row([("Customers", f"{r['customers']:,}", ""), ("Repeat customers", f"{r['repeat']:,}", ""), ("Repeat rate", f"{r['repeat_rate']:.1f}%", "")])
            seg = calc.segment_customers(df, idc, val)
            if not seg.empty: st.subheader(f"Segments by total {val}"); show_df(seg.round(2))
        else: st.info("No customer ID column detected.")
    with tabs[4]:
        col, tgt = calc.binary_target(df)
        if col is None: st.info("No churn-like yes/no column detected.")
        else:
            st.metric(f"Overall {col} rate", f"{tgt.mean() * 100:.1f}%")
            for c in calc.categorical_cols(df, 10):
                if c == col: continue
                r = (tgt.groupby(df[c]).mean() * 100).reset_index(); r.columns = [c, "rate_%"]
                show_fig(style(px.bar(r, x=c, y="rate_%"), f"{col} rate by {c}", dk), f"ch_{c}")
            for n in calc.numeric_cols(df)[:6]:
                if n != col: st.caption(f"{n}: mean when yes = {df.loc[tgt == True, n].mean():,.2f}, when no = {df.loc[tgt == False, n].mean():,.2f}")
