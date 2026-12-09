import streamlit as st
import pandas as pd
from utils import calculations as calc
from utils.state import page_header, show_df, add_dataset, empty_state


def _save(df, label):
    nm = st.text_input("Save result as new dataset", value=label, key=f"nm_{label}")
    st.caption(f"Result: {len(df):,} rows × {df.shape[1]} columns"); show_df(df.head(100), 260)
    if st.button("💾 Save as dataset", key=f"sv_{label}"):
        n = add_dataset(nm, df, "transformation"); st.success(f"Saved as '{n}'.")


def render():
    page_header("Data Transformation", "Combine, reshape and enrich datasets. Results are saved as new datasets; sources stay untouched.")
    ds = st.session_state.datasets
    if not ds: empty_state(); return
    names = list(ds)
    tabs = st.tabs(["Merge / Join", "Append", "Split column", "Combine columns", "Pivot", "Unpivot", "Group & aggregate", "Date parts", "Calculated column"])
    try:
        with tabs[0]:
            a, b = st.columns(2); l = a.selectbox("Left", names, key="jl"); r = b.selectbox("Right", names, index=min(1, len(names) - 1), key="jr")
            L, R = ds[l]["df"], ds[r]["df"]; common = [c for c in L.columns if c in R.columns]
            keys = st.multiselect("Join keys (same name in both)", common); how = st.selectbox("Join type", ["inner", "left", "right", "outer"])
            if keys: _save(L.merge(R, on=keys, how=how, suffixes=("", "_right")), f"{l}_{how}_{r}")
            else: st.info("Choose at least one key column present in both datasets.")
        with tabs[1]:
            sel = st.multiselect("Datasets to append (stacked vertically)", names, key="ap")
            if len(sel) >= 2: _save(pd.concat([ds[n]["df"] for n in sel], ignore_index=True), "appended")
        with tabs[2]:
            n = st.selectbox("Dataset", names, key="sp_d"); df = ds[n]["df"]; c = st.selectbox("Column", df.columns, key="sp_c"); sep = st.text_input("Separator", " ", key="sp_s")
            if sep:
                parts = df[c].astype("string").str.split(sep, expand=True); parts.columns = [f"{c}_{i + 1}" for i in range(parts.shape[1])]
                _save(pd.concat([df, parts], axis=1), f"{n}_split")
        with tabs[3]:
            n = st.selectbox("Dataset", names, key="cb_d"); df = ds[n]["df"]; cs = st.multiselect("Columns", df.columns, key="cb_c"); sep = st.text_input("Separator", " ", key="cb_s"); new = st.text_input("New column", "combined")
            if len(cs) >= 2 and new: out = df.copy(); out[new] = out[cs].astype(str).agg(sep.join, axis=1); _save(out, f"{n}_combined")
        with tabs[4]:
            n = st.selectbox("Dataset", names, key="pv_d"); df = ds[n]["df"]; idx = st.multiselect("Rows", df.columns, key="pv_i"); col = st.selectbox("Columns", ["(none)"] + list(df.columns), key="pv_c")
            vals = st.selectbox("Values", calc.numeric_cols(df) or list(df.columns), key="pv_v"); fn = st.selectbox("Function", ["sum", "mean", "count", "min", "max"], key="pv_f")
            if idx: _save(df.pivot_table(index=idx, columns=None if col == "(none)" else col, values=vals, aggfunc=fn).reset_index(), f"{n}_pivot")
        with tabs[5]:
            n = st.selectbox("Dataset", names, key="up_d"); df = ds[n]["df"]; ids = st.multiselect("Keep as identifiers", df.columns, key="up_i"); vs = st.multiselect("Columns to unpivot", [c for c in df.columns if c not in ids], key="up_v")
            if vs: _save(df.melt(id_vars=ids, value_vars=vs, var_name="variable", value_name="value"), f"{n}_long")
        with tabs[6]:
            n = st.selectbox("Dataset", names, key="ga_d"); df = ds[n]["df"]; g = st.multiselect("Group by", df.columns, key="ga_g"); v = st.multiselect("Aggregate columns", calc.numeric_cols(df), key="ga_v")
            fns = st.multiselect("Functions", ["sum", "mean", "median", "min", "max", "count", "std"], ["sum"], key="ga_f")
            if g and v and fns: o = df.groupby(g)[v].agg(fns); o.columns = ["_".join(c) for c in o.columns]; _save(o.reset_index(), f"{n}_grouped")
        with tabs[7]:
            n = st.selectbox("Dataset", names, key="dt_d"); df = ds[n]["df"]; dc = calc.datetime_cols(df)
            if not dc: st.info("No date columns detected.")
            else:
                c = st.selectbox("Date column", dc, key="dt_c"); parts = st.multiselect("Extract", ["year", "quarter", "month", "month_name", "day", "weekday", "week"], ["year", "month"], key="dt_p")
                out = df.copy(); d = calc.as_datetime(out[c])
                for p in parts:
                    out[f"{c}_{p}"] = {"year": d.dt.year, "quarter": d.dt.quarter, "month": d.dt.month, "month_name": d.dt.month_name(), "day": d.dt.day,
                                       "weekday": d.dt.day_name(), "week": d.dt.isocalendar().week.astype("Int64")}[p]
                if parts: _save(out, f"{n}_dates")
        with tabs[8]:
            n = st.selectbox("Dataset", names, key="cc_d"); df = ds[n]["df"]; new = st.text_input("New column name", "new_column")
            st.caption("Use column names in backticks if they contain spaces. Examples: `revenue - cost`, `units * unit_price`, `revenue / units`, `age > 40`")
            f = st.text_input("Formula", key="cc_f")
            if f and new:
                out = df.copy(); out[new] = out.eval(f); _save(out, f"{n}_calc")
    except Exception as ex:
        st.error(f"Transformation failed: {ex}")
