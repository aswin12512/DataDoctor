# 🩺 DataDoctor — AI-Powered Data Analytics Studio

An end-to-end analytics app built with **Python + Streamlit**: upload → quality check → clean → explore → visualize → SQL → AI insights → BI → reports. 100% free and open source, and all data stays on your machine.

> 📸 **Screenshots:** add images to `assets/` and link them here
> `![Dashboard](assets/dashboard.png)` · `![SQL Lab](assets/sql_lab.png)` · `![AI Assistant](assets/assistant.png)`

## Features
| Module | Highlights |
|---|---|
| Dashboard | Dataset/row/column counts, quality score, missing & duplicate totals, recent activity and projects, quick links |
| Data Upload | CSV / XLSX / XLS / JSON, multi-file drag & drop, encoding fallback, validation, rename / delete / download original |
| Data Quality | Missing, duplicate rows & columns, empty/constant columns, whitespace, type & date problems, outliers (IQR), inconsistent categories, 0–100 score |
| Data Cleaning | 10 operations, live before/after preview, **undo**, **reset**, full history, one-click auto-clean |
| EDA | Mean, median, mode, min/max, sum, std, variance, quartiles, percentiles, skew, kurtosis, correlation, normality test, histograms, box & scatter plots |
| Visualization Studio | Bar, line, area, pie, donut, scatter, histogram, box, heatmap; filters, custom titles, HTML/PNG export |
| SQL Query Lab | DuckDB, read-only sandbox (single SELECT/WITH only), JOINs, CTEs, window functions, saved queries, samples, CSV export |
| AI Assistant | Rule-based analyst (no API key). Every number is computed from your data. Optional OpenAI-compatible endpoint, off by default, sends summaries only |
| Business Intelligence | KPIs, performance by dimension, monthly/yearly growth, YoY, customer segments, retention, churn drivers, auto-generated recommendations |
| Transformation | Join, append, split/combine columns, pivot, unpivot, group & aggregate, date parts, calculated columns |
| Report Generator | PDF, Excel, HTML (with charts), CSV |
| Project Workspace | Save/reopen projects (datasets, history, queries, charts, notes), ZIP export |
| Settings | Light/dark theme, privacy info, limits, clear/reset data |

## Quick start (Windows)
```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
Optional: `pip install kaleido` for PNG chart export. Regenerate sample data: `python generate_samples.py`.

## Tests
```bat
python -m unittest discover -s tests -v
```
Covers upload (CSV/Excel/JSON), quality detection, cleaning, statistics, assistant accuracy (answers are checked against pandas), SQL safety, report generation and project save/load.

## Architecture
```
app.py                 navigation, theming, error boundary
config.py              constants
modules/               one file per page (UI only)
utils/calculations.py  all analytics logic (pure pandas, UI-free, unit tested)
utils/database.py      DuckDB sandbox + SQL validator + project persistence
utils/chart_utils.py   Plotly builders        utils/reports.py  PDF/HTML/Excel
utils/file_handler.py  loading & validation   utils/state.py    session helpers
sample_data/ tests/ assets/ projects/
```
Design principle: **UI modules call pure functions**, so logic is testable without Streamlit.

## Sample datasets
`sales`, `customers`, `attendance`, `ecommerce_orders`, `manufacturing`, `churn` — synthetic (seed 42). `sales` intentionally contains missing values, duplicates, outliers and stray whitespace to demonstrate cleaning.

## Deploy free
Push to GitHub → [share.streamlit.io](https://share.streamlit.io) → select repo → main file `app.py`.

## Security
Files processed in memory · SQL limited to one read-only SELECT/WITH with file-reading functions blocked and DuckDB external access disabled · API keys held in session memory only · originals never modified.

## Known limitations
- Rule-based assistant uses keyword intent matching; unusual phrasing falls back to general findings.
- Large files (>100 MB) are rejected; `.xls` needs `xlrd`.
- PDF report is text/tables only (charts are in the HTML report).
- Projects are stored as pickles in `projects/` — only open projects you created.
- Streamlit Cloud storage is ephemeral: download project ZIPs.

## Future improvements
Forecasting, scheduled reports, database connectors, user auth, multi-page chart dashboards, richer NLP.

## License
MIT — see `LICENSE`.
