import io
import json
import zipfile
import streamlit as st
from utils.database import list_projects, save_project, load_project, delete_project
from utils.state import page_header, log, kpi_row, show_df
import pandas as pd


def render():
    page_header("Project Workspace", "Save everything — datasets, cleaning history, queries, charts and notes — and reopen it later")
    ds = st.session_state.datasets
    st.session_state.project_name = st.text_input("Project name", st.session_state.project_name or "My Analysis")
    st.session_state.notes = st.text_area("Project notes / analysis results", st.session_state.notes, height=120)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("💾 Save project", type="primary", disabled=not ds or not st.session_state.project_name.strip()):
            try:
                save_project(st.session_state.project_name, ds, st.session_state.saved_queries, st.session_state.notes,
                             {n: e["history"] for n, e in ds.items()}, st.session_state.activity[:50], extra={"charts": st.session_state.saved_charts})
                log(f"Saved project '{st.session_state.project_name}'"); st.success("Project saved.")
            except Exception as ex: st.error(f"Could not save: {ex}")
    with c2:
        if ds:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for n, e in ds.items(): z.writestr(f"{n}.csv", e["df"].to_csv(index=False))
                z.writestr("project.json", json.dumps({"name": st.session_state.project_name, "notes": st.session_state.notes, "queries": st.session_state.saved_queries,
                                                       "history": {n: e["history"] for n, e in ds.items()}, "charts": st.session_state.saved_charts}, indent=2, default=str))
            st.download_button("⬇ Export project (ZIP)", buf.getvalue(), f"{st.session_state.project_name}.zip", "application/zip")
    kpi_row([("Datasets", len(ds), ""), ("Saved queries", len(st.session_state.saved_queries), ""), ("Saved charts", len(st.session_state.saved_charts), "")])
    st.subheader("Saved projects")
    ps = list_projects()
    if not ps: st.caption("No saved projects yet.")
    for p in ps:
        with st.container(border=True):
            a, b, c = st.columns([4, 1, 1])
            a.markdown(f"**{p['name']}** · saved {p['saved']}  \n{len(p['datasets'])} dataset(s), {len(p.get('queries', {}))} queries  \n{p.get('notes', '')[:120]}")
            if b.button("Open", key=f"op_{p['name']}"):
                try:
                    meta, loaded = load_project(p["name"])
                    st.session_state.datasets = loaded; st.session_state.saved_queries = meta.get("queries", {}); st.session_state.notes = meta.get("notes", "")
                    st.session_state.saved_charts = meta.get("extra", {}).get("charts", []); st.session_state.project_name = meta["name"]; st.session_state.active_ds = next(iter(loaded), None)
                    log(f"Opened project '{p['name']}'"); st.success("Project loaded."); st.rerun()
                except Exception as ex: st.error(f"Could not open: {ex}")
            if c.button("Delete", key=f"dl_{p['name']}"): delete_project(p["name"]); log(f"Deleted project '{p['name']}'"); st.rerun()
    if st.session_state.saved_queries:
        st.subheader("Saved queries"); [st.code(q, "sql") for q in st.session_state.saved_queries.values()]
    st.subheader("Project history")
    if st.session_state.activity: show_df(pd.DataFrame(st.session_state.activity))
