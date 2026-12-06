"""Data pipeline for AUT-03. No Flask or authentication code lives here.

Stages: load -> standardize -> filter -> clean -> analyze (visualize: TODO).
"""
import json
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA_FILE = BASE / "data" / "drone_operations_log.csv"
CLEAN_FILE = BASE / "data" / "cleaned_data.csv"
SUMMARY_FILE = BASE / "outputs" / "tables" / "summary.json"

TOPIC_ID = "AUT-03"
TITLE = "Reported GPS Accuracy in Drone Operations"
ACC, WIND, ALT = "GPS Accuracy (meters)", "Wind Speed (m/s)", "Altitude (meters)"
REQUIRED = [ACC, WIND, ALT, "Application", "Flight Date", "Drone ID"]
NUMERIC = [ACC, WIND, ALT]
GROUPS = ("Aerial Photography", "Agricultural Spraying")  # comparison groups
# Unique filter (edit to match your approved filter). Applied at stage 3.
FILTER = {"applications": GROUPS, "date_start": None, "date_end": None}
DDOF = 1  # sample statistics (flights are a sample of operations)


class PipelineError(Exception):
    """Expected, user-readable pipeline failure."""


def load_data(path: Path = DATA_FILE):
    if not path.exists():
        raise PipelineError(f"Dataset not found: {path.name}. Place it in the data/ folder.")
    skipped = []
    try:
        df = pd.read_csv(path, engine="python", on_bad_lines=lambda row: skipped.append(row) or None)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
        raise PipelineError(f"Could not read {path.name}: {exc}") from exc
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise PipelineError(f"Required columns missing: {', '.join(missing)}")
    return df, {"raw_rows": len(df), "malformed_lines_skipped": len(skipped)}


def standardize(df: pd.DataFrame):
    df = df.copy()
    failures = {}
    for col in NUMERIC:
        before = df[col].notna().sum()
        df[col] = pd.to_numeric(df[col], errors="coerce")
        failures[col] = int(before - df[col].notna().sum())
    before = df["Flight Date"].notna().sum()
    df["Flight Date"] = pd.to_datetime(df["Flight Date"], errors="coerce")
    failures["Flight Date"] = int(before - df["Flight Date"].notna().sum())
    return df, {"conversion_failures": failures}


def apply_filter(df: pd.DataFrame, flt: dict = FILTER):
    out = df[df["Application"].isin(flt["applications"])]
    if flt["date_start"]:
        out = out[out["Flight Date"] >= pd.Timestamp(flt["date_start"])]
    if flt["date_end"]:
        out = out[out["Flight Date"] <= pd.Timestamp(flt["date_end"])]
    if out.empty:
        raise PipelineError("The approved filter retained no rows.")
    return out.copy(), {"rows_after_filter": len(out)}


def _iqr_bounds(x: np.ndarray):
    q1, q3 = np.percentile(x, [25, 75])
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr


def clean(df: pd.DataFrame):
    rows_in = len(df)
    # Rule: listwise deletion on the analysis variables (documented, not zero-filled).
    df = df.dropna(subset=NUMERIC + ["Flight Date"])
    missing_dropped = rows_in - len(df)
    n = len(df)
    df = df.drop_duplicates()
    dup_removed = n - len(df)
    invalid = (df[ACC] <= 0) | (df[WIND] < 0) | (df[ALT] < 0)
    df = df[~invalid].copy()
    outliers = {}
    for col in NUMERIC:  # flagged, NOT removed
        lo, hi = _iqr_bounds(df[col].to_numpy())
        flag = (df[col] < lo) | (df[col] > hi)
        df[f"{col} outlier"] = flag
        outliers[col] = int(flag.sum())
    if df.empty:
        raise PipelineError("No valid rows remain after cleaning.")
    return df, {"rows_in": rows_in, "missing_dropped": missing_dropped,
                "duplicates_removed": dup_removed, "invalid_removed": int(invalid.sum()),
                "final_rows": len(df), "outliers_flagged_iqr": outliers}


def describe(x) -> dict:
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 3:
        raise PipelineError("At least 3 observations are needed for the statistics.")
    mean, sd = np.mean(x), np.std(x, ddof=DDOF)
    q1, q3 = np.percentile(x, [25, 75])
    skew = None
    if sd > 0:  # adjusted Fisher-Pearson sample skewness
        skew = float(n / ((n - 1) * (n - 2)) * np.sum(((x - mean) / sd) ** 3))
    return {"count": n, "mean": float(mean), "median": float(np.median(x)), "std": float(sd),
            "variance": float(np.var(x, ddof=DDOF)), "skewness": skew,
            "range": float(np.ptp(x)), "iqr": float(q3 - q1)}


def pearson(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        raise PipelineError("Pearson r is undefined for a constant or too-short variable.")
    return float(np.corrcoef(x, y)[0, 1])


def analyze(df: pd.DataFrame):
    stats = {c: describe(df[c]) for c in NUMERIC}
    groups = {}
    for g in GROUPS:
        sub = df.loc[df["Application"] == g, ACC]
        groups[g] = describe(sub) if len(sub) >= 3 else {"count": int(len(sub)), "note": "too few rows"}
    corr = {"x": WIND, "y": ACC, "method": "Pearson", "n": len(df), "r": pearson(df[WIND], df[ACC])}
    group_corr = {}
    for g in GROUPS:  # within-group r: pooled r can be inflated by the group split
        sub = df[df["Application"] == g]
        try:
            group_corr[g] = {"n": len(sub), "r": pearson(sub[WIND], sub[ACC])}
        except PipelineError as exc:
            group_corr[g] = {"n": len(sub), "r": None, "note": str(exc)}
    keep = df.loc[~df[f"{ALT} outlier"], ALT]  # sensitivity check: altitude without flagged outliers
    alt_wo = describe(keep) if len(keep) >= 3 else None
    return {"stats": stats, "groups": groups, "correlation": corr,
            "group_correlation": group_corr, "altitude_without_outliers": alt_wo}


# TODO (next step): visualize(df) -> 3 static PNGs in outputs/static/, 2 animations in outputs/animations/


def run_analysis() -> dict:
    t0 = time.perf_counter()
    df, load_log = load_data()
    df, std_log = standardize(df)
    df, flt_log = apply_filter(df)
    df, clean_log = clean(df)
    results = analyze(df)
    try:
        from analysis import visuals
        figures = visuals.make_all(df, GROUPS, ACC, WIND)
    except ImportError as exc:
        raise PipelineError("matplotlib and plotly are required. Run: pip install -r requirements.txt") from exc
    CLEAN_FILE.parent.mkdir(exist_ok=True)
    df.to_csv(CLEAN_FILE, index=False)
    preview = df[["Drone ID", "Application", "Flight Date", ACC, WIND, ALT]].head(10).astype(str)
    summary = {"topic_id": TOPIC_ID, "title": TITLE, "source": DATA_FILE.name,
               "filter": {"applications": list(FILTER["applications"]),
                          "date_start": FILTER["date_start"], "date_end": FILTER["date_end"]},
               "generated_at": datetime.now().isoformat(timespec="seconds"),
               "load": load_log, "standardize": std_log, "filter_log": flt_log, "clean": clean_log,
               "ddof": DDOF, "figures": figures, "preview": preview.to_dict("records"), **results}
    summary["runtime_s"] = round(time.perf_counter() - t0, 3)
    SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_FILE.write_text(json.dumps(summary, indent=2))
    return summary


def latest_summary():
    try:
        return json.loads(SUMMARY_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None
