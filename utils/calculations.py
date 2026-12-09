"""Pure-pandas analytics: quality, cleaning, statistics, BI and the rule-based assistant.
Every number returned here is computed from the dataset; nothing is invented."""
import re
import warnings
import numpy as np
import pandas as pd
from scipy import stats as sps


# ---------------------------------------------------------------- types
def col_kind(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s):
        return "boolean"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "datetime"
    if pd.api.types.is_numeric_dtype(s):
        return "numeric"
    nn = s.dropna().astype(str).str.strip()
    nn = nn[nn != ""]
    if nn.empty:
        return "empty"
    if set(nn.str.lower().unique()) <= {"true", "false", "yes", "no"}:
        return "boolean"
    if nn.str.fullmatch(r"-?\d+(\.\d+)?").mean() > 0.9:
        return "numeric-as-text"
    sample = nn.head(200)
    if sample.str.contains(r"[-/]\d|\d[-/]|\d{4}", regex=True).mean() > 0.8:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if pd.to_datetime(sample, errors="coerce").notna().mean() > 0.8:
                return "datetime-as-text"
    if nn.nunique() / max(len(nn), 1) > 0.5 and nn.str.len().mean() > 30:
        return "text"
    return "categorical"


def detect_types(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for c in df.columns:
        s = df[c]
        rows.append({"column": c, "dtype": str(s.dtype), "detected": col_kind(s),
                     "missing": int(s.isna().sum()), "unique": int(s.nunique(dropna=True))})
    return pd.DataFrame(rows)


def cols_of(df, kinds):
    return [c for c in df.columns if col_kind(df[c]) in kinds]


def numeric_cols(df):
    return [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])]


def categorical_cols(df, max_unique=50):
    return [c for c in cols_of(df, {"categorical", "boolean"}) if 1 < df[c].nunique() <= max_unique]


def datetime_cols(df):
    out = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
    return out + cols_of(df, {"datetime-as-text"})


def as_datetime(s: pd.Series) -> pd.Series:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return pd.to_datetime(s, errors="coerce")


# ---------------------------------------------------------------- quality
def outlier_counts(df: pd.DataFrame) -> dict:
    out = {}
    for c in numeric_cols(df):
        s = df[c].dropna()
        if len(s) < 4:
            continue
        q1, q3 = s.quantile([.25, .75])
        iqr = q3 - q1
        if iqr == 0:
            continue
        n = int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())
        if n:
            out[c] = n
    return out


def inconsistent_categories(df: pd.DataFrame) -> dict:
    """Values that differ only by case/spacing, e.g. 'North' vs 'north '."""
    res = {}
    for c in cols_of(df, {"categorical"}):
        s = df[c].dropna().astype(str)
        groups = {}
        for v in s.unique():
            groups.setdefault(re.sub(r"\s+", " ", v.strip().lower()), []).append(v)
        bad = [v for v in groups.values() if len(v) > 1]
        if bad:
            res[c] = bad
    return res


