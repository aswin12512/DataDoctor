import streamlit as st
from utils import calculations as calc
from utils.state import kpi_row, page_header, goto
from utils.database import list_projects
from modules.data_upload import load_sample_buttons


def render():
    page_header("Dashboard", "Overview of everything loaded in this session")
    ds = st.session_state.datasets
    if not ds:
        st.markdown("<div class='empty'><div style='font-size:3rem'>🩺</div><h3>Welcome to DataDoctor</h3>"
                    "<p>Load a sample dataset below or upload your own file to begin.</p></div>", unsafe_allow_html=True)
        load_sample_buttons("dash")
    else:
        reps = [calc.quality_report(e["df"]) for e in ds.values()]
        kpi_row([("Datasets", len(ds), "in memory"), ("Total rows", f"{sum(r['rows'] for r in reps):,}", f"{sum(r['cols'] for r in reps)} columns"),
                 ("Quality score", f"{sum(r['score'] for r in reps) / len(reps):.1f}", "average / 100"),
                 ("Missing values", f"{sum(r['missing'] for r in reps):,}", "cells"),
                 ("Duplicate rows", f"{sum(r['duplicate_rows'] for r in reps):,}", "across datasets")])
        st.write("")
        st.subheader("Datasets")
        import pandas as pd
        st.dataframe(pd.DataFrame([{"dataset": n, "rows": r["rows"], "columns": r["cols"], "quality": r["score"], "missing": r["missing"],
                                    "duplicates": r["duplicate_rows"]} for (n, _), r in zip(ds.items(), reps)]), width="stretch", hide_index=True)
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Recent activity")
        acts = st.session_state.activity[:8]
        if acts:
            for a in acts: st.markdown(f"<div class='card' style='padding:.5rem 1rem'><small>{a['time']}</small><br>{a['event']}</div>", unsafe_allow_html=True)
        else: st.caption("No activity yet.")
    with c2:
        st.subheader("Recent projects")
        ps = list_projects()[:5]
        if ps:
            for p in ps: st.markdown(f"<div class='card' style='padding:.5rem 1rem'><b>{p['name']}</b><br><small>saved {p['saved']} · {len(p['datasets'])} dataset(s)</small></div>", unsafe_allow_html=True)
        else: st.caption("No saved projects yet.")
    st.subheader("Quick access")
    pages = ["Data Upload", "Data Cleaning", "EDA", "Visualization Studio", "SQL Query Lab", "AI Assistant", "Business Intelligence", "Report Generator"]
    for col, p in zip(st.columns(4) * 2, pages):
        with col: st.button(p, on_click=goto, args=(p,), key=f"qa_{p}")
