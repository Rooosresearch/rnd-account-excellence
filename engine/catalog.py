"""Finds analyses and reads their manifests."""
from pathlib import Path

import yaml

from . import config


def analysis_dirs(root: Path = config.ANALYSES_DIR):
    """All analysis folders (folders starting with '_' are not analyses)."""
    return sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("_"))


def resolve(analysis: str) -> Path:
    """Accepts an analysis ID (looked up in analyses/) or a path to an analysis folder."""
    path = Path(analysis)
    if path.is_dir():
        return path.resolve()
    candidate = config.ANALYSES_DIR / analysis
    if candidate.is_dir():
        return candidate
    raise FileNotFoundError(f"No analysis '{analysis}' in {config.ANALYSES_DIR} and no such folder")


def load_manifest(folder: Path) -> dict:
    with open(folder / "manifest.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def output_names(manifest: dict) -> list:
    """File names this analysis must produce."""
    outputs = manifest.get("outputs") or {}
    return [config.OUTPUT_FILES[key] for key in ("report", "findings", "workbook") if key in outputs]
