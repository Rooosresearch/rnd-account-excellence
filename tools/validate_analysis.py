#!/usr/bin/env python3
"""Check that an analysis folder follows the agreed format.

Usage:
    python tools/validate_analysis.py analyses/<analysis-id>
    python tools/validate_analysis.py --all        # every analysis folder

Errors must be fixed before an analysis can be published.
Warnings are items to review (for example, details still marked TO CONFIRM).
Requires: Python 3.9+ and PyYAML (pip install pyyaml).
"""
import argparse
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is required: pip install pyyaml")

REPO = Path(__file__).resolve().parent.parent
ANALYSES = REPO / "analyses"

NAME_RE = re.compile(r"^[a-z0-9-]{1,64}$")
RESERVED = ("anthropic", "claude")
MAX_BYTES = 30 * 1024 * 1024
TEXT_SUFFIXES = {".md", ".yaml", ".yml", ".json", ".py", ".txt", ".csv"}

REQUIRED_FILES = ["SKILL.md", "manifest.yaml", "templates/report_outline.md", "samples/notes.md"]
REQUIRED_SKILL_SECTIONS = [
    "Purpose", "When to use", "Inputs", "Before you start: data checks", "Method",
    "Calculations", "Interpretation rules", "Recommendations", "Outputs",
    "Quality checks before finishing", "Limitations",
]
REQUIRED_OUTLINE_SECTIONS = ["Summary", "Scope and data", "Recommendations", "Limitations"]
REQUIRED_MANIFEST_KEYS = [
    "id", "display_name", "version", "status", "owner", "summary",
    "applies_to", "area", "inputs", "outputs", "model",
]
STATUSES = {"draft", "in-review", "ready"}
MODELS = {"opus", "sonnet"}
INPUT_FORMATS = {"csv", "xlsx", "xls"}
COLUMN_TYPES = {"text", "number", "date", "currency", "percent"}


def check_name(value, label, errors):
    if not isinstance(value, str) or not NAME_RE.match(value):
        errors.append(f"{label} '{value}' must be 1-64 lowercase letters, numbers or hyphens")
    elif any(word in value for word in RESERVED):
        errors.append(f"{label} '{value}' must not contain 'claude' or 'anthropic'")


def read_frontmatter(text):
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not match:
        return None
    return yaml.safe_load(match.group(1)) or {}


