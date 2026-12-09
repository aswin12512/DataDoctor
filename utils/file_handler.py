"""Safe file loading and export helpers."""
import io
import json
import pandas as pd
from config import ALLOWED_EXTENSIONS, ENCODINGS, MAX_UPLOAD_MB


class FileError(Exception):
    """Raised with a user-friendly message when a file cannot be loaded."""


def validate_file(name: str, size_bytes: int) -> str:
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise FileError(f"Unsupported file type '.{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}.")
    if size_bytes > MAX_UPLOAD_MB * 1024 * 1024:
        raise FileError(f"File is {size_bytes / 1e6:.1f} MB; the limit is {MAX_UPLOAD_MB} MB.")
    if size_bytes == 0:
        raise FileError("The file is empty.")
    return ext


def load_file(name: str, data: bytes) -> pd.DataFrame:
    ext = validate_file(name, len(data))
    try:
        if ext == "csv":
            df = _read_csv(data)
        elif ext in ("xlsx", "xls"):
            df = pd.read_excel(io.BytesIO(data))
        else:
            df = _read_json(data)
    except FileError:
        raise
    except ImportError as e:
        raise FileError(f"Missing library for this file type: {e}")
    except Exception as e:
        raise FileError(f"Could not read '{name}': {e}")
    if df.empty and len(df.columns) == 0:
        raise FileError("No data found in the file.")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _read_csv(data: bytes) -> pd.DataFrame:
    last = None
    for enc in ENCODINGS:
        try:
            return pd.read_csv(io.BytesIO(data), encoding=enc, sep=None, engine="python")
        except UnicodeDecodeError as e:
            last = e
    raise FileError(f"Could not decode the CSV with any supported encoding ({last}).")


def _read_json(data: bytes) -> pd.DataFrame:
    text = data.decode("utf-8-sig", errors="replace")
    try:
        return pd.read_json(io.StringIO(text))
    except ValueError:
        pass
    try:  # JSON Lines
        return pd.read_json(io.StringIO(text), lines=True)
    except ValueError:
        obj = json.loads(text)
        return pd.json_normalize(obj)


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def to_excel_bytes(sheets: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for name, d in sheets.items():
            d.to_excel(xw, sheet_name=str(name)[:31], index=False)
    return buf.getvalue()
