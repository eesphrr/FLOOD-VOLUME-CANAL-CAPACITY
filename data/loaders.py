"""CSV loading: file -> clean Python lists / dict. Structural problems raise DataError."""
import pandas as pd

from .validation import CANAL_PARAMETER_KEYS

TIME_UNIT_TO_SECONDS = {"time_s": 1.0, "time_min": 60.0, "time_hr": 3600.0}


class DataError(Exception):
    """Raised for unreadable or badly structured input files. `messages` is a list of strings."""
    def __init__(self, messages):
        self.messages = [messages] if isinstance(messages, str) else list(messages)
        super().__init__(" ".join(self.messages))


def read_csv(source, label="CSV file"):
    try:
        df = pd.read_csv(source, skipinitialspace=True)
    except pd.errors.EmptyDataError:
        raise DataError(f"{label} is empty.")
    except Exception as exc:
        raise DataError(f"{label} could not be read as CSV ({exc}).")
    if df.empty:
        raise DataError(f"{label} contains a header but no data rows.")
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df


def _numeric_column(df, col, label):
    values = pd.to_numeric(df[col], errors="coerce")
    bad = [str(i + 2) for i in values.index[values.isna()]]   # +2: header row + 1-based
    if bad:
        raise DataError(f"{label}: column '{col}' has missing or non-numeric values at file row(s) {', '.join(bad[:10])}.")
    return [float(v) for v in values]


def parse_canal_params(df):
    if not {"parameter", "value"} <= set(df.columns):
        raise DataError("Canal parameter file needs the columns: parameter, value.")
    df = df.copy()
    df["parameter"] = df["parameter"].astype(str).str.strip().str.lower()
    names = list(df["parameter"])
    missing = [k for k in CANAL_PARAMETER_KEYS if k not in names]
    if missing:
        raise DataError(f"Canal parameter file is missing: {', '.join(missing)}.")
    values = pd.to_numeric(df["value"], errors="coerce")
    params = {}
    for name, value in zip(names, values):
        if name in CANAL_PARAMETER_KEYS:
            if pd.isna(value):
                raise DataError(f"Canal parameter '{name}' has a missing or non-numeric value.")
            params[name] = float(value)
    return params


def parse_rating_curve(df):
    needed = {"water_level_m", "discharge_m3s"}
    if not needed <= set(df.columns):
        raise DataError("Rating curve file needs the columns: water_level_m, discharge_m3s.")
    return (_numeric_column(df, "water_level_m", "Rating curve"),
            _numeric_column(df, "discharge_m3s", "Rating curve"))


def parse_hydrograph(df):
    """Return (time_in_seconds, discharge, original_time_column_name)."""
    time_cols = [c for c in TIME_UNIT_TO_SECONDS if c in df.columns]
    if len(time_cols) != 1 or "discharge_m3s" not in df.columns:
        raise DataError("Hydrograph file needs exactly one time column (time_s, time_min or time_hr) "
                        "and a column named discharge_m3s.")
    col = time_cols[0]
    t = [v * TIME_UNIT_TO_SECONDS[col] for v in _numeric_column(df, col, "Hydrograph")]
    q = _numeric_column(df, "discharge_m3s", "Hydrograph")
    return t, q, col
