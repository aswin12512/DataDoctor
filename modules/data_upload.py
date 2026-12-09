import streamlit as st
import pandas as pd
from config import SAMPLES, SAMPLE_DIR, MAX_UPLOAD_MB, ALLOWED_EXTENSIONS
from utils.file_handler import load_file, FileError, to_csv_bytes
from utils import calculations as calc
from utils.state import add_dataset, page_header, show_df, log


def load_sample_buttons(prefix):
    st.markdown("**Sample datasets**")
    for col, (label, f) in zip(st.columns(3) * 2, SAMPLES.items()):
        with col:
            if st.button(label, key=f"{prefix}_{f}"):
                add_dataset(label, pd.read_csv(SAMPLE_DIR / f), "sample"); st.session_state["active_ds"] = label
                st.success(f"Loaded '{label}'."); st.rerun()


def render():
    page_header("Data Upload & Management", f"CSV, XLSX, XLS and JSON · up to {MAX_UPLOAD_MB} MB per file")
    files = st.file_uploader("Drag and drop files here", type=list(ALLOWED_EXTENSIONS), accept_multiple_files=True, key="uploader")
    seen = st.session_state.setdefault("_seen_uploads", set())
    for f in files or []:
        sig = (f.name, f.size)
        if sig in seen: continue
        try:
            with st.spinner(f"Reading {f.name}..."):
                df = load_file(f.name, f.getvalue())
            nm = add_dataset(f.name.rsplit(".", 1)[0], df); seen.add(sig); st.session_state["active_ds"] = nm
            st.success(f"Loaded '{nm}': {len(df):,} rows, {df.shape[1]} columns.")
        except FileError as e:
            st.error(str(e)); seen.add(sig)
    load_sample_buttons("up")
    ds = st.session_state.datasets
    if not ds:
        return
    st.divider()
    name = st.selectbox("Manage dataset", list(ds), key="manage_sel")
    e = ds[name]; df = e["df"]
    t1, t2, t3 = st.tabs(["Preview", "Column info", "Manage"])
    with t1:
        st.caption(f"{len(df):,} rows × {df.shape[1]} columns (showing first 500)")
        show_df(df.head(500), 400)
    with t2:
        info = calc.detect_types(df)
        info["memory_kb"] = [round(df[c].memory_usage(deep=True) / 1024, 1) for c in df.columns]
        show_df(info)
    with t3:
        c1, c2 = st.columns(2)
        with c1:
            new = st.text_input("Rename dataset", value=name, key=f"ren_{name}")
            if st.button("Rename") and new.strip() and new != name:
                if new in ds: st.error("A dataset with that name already exists.")
                else:
                    ds[new] = ds.pop(name); st.session_state["active_ds"] = new; log(f"Renamed '{name}' to '{new}'"); st.rerun()
        with c2:
            st.download_button("⬇ Download original (CSV)", to_csv_bytes(e["original"]), f"{name}_original.csv", "text/csv")
            if st.button("🗑 Delete dataset", type="primary"):
                del ds[name]; log(f"Deleted dataset '{name}'"); st.rerun()
