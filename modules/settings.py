import streamlit as st
from config import APP_NAME, APP_TAGLINE, VERSION, MAX_UPLOAD_MB, ALLOWED_EXTENSIONS, THEMES
from utils.state import page_header


def render():
    page_header("Settings", "Appearance, privacy and application data")
    t = st.radio("Theme", list(THEMES), index=list(THEMES).index(st.session_state.theme), horizontal=True)
    if t != st.session_state.theme: st.session_state.theme = t; st.rerun()
    st.subheader("About"); st.write(f"**{APP_NAME}** v{VERSION} — {APP_TAGLINE}. Built with Python, Streamlit, Pandas, NumPy, Plotly, SciPy, DuckDB, OpenPyXL and ReportLab. MIT licensed.")
    st.subheader("Data privacy")
    st.write("All files are processed in memory on the machine running the app. Nothing is uploaded to external services unless you enable the optional AI "
             "integration and explicitly consent; even then only computed summaries are sent, never raw rows. API keys live only in session memory. "
             "Original uploads are never modified — cleaning works on a copy.")
    st.subheader("Limits"); st.write(f"Max upload size: **{MAX_UPLOAD_MB} MB** · Formats: {', '.join(ALLOWED_EXTENSIONS)}. Edit `MAX_UPLOAD_MB` in `config.py` (and `.streamlit/config.toml`) to change it.")
    st.subheader("Data management")
    a, b = st.columns(2)
    if a.button("🧽 Clear temporary data (chat, query results, undo stack)"):
        st.session_state.chat = []; st.session_state.pop("sql_result", None)
        for e in st.session_state.datasets.values(): e["undo"] = []
        st.success("Temporary data cleared.")
    if b.checkbox("I understand this deletes all loaded datasets") and b.button("⚠ Reset application data", type="primary"):
        theme = st.session_state.theme
        for k in list(st.session_state.keys()): del st.session_state[k]
        st.session_state.theme = theme; st.rerun()