def quality_report(df: pd.DataFrame) -> dict:
    n_rows, n_cols = df.shape
    cells = max(n_rows * n_cols, 1)
    missing = int(df.isna().sum().sum())
    dup_rows = int(df.duplicated().sum())
    dup_cols, seen = [], []
    for c in df.columns:
        if any(df[c].equals(df[o]) for o in seen):
            dup_cols.append(c)
        else:
            seen.append(c)
    empty_rows = int(df.isna().all(axis=1).sum())
    empty_cols = [c for c in df.columns if df[c].isna().all()]
    constant = [c for c in df.columns if df[c].nunique(dropna=True) == 1 and c not in empty_cols]
    ws, bad_types, bad_dates = [], [], []
    for c in df.columns:
        s = df[c]
        if not (pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s)):
            continue
        t = s.dropna().astype(str)
        if (t != t.str.strip()).any():
            ws.append(c)
        k = col_kind(s)
        if k == "numeric-as-text":
            bad_types.append((c, "numbers stored as text"))
        elif k == "datetime-as-text":
            bad_types.append((c, "dates stored as text"))
            d = as_datetime(s)
            bad_dates.append((c, int((d.isna() & s.notna()).sum())))
    bad_dates = [(c, n) for c, n in bad_dates if n]
    outl = outlier_counts(df)
    incons = inconsistent_categories(df)
    # score: weighted penalties, bounded 0-100
    pen = (missing / cells) * 40 + (dup_rows / max(n_rows, 1)) * 20 + len(dup_cols) / max(n_cols, 1) * 5 \
        + len(empty_cols) / max(n_cols, 1) * 10 + len(constant) / max(n_cols, 1) * 3 \
        + len(ws) / max(n_cols, 1) * 5 + len(bad_types) / max(n_cols, 1) * 5 + len(incons) / max(n_cols, 1) * 5 \
        + min(sum(outl.values()) / cells, 0.05) * 40
    return {"rows": n_rows, "cols": n_cols, "missing": missing, "missing_pct": missing / cells * 100,
            "missing_by_col": df.isna().sum()[lambda x: x > 0].to_dict(),
            "duplicate_rows": dup_rows, "duplicate_cols": dup_cols, "empty_rows": empty_rows,
            "empty_cols": empty_cols, "constant_cols": constant, "whitespace_cols": ws,
            "type_issues": bad_types, "invalid_dates": bad_dates, "outliers": outl,
            "inconsistent_categories": incons, "score": round(max(0.0, 100 - pen), 1)}


def quality_issues_text(rep: dict) -> list:
    out = []
    if rep["missing"]: out.append(f"{rep['missing']:,} missing values ({rep['missing_pct']:.2f}% of cells) across {len(rep['missing_by_col'])} columns.")
    if rep["duplicate_rows"]: out.append(f"{rep['duplicate_rows']:,} duplicate rows.")
    if rep["duplicate_cols"]: out.append(f"Duplicate columns: {', '.join(rep['duplicate_cols'])}.")
    if rep["empty_rows"]: out.append(f"{rep['empty_rows']:,} completely empty rows.")
    if rep["empty_cols"]: out.append(f"Empty columns: {', '.join(rep['empty_cols'])}.")
    if rep["constant_cols"]: out.append(f"Constant columns: {', '.join(rep['constant_cols'])}.")
    if rep["whitespace_cols"]: out.append(f"Leading/trailing spaces in: {', '.join(rep['whitespace_cols'])}.")
    for c, m in rep["type_issues"]: out.append(f"Column '{c}': {m}.")
    for c, n in rep["invalid_dates"]: out.append(f"Column '{c}': {n} values cannot be parsed as dates.")
    for c, n in rep["outliers"].items(): out.append(f"Column '{c}': {n} outliers (IQR rule).")
    for c, g in rep["inconsistent_categories"].items(): out.append(f"Column '{c}': inconsistent spellings, e.g. {g[0]}.")
    return out or ["No data quality issues detected."]


# ---------------------------------------------------------------- cleaning
def remove_duplicates(df, subset=None, keep="first"):
    return df.drop_duplicates(subset=subset or None, keep=keep).reset_index(drop=True)


def remove_blank_rows(df):
    return df.dropna(how="all").reset_index(drop=True)


def drop_empty_columns(df):
    return df.dropna(axis=1, how="all")


def fill_missing(df, cols, method, value=None):
    d = df.copy()
    for c in cols:
        s = d[c]
        if method == "drop rows":
            continue
        if method == "mean": d[c] = s.fillna(s.mean())
        elif method == "median": d[c] = s.fillna(s.median())
        elif method == "mode":
            m = s.mode(dropna=True); d[c] = s.fillna(m.iloc[0]) if len(m) else s
        elif method == "forward fill": d[c] = s.ffill()
        elif method == "backward fill": d[c] = s.bfill()
        elif method == "custom value":
            v = value
            if pd.api.types.is_numeric_dtype(s):
                v = pd.to_numeric(value, errors="raise")
            d[c] = s.fillna(v)
    if method == "drop rows":
        d = d.dropna(subset=cols).reset_index(drop=True)
    return d