def validate(folder: Path):
    errors, warnings = [], []
    folder_id = folder.name

    for rel in REQUIRED_FILES:
        if not (folder / rel).is_file():
            errors.append(f"missing file: {rel}")

    check_name(folder_id, "folder name", errors)

    # SKILL.md
    skill_path = folder / "SKILL.md"
    if skill_path.is_file():
        text = skill_path.read_text(encoding="utf-8")
        front = read_frontmatter(text)
        if front is None:
            errors.append("SKILL.md: missing frontmatter (--- name / description ---)")
        else:
            name = front.get("name")
            check_name(name, "SKILL.md name", errors)
            if name != folder_id:
                errors.append(f"SKILL.md name '{name}' must match folder name '{folder_id}'")
            desc = front.get("description")
            if not isinstance(desc, str) or not desc.strip():
                errors.append("SKILL.md description is empty")
            else:
                if len(desc) > 1024:
                    errors.append(f"SKILL.md description is {len(desc)} characters (max 1,024)")
                if re.search(r"<[^>]+>", desc):
                    errors.append("SKILL.md description must not contain XML tags")
        headings = {h.strip() for h in re.findall(r"^##\s+(.+)$", text, re.M)}
        for section in REQUIRED_SKILL_SECTIONS:
            if section not in headings:
                errors.append(f"SKILL.md: missing section '## {section}'")

    # manifest.yaml
    manifest = {}
    manifest_path = folder / "manifest.yaml"
    if manifest_path.is_file():
        try:
            manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            errors.append(f"manifest.yaml: not valid YAML ({exc})")
    if manifest:
        for key in REQUIRED_MANIFEST_KEYS:
            if key not in manifest:
                errors.append(f"manifest.yaml: missing '{key}'")
        if manifest.get("id") != folder_id:
            errors.append(f"manifest.yaml id '{manifest.get('id')}' must match folder name '{folder_id}'")
        if manifest.get("status") not in STATUSES:
            errors.append(f"manifest.yaml status must be one of {sorted(STATUSES)}")
        if manifest.get("model") not in MODELS:
            errors.append(f"manifest.yaml model must be one of {sorted(MODELS)}")
        if not isinstance(manifest.get("applies_to"), list) or not manifest.get("applies_to"):
            errors.append("manifest.yaml applies_to must list at least one account type")

        inputs = manifest.get("inputs")
        if not isinstance(inputs, list) or not inputs:
            errors.append("manifest.yaml must list at least one input")
        else:
            seen = set()
            for i, item in enumerate(inputs, 1):
                label = f"input {i} ({item.get('id', '?')})"
                for key in ("id", "label", "required", "formats", "expected_columns"):
                    if key not in item:
                        errors.append(f"manifest.yaml {label}: missing '{key}'")
                if item.get("id") in seen:
                    errors.append(f"manifest.yaml {label}: duplicate input id")
                seen.add(item.get("id"))
                bad = set(item.get("formats") or []) - INPUT_FORMATS
                if bad:
                    errors.append(f"manifest.yaml {label}: unsupported formats {sorted(bad)} (CSV or Excel only)")
                for col in item.get("expected_columns") or []:
                    if "name" not in col:
                        errors.append(f"manifest.yaml {label}: a column has no name")
                    if col.get("type") not in COLUMN_TYPES:
                        errors.append(
                            f"manifest.yaml {label}: column '{col.get('name')}' type must be one of {sorted(COLUMN_TYPES)}"
                        )

        outputs = manifest.get("outputs") or {}
        if "report" not in outputs or "findings" not in outputs:
            errors.append("manifest.yaml outputs must include 'report' and 'findings'")

        if not manifest.get("audit_signals"):
            warnings.append("manifest.yaml: no audit_signals (needed later for the account audit)")

    # Report outline
    outline_path = folder / "templates" / "report_outline.md"
    if outline_path.is_file():
        outline = outline_path.read_text(encoding="utf-8")
        for section in REQUIRED_OUTLINE_SECTIONS:
            if not re.search(rf"^##\s+\d*\.?\s*{re.escape(section)}", outline, re.M):
                errors.append(f"report_outline.md: missing standard section '{section}'")

    # Samples
    sample_inputs = [p for p in (folder / "samples" / "input").glob("*") if p.is_file() and p.name != ".gitkeep"]
    if not sample_inputs:
        warnings.append("samples/input: no sample input files yet")

    # Placeholders, size
    total = 0
    for path in folder.rglob("*"):
        if not path.is_file():
            continue
        total += path.stat().st_size
        if path.suffix.lower() in TEXT_SUFFIXES:
            content = path.read_text(encoding="utf-8", errors="ignore")
            rel = path.relative_to(folder)
            n_replace = content.count("REPLACE")
            n_confirm = content.count("TO CONFIRM")
            if n_replace:
                errors.append(f"{rel}: {n_replace} unfilled REPLACE marker(s)")
            if n_confirm:
                warnings.append(f"{rel}: {n_confirm} item(s) marked TO CONFIRM")
    if total > MAX_BYTES:
        errors.append(f"folder is {total / 1048576:.1f} MB (limit 30 MB)")

    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", nargs="?", help="path to one analysis folder")
    parser.add_argument("--all", action="store_true", help="check every analysis folder")
    args = parser.parse_args()

    if args.all:
        folders = sorted(p for p in ANALYSES.iterdir() if p.is_dir() and not p.name.startswith("_"))
    elif args.folder:
        folders = [Path(args.folder).resolve()]
    else:
        parser.error("give an analysis folder or --all")

    failed = 0
    for folder in folders:
        errors, warnings = validate(folder)
        result = "FAIL" if errors else "PASS"
        print(f"\n{result}  {folder.name}  ({len(errors)} errors, {len(warnings)} warnings)")
        for msg in errors:
            print(f"  ERROR    {msg}")
        for msg in warnings:
            print(f"  WARNING  {msg}")
        failed += bool(errors)
    if not folders:
        print("No analysis folders found.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
