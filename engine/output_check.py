"""Checks the files an analysis produced."""
import json
from pathlib import Path

from . import config

FINDINGS_REQUIRED = ["analysis_id", "analysis_version", "period", "headline",
                     "key_metrics", "findings", "recommendations", "data_issues"]


def check_outputs(out_dir: Path, manifest: dict, expected: list) -> dict:
    errors, warnings = [], []
    for name in expected:
        path = out_dir / name
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"missing output: {name}")

    findings_path = out_dir / config.OUTPUT_FILES["findings"]
    findings = None
    if findings_path.is_file():
        try:
            findings = json.loads(findings_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"findings.json is not valid JSON: {exc}")
    if isinstance(findings, dict):
        missing = [k for k in FINDINGS_REQUIRED if k not in findings]
        if missing:
            errors.append(f"findings.json is missing: {', '.join(missing)}")
        if findings.get("analysis_id") != manifest.get("id"):
            errors.append(f"findings.json analysis_id is '{findings.get('analysis_id')}', expected '{manifest.get('id')}'")
        known = {f.get("id") for f in findings.get("findings") or [] if isinstance(f, dict)}
        for rec in findings.get("recommendations") or []:
            unsupported = [fid for fid in rec.get("based_on") or [] if fid not in known]
            if unsupported:
                warnings.append(f"recommendation {rec.get('id')} cites unknown finding(s): {', '.join(unsupported)}")
        if findings.get("data_issues"):
            warnings.append(f"{len(findings['data_issues'])} data issue(s) reported by the analysis")
    elif findings is not None:
        errors.append("findings.json must contain a JSON object")

    return {"ok": not errors, "errors": errors, "warnings": warnings, "findings": findings}
