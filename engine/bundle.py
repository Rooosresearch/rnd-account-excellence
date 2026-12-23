"""Builds the folder uploaded to the Claude API as a skill.

The bundle is the analysis folder without its samples, plus the shared rules
from analyses/_shared copied into reference/.
"""
import hashlib
import shutil
import tempfile
from pathlib import Path

from . import config

MAX_BYTES = 30 * 1024 * 1024
EXCLUDE_DIRS = {"samples", "__pycache__", ".git"}
EXCLUDE_FILES = {".gitkeep", ".DS_Store"}


def build(folder: Path, workdir: Path = None) -> Path:
    """Copies the analysis into <workdir>/<analysis-id>/ and returns that path."""
    workdir = Path(workdir or tempfile.mkdtemp(prefix="rnd-bundle-"))
    target = workdir / folder.name
    if target.exists():
        shutil.rmtree(target)

    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if any(part in EXCLUDE_DIRS for part in rel.parts) or path.name in EXCLUDE_FILES:
            continue
        if path.is_file():
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)

    reference = target / "reference"
    reference.mkdir(parents=True, exist_ok=True)
    for shared in sorted(config.SHARED_DIR.glob("*")):
        if shared.is_file():
            shutil.copy2(shared, reference / shared.name)

    size = sum(p.stat().st_size for p in target.rglob("*") if p.is_file())
    if size > MAX_BYTES:
        raise ValueError(f"bundle for '{folder.name}' is {size / 1048576:.1f} MB (limit 30 MB)")
    return target


def fingerprint(bundle_dir: Path) -> str:
    """Hash of the bundle's paths and contents, used to skip re-publishing unchanged analyses."""
    digest = hashlib.sha256()
    for path in sorted(p for p in bundle_dir.rglob("*") if p.is_file()):
        digest.update(str(path.relative_to(bundle_dir)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def list_files(bundle_dir: Path) -> list:
    return sorted(str(p.relative_to(bundle_dir)) for p in bundle_dir.rglob("*") if p.is_file())
