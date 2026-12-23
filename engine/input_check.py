"""Checks uploaded files against an analysis's declared inputs before anything is sent to Claude.

Runs locally, needs no API access, and stops a run early when files are missing,
in the wrong format or lack required columns.
"""
import re
from pathlib import Path

import pandas as pd

from . import config

READERS = {".csv": "csv", ".xlsx": "xlsx", ".xls": "xls"}


def normalise(name) -> str:
    """Column names are compared ignoring case, spaces, underscores and hyphens."""
    return re.sub(r"[\s_\-]+", "", str(name)).lower()


def read_table(path: Path):
    """Returns (dataframe, notes). Reads the first sheet of an Excel file."""
    notes = []
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, dtype=str, keep_default_na=True), notes
    sheets = pd.ExcelFile(path).sheet_names
    if len(sheets) > 1:
        notes.append(f"has {len(sheets)} sheets; only the first ('{sheets[0]}') is checked")
    return pd.read_excel(path, sheet_name=0, dtype=str), notes


def to_number(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.replace(r"[,\s%$€£₹¥]", "", regex=True)
    cleaned = cleaned.str.replace(r"^\((.*)\)$", r"-\1", regex=True)  # (123) -> -123
    return pd.to_numeric(cleaned, errors="coerce")


def to_date(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce", format="mixed")


def check_input(spec: dict, path: Path) -> dict:
    """Checks one file against one input spec from the manifest."""
    result = {"input_id": spec.get("id"), "file": path.name, "errors": [], "warnings": [], "summary": {}}
    errors, warnings = result["errors"], result["warnings"]

    if not path.is_file():
        errors.append(f"file not found: {path}")
        return result
    suffix = path.suffix.lower()
    allowed = {f".{f}" for f in spec.get("formats") or []}
    if suffix not in READERS or (allowed and suffix not in allowed):
        errors.append(f"'{path.name}' is not an accepted format ({', '.join(sorted(allowed)) or 'csv, xlsx'})")
        return result

    try:
        df, notes = read_table(path)
    except Exception as exc:  # unreadable or corrupt file
        errors.append(f"could not read '{path.name}': {exc}")
        return result
    warnings.extend(notes)
    df = df.dropna(how="all")
    result["summary"]["rows"] = len(df)
    if df.empty:
        errors.append("file has no data rows")
        return result

    columns = {normalise(c): c for c in df.columns}
    result["summary"]["columns"] = [str(c) for c in df.columns]

    for col in spec.get("expected_columns") or []:
        name, ctype, required = col.get("name"), col.get("type", "text"), col.get("required", True)
        actual = columns.get(normalise(name))
        if actual is None:
            (errors if required else warnings).append(f"missing column '{name}'")
            continue
        values = df[actual].dropna()
        values = values[values.astype(str).str.strip() != ""]
        blanks = len(df) - len(values)
        if blanks and required:
            warnings.append(f"column '{name}': {blanks} blank value(s)")
        if values.empty or ctype == "text":
            continue
        parsed = to_date(values) if ctype == "date" else to_number(values)
        share = parsed.notna().mean()
        if share < config.MIN_PARSE_SHARE:
            bad = int((~parsed.notna()).sum())
            kind = "dates" if ctype == "date" else "numbers"
            errors.append(f"column '{name}': {bad} of {len(values)} values are not valid {kind}")
            continue
        if ctype == "date":
            start, end = parsed.min(), parsed.max()
            days = (end - start).days + 1
            result["summary"][f"{name}_range"] = f"{start.date()} to {end.date()} ({days} days)"
            minimum = spec.get("min_date_range_days")
            if minimum and days < minimum:
                errors.append(f"column '{name}' covers {days} days; at least {minimum} are needed")
        elif (parsed < 0).any() and ctype in ("number", "currency"):
            warnings.append(f"column '{name}': {int((parsed < 0).sum())} negative value(s)")

    duplicates = int(df.duplicated().sum())
    if duplicates:
        warnings.append(f"{duplicates} exact duplicate row(s)")
    return result


def check_all(manifest: dict, files: dict) -> dict:
    """files maps input ID -> path. Returns {'ok': bool, 'inputs': [...], 'errors': [...]}."""
    specs = {s.get("id"): s for s in manifest.get("inputs") or []}
    report = {"ok": True, "inputs": [], "errors": []}

    unknown = sorted(set(files) - set(specs))
    if unknown:
        report["errors"].append(f"unknown input ID(s): {', '.join(unknown)} (expected: {', '.join(specs)})")
    for input_id, spec in specs.items():
        if input_id not in files:
            if spec.get("required", True):
                report["errors"].append(f"required input '{input_id}' ({spec.get('label', '')}) was not provided")
            continue
        report["inputs"].append(check_input(spec, Path(files[input_id])))

    report["ok"] = not report["errors"] and not any(r["errors"] for r in report["inputs"])
    return report


def check_context(manifest: dict, answers: dict) -> list:
    """Returns errors for required context questions that were not answered."""
    errors = []
    for q in manifest.get("context_questions") or []:
        if q.get("required") and not str(answers.get(q.get("id"), "")).strip():
            errors.append(f"required context '{q.get('id')}' is missing: {q.get('question')}")
    return errors
