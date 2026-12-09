import streamlit as st
from utils import reports, calculations as calc
from utils.chart_utils import build_chart, fig_html
from utils.file_handler import to_csv_bytes
from utils.state import select_dataset, page_header, log


def render():
    page_header("Report Generator", "Professional reports from your analysis in PDF, Excel, HTML and CSV")
    name, e = select_dataset()
    if not e: return
    df = e["df"]
    hist = [h.split(" - ", 1)[-1] for h in e["history"]]
    if st.button("📝 Generate report", type="primary") or st.session_state.get("_rep_for") == name:
        with st.spinner("Building report..."):
            rep = reports.build_report(name, df, hist)
            figs = []
            nums, cats = calc.numeric_cols(df), calc.categorical_cols(df, 30)
            try:
                if nums: figs.append(fig_html(build_chart("Histogram", df, x=nums[0], title=f"Distribution of {nums[0]}")))
                v = calc.default_value_col(df)
                if cats and v: figs.append(fig_html(build_chart("Bar", df, x=cats[0], y=v, agg="sum", title=f"{v} by {cats[0]}")))
                if len(nums) > 1: figs.append(fig_html(build_chart("Heatmap", df, title="Correlation matrix")))
            except Exception: pass
        st.session_state["_rep_for"] = name; log(f"Generated report for '{name}'")
        st.success("Report ready.")
        a, b, c, d = st.columns(4)
        a.download_button("⬇ PDF", reports.to_pdf(rep), f"{name}_report.pdf", "application/pdf")
        b.download_button("⬇ Excel", reports.to_excel(rep, df), f"{name}_report.xlsx")
        c.download_button("⬇ HTML (with charts)", reports.to_html(rep, figs), f"{name}_report.html", "text/html")
        d.download_button("⬇ CSV (cleaned data)", to_csv_bytes(df), f"{name}_cleaned.csv", "text/csv")
        st.divider()
        st.header("Executive summary"); st.write(rep["summary"])
        st.subheader(f"Data quality ({rep['quality_score']}/100)"); [st.markdown(f"- {t}") for t in rep["quality"]]
        st.subheader("Cleaning operations"); [st.markdown(f"- {t}") for t in rep["cleaning"]]
        st.subheader("Key findings"); [st.markdown(f"- {t}") for t in rep["findings"]]
        st.subheader("Recommendations"); [st.markdown(f"- {t}") for t in rep["recommendations"]]
        st.subheader("Conclusion"); st.write(rep["conclusion"])
    else:
        st.info("Click **Generate report** to analyse the current (cleaned) version of the dataset.")
