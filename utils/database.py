"""DuckDB SQL engine (read-only sandbox) and project persistence."""
import json
import re
import shutil
from datetime import datetime
import pandas as pd
from config import PROJECT_DIR

FORBIDDEN = {"insert", "update", "delete", "drop", "create", "alter", "truncate", "copy", "attach", "detach",
             "pragma", "install", "load", "export", "import", "call", "set", "grant", "replace", "merge",
             "vacuum", "checkpoint", "read_csv", "read_csv_auto", "read_parquet", "read_json", "glob", "read_text",
             "read_blob", "pg_read_file"}


class SQLSafetyError(Exception):
    pass


def safe_table_name(name: str) -> str:
    base = re.sub(r"\.(csv|xlsx|xls|json)$", "", name, flags=re.I)
    t = re.sub(r"\W+", "_", base).strip("_").lower() or "table"
    return "t_" + t if t[0].isdigit() else t


def validate_sql(sql: str) -> str:
    """Allow exactly one SELECT/WITH statement. Raises SQLSafetyError otherwise."""
    if not sql or not sql.strip():
        raise SQLSafetyError("Query is empty.")
    s = re.sub(r"--[^\n]*", " ", sql)
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    s = re.sub(r"'(?:[^']|'')*'", "''", s)
    s = re.sub(r'"(?:[^"]|"")*"', '""', s)
    s = s.strip().rstrip(";").strip()
    if ";" in s:
        raise SQLSafetyError("Only one statement can be executed at a time.")
    if not re.match(r"(?i)^(select|with)\b", s):
        raise SQLSafetyError("Only read-only SELECT queries (including WITH/CTE) are allowed.")
    words = set(re.findall(r"[a-z_]+", s.lower()))
    bad = sorted(words & FORBIDDEN)
    if bad:
        raise SQLSafetyError(f"Blocked keyword(s) in a read-only environment: {', '.join(bad)}.")
    return sql.strip().rstrip(";")


def run_query(sql: str, tables: dict, limit: int = 100000) -> pd.DataFrame:
    """Execute validated SQL against in-memory DataFrames. tables = {name: DataFrame}."""
    import duckdb
    clean = validate_sql(sql)
    con = duckdb.connect(":memory:")
    try:
        for name, df in tables.items():
            con.register(safe_table_name(name), df)
        try:
            con.execute("SET enable_external_access=false")
        except Exception:
            pass
        return con.execute(clean).fetchdf().head(limit)
    finally:
        con.close()


# ---------------------------------------------------------------- projects
def _slug(name):
    return re.sub(r"[^\w\-]+", "_", name.strip()) or "project"


def list_projects():
    out = []
    for p in sorted(PROJECT_DIR.glob("*/project.json")):
        try:
            m = json.loads(p.read_text())
            out.append(m)
        except Exception:
            continue
    return sorted(out, key=lambda m: m.get("saved", ""), reverse=True)


def save_project(name, datasets, queries=None, notes="", history=None, activity=None, root=PROJECT_DIR, extra=None):
    d = root / _slug(name)
    d.mkdir(parents=True, exist_ok=True)
    meta = {"name": name, "saved": datetime.now().isoformat(timespec="seconds"), "notes": notes,
            "queries": queries or {}, "datasets": {}, "history": history or {}, "activity": activity or [], "extra": extra or {}}
    for ds, entry in datasets.items():
        f = _slug(ds)
        entry["df"].to_pickle(d / f"{f}.pkl")
        entry["original"].to_pickle(d / f"{f}.orig.pkl")
        meta["datasets"][ds] = f
    (d / "project.json").write_text(json.dumps(meta, indent=2, default=str))
    return meta


def load_project(name, root=PROJECT_DIR):
    d = root / _slug(name)
    meta = json.loads((d / "project.json").read_text())
    datasets = {}
    for ds, f in meta["datasets"].items():
        df = pd.read_pickle(d / f"{f}.pkl")
        orig = pd.read_pickle(d / f"{f}.orig.pkl")
        datasets[ds] = {"df": df, "original": orig, "history": meta["history"].get(ds, []), "undo": []}
    return meta, datasets


def delete_project(name, root=PROJECT_DIR):
    shutil.rmtree(root / _slug(name), ignore_errors=True)
