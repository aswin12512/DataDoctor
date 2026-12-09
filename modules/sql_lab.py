import time
import streamlit as st
from utils import calculations as calc
from utils.database import run_query, safe_table_name, validate_sql, SQLSafetyError
from utils.file_handler import to_csv_bytes
from utils.state import select_dataset, page_header, show_df, tables_dict, log, empty_state


def samples(table, df):
    nums, cats = calc.numeric_cols(df), calc.categorical_cols(df, 30)
    n, c = (calc.default_value_col(df) or (nums[0] if nums else None)), (cats[0] if cats else None)
    s = {"Preview rows": f'SELECT * FROM "{table}" LIMIT 20', "Row count": f'SELECT COUNT(*) AS rows FROM "{table}"'}
    if n and c:
        s["Group by + aggregate"] = f'SELECT "{c}", COUNT(*) AS n, SUM("{n}") AS total, AVG("{n}") AS average\nFROM "{table}"\nGROUP BY "{c}"\nORDER BY total DESC'
        s["RANK / DENSE_RANK / ROW_NUMBER"] = (f'SELECT "{c}", SUM("{n}") AS total,\n  RANK() OVER (ORDER BY SUM("{n}") DESC) AS rnk,\n  DENSE_RANK() OVER (ORDER BY SUM("{n}") DESC) AS dense_rnk,\n'
                                               f'  ROW_NUMBER() OVER (ORDER BY SUM("{n}") DESC) AS row_num\nFROM "{table}"\nGROUP BY "{c}"')
        s["CTE + CASE"] = (f'WITH totals AS (\n  SELECT "{c}" AS grp, SUM("{n}") AS total FROM "{table}" GROUP BY 1\n)\nSELECT grp, total,\n  CASE WHEN total > (SELECT AVG(total) FROM totals) THEN \'Above average\' ELSE \'Below average\' END AS performance\nFROM totals ORDER BY total DESC')
        s["Subquery"] = f'SELECT * FROM "{table}"\nWHERE "{n}" > (SELECT AVG("{n}") FROM "{table}")\nLIMIT 50'
        s["LAG / LEAD"] = (f'SELECT "{c}", total,\n  LAG(total) OVER (ORDER BY total) AS prev_total,\n  LEAD(total) OVER (ORDER BY total) AS next_total\nFROM (SELECT "{c}", SUM("{n}") AS total FROM "{table}" GROUP BY 1)')
    return s


def render():
    page_header("SQL Query Lab", "DuckDB engine · read-only sandbox · runs entirely on your machine")
    ds = st.session_state.datasets
    if not ds: empty_state(); return
    tbls = {safe_table_name(n): n for n in ds}
    with st.expander("Available tables and columns", expanded=False):
        for t, n in tbls.items(): st.markdown(f"**{t}** — " + ", ".join(f"`{c}`" for c in ds[n]["df"].columns))
    first = list(tbls)[0]
    smp = samples(first, ds[tbls[first]]["df"])
    c1, c2 = st.columns([3, 1.2])
    with c2:
        pick = st.selectbox("Sample queries", ["(choose)"] + list(smp))
        if pick != "(choose)" and st.button("Load sample"): st.session_state.sql_text = smp[pick]; st.rerun()
        saved = st.session_state.saved_queries
        sp = st.selectbox("Saved queries", ["(choose)"] + list(saved))
        if sp != "(choose)" and st.button("Load saved"): st.session_state.sql_text = saved[sp]; st.rerun()
    with c1:
        st.session_state.setdefault("sql_text", smp["Preview rows"])
        sql = st.text_area("SQL", key="sql_text", height=200)
    a, b, _ = st.columns([1, 2, 3])
    run = a.button("▶ Run query", type="primary")
    qn = b.text_input("Save as", placeholder="query name", label_visibility="collapsed")
    if qn and st.button("💾 Save query"):
        saved[qn] = sql; log(f"Saved query '{qn}'"); st.success("Saved.")
    if run:
        try:
            validate_sql(sql)
            t0 = time.perf_counter()
            with st.spinner("Running..."): res = run_query(sql, tables_dict())
            st.session_state.sql_result = (res, time.perf_counter() - t0); log("Ran SQL query")
        except SQLSafetyError as ex:
            st.session_state.sql_result = None; st.error(f"🔒 Blocked: {ex}")
        except ImportError:
            st.error("DuckDB is not installed. Run `pip install duckdb`.")
        except Exception as ex:
            st.session_state.sql_result = None; st.error(f"SQL error: {ex}")
    r = st.session_state.get("sql_result")
    if r:
        res, secs = r
        st.success(f"{len(res):,} rows × {res.shape[1]} columns in {secs * 1000:.0f} ms")
        show_df(res, 400)
        st.download_button("⬇ Export results (CSV)", to_csv_bytes(res), "query_results.csv", "text/csv")