def change_dtype(df, col, target):
    d = df.copy()
    if target == "number": d[col] = pd.to_numeric(d[col].astype(str).str.replace(r"[,$%\s]", "", regex=True), errors="coerce")
    elif target == "integer": d[col] = pd.to_numeric(d[col], errors="coerce").round().astype("Int64")
    elif target == "text": d[col] = d[col].astype("string")
    elif target == "date": d[col] = as_datetime(d[col])
    elif target == "category": d[col] = d[col].astype("category")
    elif target == "boolean":
        m = {"true": True, "yes": True, "1": True, "false": False, "no": False, "0": False}
        d[col] = d[col].astype(str).str.strip().str.lower().map(m)
    else: raise ValueError(f"Unknown type {target}")
    return d


def standardize_text(df, cols, case="lower", strip=True, collapse_spaces=True):
    d = df.copy()
    for c in cols:
        s = d[c].astype("string")
        if strip: s = s.str.strip()
        if collapse_spaces: s = s.str.replace(r"\s+", " ", regex=True)
        if case == "lower": s = s.str.lower()
        elif case == "upper": s = s.str.upper()
        elif case == "title": s = s.str.title()
        d[c] = s
    return d


def handle_outliers(df, col, action="cap", factor=1.5):
    d = df.copy()
    s = d[col]
    q1, q3 = s.quantile([.25, .75]); iqr = q3 - q1
    lo, hi = q1 - factor * iqr, q3 + factor * iqr
    mask = (s < lo) | (s > hi)
    if action == "cap": d[col] = s.clip(lo, hi)
    elif action == "remove": d = d[~mask].reset_index(drop=True)
    elif action == "set to NaN": d.loc[mask, col] = np.nan
    return d, int(mask.sum())


def filter_records(df, col, op, value):
    s = df[col]
    if pd.api.types.is_numeric_dtype(s):
        value = float(value)
    ops = {"==": s == value, "!=": s != value, ">": s > value, ">=": s >= value, "<": s < value, "<=": s <= value}
    if op in ops: return df[ops[op]].reset_index(drop=True)
    if op == "contains": return df[s.astype(str).str.contains(str(value), case=False, na=False)].reset_index(drop=True)
    raise ValueError(f"Unknown operator {op}")


def auto_clean(df):
    """One-click safe cleaning. Returns (df, list of actions)."""
    d, log = df.copy(), []
    n = len(d); d = remove_blank_rows(d)
    if len(d) != n: log.append(f"Removed {n - len(d)} blank rows")
    n = len(d); d = remove_duplicates(d)
    if len(d) != n: log.append(f"Removed {n - len(d)} duplicate rows")
    for c in list(d.columns):
        if d[c].isna().all():
            d = d.drop(columns=c); log.append(f"Dropped empty column '{c}'")
    for c in d.columns:
        if pd.api.types.is_object_dtype(d[c]) or pd.api.types.is_string_dtype(d[c]):
            t = d[c].dropna().astype(str)
            if (t != t.str.strip()).any():
                d = standardize_text(d, [c], case="none"); log.append(f"Trimmed spaces in '{c}'")
            k = col_kind(d[c])
            if k == "numeric-as-text": d = change_dtype(d, c, "number"); log.append(f"Converted '{c}' to number")
            elif k == "datetime-as-text": d = change_dtype(d, c, "date"); log.append(f"Converted '{c}' to date")
    return d, log


