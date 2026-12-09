"""Report content builder and exporters (HTML, PDF, Excel, CSV)."""
import html
from datetime import datetime
from io import BytesIO
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from utils import calculations as calc
from utils.file_handler import to_excel_bytes


def build_report(name: str, df: pd.DataFrame, history: list | None = None, original: pd.DataFrame | None = None) -> dict:
    q = calc.quality_report(df)
    stats = calc.describe_numeric(df)
    find = calc.insights(df)
    bi = calc.bi_findings(df)
    kpis = [(t) for k, t in bi if k == "KPI"]
    recs = [t for k, t in bi if k == "Recommendation"]
    bi_find = [t for k, t in bi if k == "Finding"]
    summary = (f"This report analyses '{name}' ({q['rows']:,} rows, {q['cols']} columns). "
               f"Data quality score: {q['score']}/100. " + (find[1] if len(find) > 1 else ""))
    conclusion = ("The dataset is " + ("in good condition" if q["score"] >= 85 else "usable after cleaning" if q["score"] >= 65 else "in need of significant cleaning")
                  + f" (score {q['score']}/100). " + (f"{len(recs)} recommendation(s) were derived from the data." if recs else "No strong recommendations were derived."))
    cleaning = list(history or []) or ["No cleaning operations were applied."]
    return {"title": f"Data Analysis Report: {name}", "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "summary": summary, "overview": {"Rows": f"{q['rows']:,}", "Columns": q["cols"],
                                              "Numeric columns": len(calc.numeric_cols(df)), "Missing cells": f"{q['missing']:,}",
                                              "Duplicate rows": f"{q['duplicate_rows']:,}"},
            "quality": calc.quality_issues_text(q), "quality_score": q["score"], "cleaning": cleaning,
            "stats": stats.round(3).reset_index() if not stats.empty else pd.DataFrame(),
            "kpis": kpis, "findings": find + bi_find, "insights": bi_find, "recommendations": recs or ["No recommendations available."],
            "conclusion": conclusion, "preview": df.head(10)}


def to_html(rep: dict, figures_html: list | None = None) -> bytes:
    e = html.escape
    li = lambda items: "<ul>" + "".join(f"<li>{e(str(i))}</li>" for i in items) + "</ul>"
    parts = [f"<h1>{e(rep['title'])}</h1><p class='m'>Generated {rep['generated']}</p>",
             f"<h2>Executive Summary</h2><p>{e(rep['summary'])}</p>",
             "<h2>Dataset Overview</h2><table>" + "".join(f"<tr><th>{e(k)}</th><td>{e(str(v))}</td></tr>" for k, v in rep["overview"].items()) + "</table>",
             f"<h2>Data Quality Assessment (score {rep['quality_score']}/100)</h2>" + li(rep["quality"]),
             "<h2>Cleaning Operations</h2>" + li(rep["cleaning"]),
             "<h2>Statistical Analysis</h2>" + (rep["stats"].to_html(index=False, border=0) if not rep["stats"].empty else "<p>No numeric columns.</p>"),
             "<h2>KPI Summary</h2>" + li(rep["kpis"] or ["No KPIs detected."])]
    if figures_html:
        parts.append("<h2>Charts</h2>" + "".join(figures_html))
    parts += ["<h2>Key Findings</h2>" + li(rep["findings"]), "<h2>Recommendations</h2>" + li(rep["recommendations"]),
              f"<h2>Conclusion</h2><p>{e(rep['conclusion'])}</p>"]
    css = ("body{font-family:Segoe UI,Arial,sans-serif;max-width:960px;margin:2rem auto;color:#1B2430;line-height:1.55}"
           "h1{color:#4F46E5}h2{border-bottom:2px solid #E3E8EF;padding-bottom:.2rem;margin-top:2rem}.m{color:#6B7785}"
           "table{border-collapse:collapse;font-size:.85rem;display:block;overflow-x:auto}th,td{padding:4px 10px;border-bottom:1px solid #E3E8EF;text-align:left}")
    return f"<!doctype html><html><head><meta charset='utf-8'><title>{e(rep['title'])}</title><style>{css}</style></head><body>{''.join(parts)}</body></html>".encode("utf-8")


def to_pdf(rep: dict) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm, title=rep["title"])
    ss = getSampleStyleSheet()
    esc = lambda s: html.escape(str(s))
    story = [Paragraph(esc(rep["title"]), ss["Title"]), Paragraph(f"Generated {rep['generated']}", ss["Normal"]), Spacer(1, 12)]

    def section(title, items=None, text=None):
        story.append(Paragraph(title, ss["Heading2"]))
        if text: story.append(Paragraph(esc(text), ss["BodyText"]))
        for i in items or []: story.append(Paragraph("&bull; " + esc(i), ss["BodyText"]))
        story.append(Spacer(1, 8))

    def table(data, widths=None):
        t = Table(data, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("FONTSIZE", (0, 0), (-1, -1), 7), ("GRID", (0, 0), (-1, -1), .25, colors.lightgrey),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F8FB")])]))
        story.append(t); story.append(Spacer(1, 8))

    section("Executive Summary", text=rep["summary"])
    story.append(Paragraph("Dataset Overview", ss["Heading2"]))
    table([["Metric", "Value"]] + [[k, str(v)] for k, v in rep["overview"].items()], [6 * cm, 6 * cm])
    section(f"Data Quality Assessment (score {rep['quality_score']}/100)", rep["quality"])
    section("Cleaning Operations", rep["cleaning"])
    story.append(Paragraph("Statistical Analysis", ss["Heading2"]))
    st = rep["stats"]
    if not st.empty:
        cols = ["column", "count", "mean", "median", "min", "max", "std"]
        table([cols] + [[(f"{r[c]:,.2f}" if c != "column" else str(r[c])[:18]) for c in cols] for _, r in st.iterrows()])
    section("KPI Summary", rep["kpis"] or ["No KPIs detected."])
    section("Key Findings", rep["findings"])
    section("Recommendations", rep["recommendations"])
    section("Conclusion", text=rep["conclusion"])
    doc.build(story)
    return buf.getvalue()


def to_excel(rep: dict, df: pd.DataFrame) -> bytes:
    overview = pd.DataFrame({"Metric": list(rep["overview"]), "Value": [str(v) for v in rep["overview"].values()]})
    text = pd.DataFrame({"Section": ["Summary"] + ["Quality"] * len(rep["quality"]) + ["Finding"] * len(rep["findings"]) + ["Recommendation"] * len(rep["recommendations"]) + ["Conclusion"],
                         "Text": [rep["summary"]] + rep["quality"] + rep["findings"] + rep["recommendations"] + [rep["conclusion"]]})
    sheets = {"Overview": overview, "Insights": text, "Statistics": rep["stats"] if not rep["stats"].empty else pd.DataFrame({"note": ["no numeric columns"]}),
              "Data": df.head(100000)}
    return to_excel_bytes(sheets)
