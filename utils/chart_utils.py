"""Plotly chart builders shared by all modules."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.calculations import numeric_cols

CHART_TYPES = ["Bar", "Line", "Area", "Pie", "Donut", "Scatter", "Histogram", "Box", "Heatmap"]
PALETTE = px.colors.qualitative.Bold


def style(fig, title=None, dark=False):
    fig.update_layout(template="plotly_dark" if dark else "plotly_white", title=title or fig.layout.title.text,
                      margin=dict(l=10, r=10, t=50, b=10), colorway=PALETTE,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", legend_title_text="")
    return fig


def aggregate(df, x, y, agg, color=None):
    if y is None or agg == "count":
        keys = [k for k in [x, color] if k]
        return df.groupby(keys, dropna=False).size().reset_index(name="count"), "count"
    keys = [k for k in [x, color] if k]
    return df.groupby(keys, dropna=False)[y].agg(agg).reset_index(), y


def build_chart(kind, df, x=None, y=None, color=None, agg="sum", title=None, dark=False, bins=30, top_n=None):
    """Return a Plotly figure. Raises ValueError with a friendly message on invalid combinations."""
    if df is None or df.empty:
        raise ValueError("No data to plot.")
    color = color or None
    if kind in ("Bar", "Line", "Area", "Pie", "Donut"):
        if x is None: raise ValueError("Choose an X / category column.")
        if y is not None and agg != "count" and not pd.api.types.is_numeric_dtype(df[y]):
            raise ValueError(f"'{y}' must be numeric for aggregation '{agg}'.")
        d, yv = aggregate(df, x, y, agg, color if kind in ("Bar", "Line", "Area") else None)
        if kind in ("Line", "Area"): d = d.sort_values(x)
        if top_n and kind in ("Bar", "Pie", "Donut"): d = d.sort_values(yv, ascending=False).head(top_n)
        if kind == "Bar": fig = px.bar(d, x=x, y=yv, color=color)
        elif kind == "Line": fig = px.line(d, x=x, y=yv, color=color, markers=True)
        elif kind == "Area": fig = px.area(d, x=x, y=yv, color=color)
        else: fig = px.pie(d, names=x, values=yv, hole=.45 if kind == "Donut" else 0)
    elif kind == "Scatter":
        if not x or not y: raise ValueError("Scatter needs X and Y numeric columns.")
        fig = px.scatter(df, x=x, y=y, color=color, opacity=.7)
    elif kind == "Histogram":
        if not x: raise ValueError("Choose a column.")
        fig = px.histogram(df, x=x, nbins=bins, color=color)
    elif kind == "Box":
        if not y and not x: raise ValueError("Choose a numeric column.")
        fig = px.box(df, x=x if y else None, y=y or x, color=color)
    elif kind == "Heatmap":
        n = numeric_cols(df)
        if len(n) < 2: raise ValueError("Heatmap needs at least two numeric columns.")
        fig = px.imshow(df[n].corr(), text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
    else:
        raise ValueError(f"Unknown chart type '{kind}'.")
    return style(fig, title, dark)


def correlation_heatmap(df, dark=False):
    return build_chart("Heatmap", df, title="Correlation matrix", dark=dark)


def fig_html(fig) -> str:
    return fig.to_html(full_html=False, include_plotlyjs="cdn")
