import streamlit as st
import pandas as pd
from utils import calculations as calc
from utils.state import select_dataset, page_header, commit, undo, reset, show_df, kpi_row

OPS = ["Auto-clean (one click)", "Remove duplicates", "Remove blank rows", "Handle missing values", "Drop columns", "Rename column",
       "Change data type", "Standardize text", "Handle outliers", "Filter records"]


def _build(op, df):
    """Return (new_df, description) for the chosen operation, or (None, msg) when inputs are incomplete."""
    cols = list(df.columns)
    if op.startswith("Auto"):
        new, log = calc.auto_clean(df); return new, "Auto-clean: " + ("; ".join(log) or "nothing to fix")
    if op == "Remove duplicates":
        sub = st.multiselect("Consider only these columns (empty = all)", cols); keep = st.selectbox("Keep", ["first", "last"])
        return calc.remove_duplicates(df, sub, keep), f"Removed duplicates (keep {keep})"
    if op == "Remove blank rows":
        new = calc.remove_blank_rows(df); return calc.drop_empty_columns(new) if st.checkbox("Also drop empty columns") else new, "Removed blank rows"
    if op == "Handle missing values":
        sel = st.multiselect("Columns", [c for c in cols if df[c].isna().any()]); method = st.selectbox("Method", ["mean", "median", "mode", "forward fill", "backward fill", "custom value", "drop rows"])
        val = st.text_input("Custom value") if method == "custom value" else None
        if not sel: return None, "Select at least one column."
        return calc.fill_missing(df, sel, method, val), f"Missing values ({method}) in {', '.join(sel)}"
    if op == "Drop columns":
        sel = st.multiselect("Columns to remove", cols)
        return (df.drop(columns=sel), f"Dropped columns {', '.join(sel)}") if sel else (None, "Select columns.")
    if op == "Rename column":
        c = st.selectbox("Column", cols); n = st.text_input("New name")
        if not n.strip(): return None, "Enter a new name."
        if n in df.columns: return None, "That column name already exists."
        return df.rename(columns={c: n.strip()}), f"Renamed '{c}' to '{n.strip()}'"
    if op == "Change data type":
        c = st.selectbox("Column", cols); t = st.selectbox("Convert to", ["number", "integer", "text", "date", "category", "boolean"])
        return calc.change_dtype(df, c, t), f"Converted '{c}' to {t}"
    if op == "Standardize text":
        sel = st.multiselect("Text columns", [c for c in cols if not pd.api.types.is_numeric_dtype(df[c])]); case = st.selectbox("Case", ["lower", "upper", "title", "none"])
        return (calc.standardize_text(df, sel, case), f"Standardized text ({case}, trimmed) in {', '.join(sel)}") if sel else (None, "Select columns.")
    if op == "Handle outliers":
        nums = calc.numeric_cols(df)
        if not nums: return None, "No numeric columns."
        c = st.selectbox("Column", nums); a = st.selectbox("Action", ["cap", "remove", "set to NaN"]); f = st.slider("IQR factor", 1.0, 3.0, 1.5, .1)
        new, n = calc.handle_outliers(df, c, a, f); return new, f"Outliers in '{c}': {a} ({n} affected)"
    if op == "Filter records":
        c = st.selectbox("Column", cols); o = st.selectbox("Operator", ["==", "!=", ">", ">=", "<", "<=", "contains"]); v = st.text_input("Value")
        if v == "": return None, "Enter a value."
        return calc.filter_records(df, c, o, v), f"Filtered {c} {o} {v}"


def render():
    page_header("Data Cleaning", "Preview every change, then apply. Undo or reset at any time.")
    name, e = select_dataset()
    if not e: return
    df = e["df"]
    left, right = st.columns([1, 1.4])
    with left:
        op = st.selectbox("Operation", OPS)
        try:
            new, desc = _build(op, df)
        except Exception as ex:
            new, desc = None, f"Cannot apply: {ex}"
        if new is None:
            st.info(desc)
        else:
            st.caption(desc)
            if st.button("✅ Apply", type="primary", key="apply"):
                commit(name, new, desc); st.success("Applied."); st.rerun()
        c1, c2 = st.columns(2)
        with c1:
            if st.button("↩ Undo", disabled=not e["undo"]): undo(name); st.rerun()
        with c2:
            if st.button("⟲ Reset to original"): reset(name); st.rerun()
    with right:
        st.subheader("Before vs after")
        if new is not None:
            b, a = df, new
            kpi_row([("Rows", f"{len(a):,}", f"was {len(b):,}"), ("Columns", a.shape[1], f"was {b.shape[1]}"),
                     ("Missing", f"{int(a.isna().sum().sum()):,}", f"was {int(b.isna().sum().sum()):,}"), ("Duplicates", f"{int(a.duplicated().sum()):,}", f"was {int(b.duplicated().sum()):,}")])
            st.caption("Preview of result"); show_df(a.head(100), 300)
        else:
            st.caption("Current data"); show_df(df.head(100), 300)
    st.subheader("Cleaning history")
    if e["history"]: [st.markdown(f"- {h}") for h in e["history"]]
    else: st.caption("No operations applied yet.")
