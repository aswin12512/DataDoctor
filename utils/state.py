"""Session-state helpers shared by all modules."""
from datetime import datetime
import streamlit as st
import pandas as pd


def init_state():
    d = {"datasets": {}, "activity": [], "saved_queries": {}, "saved_charts": [], "chat": [], "theme": "Light",
         "nav": "Dashboard", "project_name": "", "notes": "", "last_sql": "", "ai_cfg": {}}
    for k, v in d.items():
        st.session_state.setdefault(k, v)


def goto(page):
    st.session_state["nav"] = page


def log(msg):
    st.session_state.activity.insert(0, {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "event": msg})
    del st.session_state.activity[200:]


def is_dark():
    return st.session_state.get("theme") == "Dark"


def unique_name(name):
    base, i, ds = name, 2, st.session_state.datasets
    while name in ds:
        name = f"{base} ({i})"; i += 1
    return name


def add_dataset(name, df, source="upload"):
    name = unique_name(name)
    st.session_state.datasets[name] = {"original": df.copy(), "df": df.copy(), "history": [], "undo": [], "source": source,
                                       "added": datetime.now().strftime("%Y-%m-%d %H:%M")}
    log(f"Loaded dataset '{name}' ({len(df):,} rows x {df.shape[1]} cols)")
    return name


def commit(name, new_df, description):
    e = st.session_state.datasets[name]
    e["undo"].append(e["df"])
    del e["undo"][:-20]
    e["history"].append(f"{datetime.now():%H:%M:%S} - {description} ({len(e['df']):,} -> {len(new_df):,} rows)")
    e["df"] = new_df
    log(f"{name}: {description}")


def undo(name):
    e = st.session_state.datasets[name]
    if e["undo"]:
        e["df"] = e["undo"].pop(); e["history"].append(f"{datetime.now():%H:%M:%S} - Undo last operation"); log(f"{name}: undo")
        return True
    return False


def reset(name):
    e = st.session_state.datasets[name]
    e["df"], e["undo"] = e["original"].copy(), []
    e["history"].append(f"{datetime.now():%H:%M:%S} - Reset to original"); log(f"{name}: reset to original")


def empty_state(icon="📂", title="No dataset loaded", msg="Upload a file or load a sample dataset to get started."):
    st.markdown(f"<div class='empty'><div style='font-size:3rem'>{icon}</div><h3>{title}</h3><p>{msg}</p></div>", unsafe_allow_html=True)
    st.button("Go to Data Upload", on_click=goto, args=("Data Upload",), key=f"empty_{title}")


def select_dataset(key="ds_sel", label="Dataset"):
    """Dataset picker. Returns (name, entry) or (None, None) after showing an empty state."""
    ds = st.session_state.datasets
    if not ds:
        empty_state(); return None, None
    names = list(ds)
    cur = st.session_state.get("active_ds")
    idx = names.index(cur) if cur in names else 0
    name = st.selectbox(label, names, index=idx, key=key)
    st.session_state["active_ds"] = name
    return name, ds[name]


def kpi(label, value, sub=""):
    st.markdown(f"<div class='kpi'><div class='kl'>{label}</div><div class='kv'>{value}</div><div class='ks'>{sub}</div></div>", unsafe_allow_html=True)


def kpi_row(items):
    for col, it in zip(st.columns(len(items)), items):
        with col: kpi(*it)


def show_df(df, height=None):
    kwargs = {"width": "stretch", "hide_index": True}
    if height is not None:
        kwargs["height"] = height
    st.dataframe(df, **kwargs)


def show_fig(fig, key=None):
    st.plotly_chart(fig, width="stretch", key=key)


def page_header(title, sub=""):
    st.markdown(f"<h1 class='ph'>{title}</h1><p class='ps'>{sub}</p>", unsafe_allow_html=True)


def tables_dict():
    return {n: e["df"] for n, e in st.session_state.datasets.items()}