# ---------------------------------------------------------------- statistics
def describe_numeric(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for c in numeric_cols(df):
        s = df[c].dropna()
        if s.empty: continue
        mode = s.mode()
        rows.append({"column": c, "count": int(s.count()), "sum": s.sum(), "mean": s.mean(), "median": s.median(),
                     "mode": mode.iloc[0] if len(mode) else np.nan, "min": s.min(), "max": s.max(),
                     "std": s.std(), "variance": s.var(), "Q1": s.quantile(.25), "Q3": s.quantile(.75),
                     "skewness": s.skew(), "kurtosis": s.kurt()})
    return pd.DataFrame(rows).set_index("column") if rows else pd.DataFrame()


def percentiles(s: pd.Series, qs=(1, 5, 10, 25, 50, 75, 90, 95, 99)) -> pd.DataFrame:
    s = s.dropna()
    return pd.DataFrame({"percentile": [f"P{q}" for q in qs], "value": [np.percentile(s, q) for q in qs]})


def correlation(df, method="pearson"):
    n = numeric_cols(df)
    return df[n].corr(method=method) if len(n) > 1 else pd.DataFrame()


def top_correlations(df, k=5):
    c = correlation(df)
    if c.empty: return []
    pairs = [(a, b, c.loc[a, b]) for i, a in enumerate(c.columns) for b in c.columns[i + 1:] if pd.notna(c.loc[a, b])]
    return sorted(pairs, key=lambda x: -abs(x[2]))[:k]


def normality_test(s: pd.Series):
    s = s.dropna()
    if len(s) < 8: return None
    s = s.sample(5000, random_state=0) if len(s) > 5000 else s
    stat, p = sps.normaltest(s)
    return {"statistic": float(stat), "p_value": float(p), "normal": bool(p > 0.05)}


def frequency_table(s: pd.Series, top=20) -> pd.DataFrame:
    vc = s.value_counts(dropna=False).head(top)
    return pd.DataFrame({"value": vc.index.astype(str), "count": vc.values, "percent": (vc.values / len(s) * 100).round(2)})


# ---------------------------------------------------------------- BI helpers
VALUE_HINTS = ["revenue", "sales", "total", "amount", "profit", "price", "spend", "units", "quantity", "cost"]


def find_col(df, hints, pool=None):
    pool = pool if pool is not None else list(df.columns)
    for h in hints:
        for c in pool:
            if h in str(c).lower().replace(" ", "_"):
                return c
    return None


def default_value_col(df):
    return find_col(df, VALUE_HINTS, numeric_cols(df)) or (numeric_cols(df) or [None])[0]


def default_date_col(df):
    d = datetime_cols(df)
    return find_col(df, ["date", "time", "month"], d) or (d[0] if d else None)


def group_total(df, by, val, agg="sum"):
    return df.groupby(by, dropna=True)[val].agg(agg).sort_values(ascending=False).reset_index()


def period_series(df, date_col, val, freq="M", agg="sum"):
    d = df[[date_col, val]].copy()
    d[date_col] = as_datetime(d[date_col])
    d = d.dropna()
    out = d.set_index(date_col)[val].resample("ME" if freq == "M" else "YE").agg(agg).reset_index()
    out.columns = ["period", val]
    out["growth_%"] = out[val].pct_change() * 100
    return out


def binary_target(df):
    """Find a churn-like yes/no column. Returns (col, boolean series) or (None, None)."""
    c = find_col(df, ["churn", "attrition", "left", "cancel"])
    if c is None: return None, None
    s = df[c]
    if pd.api.types.is_bool_dtype(s): return c, s
    if pd.api.types.is_numeric_dtype(s) and set(s.dropna().unique()) <= {0, 1}: return c, s.astype(bool)
    m = s.astype(str).str.strip().str.lower().map({"yes": True, "no": False, "true": True, "false": False, "1": True, "0": False})
    return (c, m) if m.notna().mean() > .9 else (None, None)


def segment_customers(df, id_col, val_col):
    g = df.groupby(id_col)[val_col].sum()
    if g.nunique() < 3: return pd.DataFrame()
    seg = pd.qcut(g.rank(method="first"), 3, labels=["Low value", "Mid value", "High value"])
    out = g.groupby(seg, observed=True).agg(["count", "sum", "mean"]).reset_index()
    out.columns = ["segment", "customers", "total", "average"]
    out["share_of_total_%"] = out["total"] / out["total"].sum() * 100
    return out


def retention(df, id_col):
    c = df[id_col].value_counts()
    return {"customers": int(len(c)), "repeat": int((c > 1).sum()), "repeat_rate": float((c > 1).mean() * 100)}


def bi_findings(df) -> list:
    """Business findings + recommendations, each derived from real calculations."""
    out = []
    val = default_value_col(df)
    cats = categorical_cols(df, 25)
    date = default_date_col(df)
    if val:
        s = df[val].dropna()
        out.append(("KPI", f"Total {val}: {s.sum():,.2f}; average per record {s.mean():,.2f} across {len(s):,} records."))
        for c in cats[:3]:
            g = group_total(df, c, val)
            if len(g) < 2: continue
            top, bot = g.iloc[0], g.iloc[-1]
            share = top[val] / g[val].sum() * 100
            out.append(("Finding", f"'{top[c]}' leads {c} on {val} with {top[val]:,.2f} ({share:.1f}% of total); '{bot[c]}' is lowest at {bot[val]:,.2f}."))
            if share > 40:
                out.append(("Recommendation", f"{c} '{top[c]}' contributes {share:.0f}% of {val}: reduce concentration risk by growing other {c} values."))
            gap = (top[val] - bot[val]) / top[val] * 100 if top[val] else 0
            if gap > 30:
                out.append(("Recommendation", f"Investigate why {c} '{bot[c]}' trails the leader by {gap:.0f}%; share what works in '{top[c]}'."))
        if date:
            ps = period_series(df, date, val)
            if len(ps) >= 3:
                x = np.arange(len(ps)); slope = np.polyfit(x, ps[val].fillna(0), 1)[0]
                best = ps.loc[ps[val].idxmax()]
                trend = "upward" if slope > 0 else "downward"
                out.append(("Finding", f"Monthly {val} shows a {trend} trend (average change {slope:,.2f} per month); peak month {best['period']:%b %Y} at {best[val]:,.2f}."))
                out.append(("Recommendation", "Plan inventory and staffing around the peak month and review causes of the weakest months." if slope >= 0
                            else "The downward trend needs attention: review pricing, marketing and customer retention."))
    col, tgt = binary_target(df)
    if col:
        rate = tgt.mean() * 100
        out.append(("Finding", f"Overall '{col}' rate is {rate:.1f}%."))
        for c in categorical_cols(df, 10):
            if c == col: continue
            r = tgt.groupby(df[c]).mean() * 100
            if len(r) > 1 and r.max() - r.min() > 5:
                out.append(("Recommendation", f"'{col}' is highest for {c} = '{r.idxmax()}' ({r.max():.1f}% vs {r.min():.1f}% for '{r.idxmin()}'): target retention efforts there."))
                break
    return out


def insights(df) -> list:
    """General findings for the assistant & reports."""
    out, q = [], quality_report(df)
    out.append(f"The dataset has {q['rows']:,} rows and {q['cols']} columns; data quality score is {q['score']}/100.")
    if q["missing"]:
        w = max(q["missing_by_col"], key=q["missing_by_col"].get)
        out.append(f"{q['missing']:,} cells are missing; '{w}' has the most ({q['missing_by_col'][w]:,}).")
    if q["duplicate_rows"]: out.append(f"{q['duplicate_rows']:,} duplicate rows were found.")
    for a, b, r in top_correlations(df, 2):
        if abs(r) >= .5: out.append(f"'{a}' and '{b}' are {'positively' if r > 0 else 'negatively'} correlated (r = {r:.2f}).")
    for c, n in list(q["outliers"].items())[:3]: out.append(f"'{c}' contains {n} unusual values (IQR rule).")
    out += [t for k, t in bi_findings(df) if k == "Finding"][:4]
    return out


# ---------------------------------------------------------------- assistant
def _mentioned(question, cols):
    ql = question.lower().replace("_", " ")
    hits = [c for c in cols if str(c).lower().replace("_", " ") in ql]
    return sorted(hits, key=lambda c: -len(str(c)))


def answer_question(df: pd.DataFrame, question: str) -> dict:
    """Rule-based analyst. Returns {'text', 'table', 'chart'} - all numbers computed from df."""
    q = question.lower()
    nums, cats, date = numeric_cols(df), categorical_cols(df, 60), default_date_col(df)
    mv = _mentioned(question, nums)
    val = mv[0] if mv else default_value_col(df)
    mc = _mentioned(question, cats)
    res = {"text": "", "table": None, "chart": None}

    if re.search(r"unusual|outlier|anomal|strange", q):
        o = outlier_counts(df)
        if not o:
            res["text"] = "No outliers were detected using the IQR rule."
        else:
            rows = []
            for c, n in o.items():
                s = df[c].dropna(); q1, q3 = s.quantile([.25, .75]); i = q3 - q1
                rows.append({"column": c, "outliers": n, "lower_bound": q1 - 1.5 * i, "upper_bound": q3 + 1.5 * i, "max": s.max(), "min": s.min()})
            res["table"] = pd.DataFrame(rows)
            res["text"] = "Unusual values (outside 1.5 x IQR) were found in: " + ", ".join(f"{c} ({n})" for c, n in o.items()) + "."
            res["chart"] = ("box", None, list(o)[0])
    elif re.search(r"missing|quality|clean|duplicate", q):
        res["text"] = "\n".join("- " + t for t in quality_issues_text(quality_report(df)))
    elif re.search(r"trend|monthly|over time|growth|yearly|seasonal", q):
        if not date or not val:
            res["text"] = "I need a date column and a numeric column to analyse trends, and could not find both."
        else:
            ps = period_series(df, date, val, "Y" if "year" in q else "M")
            if len(ps) < 2: res["text"] = "There are not enough time periods to show a trend."
            else:
                slope = np.polyfit(np.arange(len(ps)), ps[val].fillna(0), 1)[0]
                best, worst = ps.loc[ps[val].idxmax()], ps.loc[ps[val].idxmin()]
                first, last = ps[val].iloc[0], ps[val].iloc[-1]
                chg = (last - first) / first * 100 if first else float("nan")
                res["text"] = (f"{val} by {'year' if 'year' in q else 'month'} is trending {'up' if slope > 0 else 'down'}. "
                               f"It moved from {first:,.2f} to {last:,.2f} ({chg:+.1f}%). Highest period: {best['period']:%b %Y} ({best[val]:,.2f}); "
                               f"lowest: {worst['period']:%b %Y} ({worst[val]:,.2f}).")
                res["table"] = ps; res["chart"] = ("line", "period", val)
    elif re.search(r"highest|top|best|most|largest|lowest|worst|poor|least|weak|underperform|smallest|bottom", q):
        by = mc[0] if mc else (cats[0] if cats else None)
        if not by or not val:
            res["text"] = "I could not find a category column and a numeric column for that comparison."
        else:
            g = group_total(df, by, val)
            low = bool(re.search(r"lowest|worst|poor|least|weak|underperform|smallest|bottom", q))
            pick = g.iloc[-1] if low else g.iloc[0]
            res["text"] = (f"By total {val}, the {'lowest' if low else 'highest'} {by} is '{pick[by]}' with {pick[val]:,.2f} "
                           f"({pick[val] / g[val].sum() * 100:.1f}% of the total {g[val].sum():,.2f}).")
            res["table"] = g.head(15); res["chart"] = ("bar", by, val)
    elif re.search(r"recommend|suggest|improve|advice|action", q):
        rec = [t for k, t in bi_findings(df) if k == "Recommendation"]
        res["text"] = "\n".join("- " + t for t in rec) if rec else "The data shows no strong signals that justify a specific recommendation."
    elif re.search(r"correlat|relationship|related", q):
        top = top_correlations(df, 5)
        res["text"] = "\n".join(f"- {a} vs {b}: r = {r:.2f}" for a, b, r in top) if top else "At least two numeric columns are needed."
        if top: res["chart"] = ("scatter", top[0][0], top[0][1])
    elif re.search(r"average|mean|median|total|sum|how many|count", q) and val:
        s = df[val].dropna()
        res["text"] = f"{val}: total {s.sum():,.2f}, mean {s.mean():,.2f}, median {s.median():,.2f}, min {s.min():,.2f}, max {s.max():,.2f} over {len(s):,} values."
    else:
        res["text"] = "Key findings:\n" + "\n".join("- " + t for t in insights(df))
    return res
