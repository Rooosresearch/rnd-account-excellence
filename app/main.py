"""Web application: serves the platform page and its API.

Run locally:   python app/run_local.py   (then open http://localhost:8000)
"""
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.datastructures import UploadFile

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from app.auth import current_user  # noqa: E402
from engine import catalog, config, input_check, runner  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
SHOW_EXAMPLES = os.environ.get("SHOW_EXAMPLES", "1") == "1"   # list the demo analysis
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_MB", "50")) * 1024 * 1024
RUN_ID_RE = re.compile(r"^[a-f0-9]{12}$")

app = FastAPI(title="R&D Account Excellence platform", docs_url=None, redoc_url=None)
_jobs = {}  # run_id -> status, for runs started by this process


# ---------- helpers ----------

def _folders():
    folders = catalog.analysis_dirs()
    examples = REPO / "examples"
    if SHOW_EXAMPLES and examples.is_dir():
        folders += catalog.analysis_dirs(examples)
    return {f.name: f for f in folders}


def _folder(analysis_id: str) -> Path:
    folder = _folders().get(analysis_id)
    if not folder:
        raise HTTPException(status_code=404, detail="Unknown analysis.")
    return folder


def _public_manifest(manifest: dict) -> dict:
    keys = ["id", "display_name", "version", "status", "summary", "applies_to", "area",
            "inputs", "context_questions", "model", "estimated_runtime_minutes", "audit_signals"]
    data = {k: manifest.get(k) for k in keys}
    data["outputs"] = catalog.output_names(manifest)
    return data


def _api_connected() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


async def _save_uploads(request: Request, manifest: dict, workdir: Path):
    """Saves uploaded files (form fields named file_<input_id>) and returns (files, answers)."""
    form = await request.form()
    files, answers = {}, {}
    input_ids = {s.get("id") for s in manifest.get("inputs") or []}
    for key, value in form.multi_items():
        if key.startswith("file_") and isinstance(value, UploadFile) and value.filename:
            input_id = key[5:]
            if input_id not in input_ids:
                continue
            name = Path(value.filename).name
            dest = workdir / input_id / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            size = 0
            with open(dest, "wb") as out:
                while chunk := await value.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_UPLOAD_BYTES:
                        raise HTTPException(status_code=413, detail=f"'{name}' is larger than the upload limit.")
                    out.write(chunk)
            files[input_id] = str(dest)
        elif key == "context":
            answers = json.loads(value or "{}")
    return files, answers


# ---------- API ----------

@app.get("/api/status")
def status(user: str = Depends(current_user)):
    return {"user": user, "engine": "ok", "api_connected": _api_connected(),
            "analyses": len(_folders())}


@app.get("/api/analyses")
def list_analyses(user: str = Depends(current_user)):
    return [_public_manifest(catalog.load_manifest(f)) for f in _folders().values()]


@app.get("/api/analyses/{analysis_id}/methodology")
def methodology(analysis_id: str, user: str = Depends(current_user)):
    text = (_folder(analysis_id) / "SKILL.md").read_text(encoding="utf-8")
    body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.S)  # drop frontmatter
    return {"markdown": body}


@app.post("/api/analyses/{analysis_id}/check")
async def check(analysis_id: str, request: Request, user: str = Depends(current_user)):
    manifest = catalog.load_manifest(_folder(analysis_id))
    workdir = Path(tempfile.mkdtemp(prefix="rnd-check-"))
    try:
        files, answers = await _save_uploads(request, manifest, workdir)
        report = input_check.check_all(manifest, files)
        report["context_errors"] = input_check.check_context(manifest, answers)
        report["ok"] = report["ok"] and not report["context_errors"]
        return report
    finally:
        shutil.rmtree(workdir, ignore_errors=True)   # uploaded files are not kept


@app.post("/api/analyses/{analysis_id}/run")
async def start_run(analysis_id: str, request: Request, user: str = Depends(current_user)):
    if not _api_connected():
        raise HTTPException(status_code=503, detail="Analyses can run once API access is connected.")
    folder = _folder(analysis_id)
    manifest = catalog.load_manifest(folder)
    run_id = uuid.uuid4().hex[:12]
    run_root = config.RUNS_DIR / run_id
    workdir = Path(tempfile.mkdtemp(prefix="rnd-run-"))
    files, answers = await _save_uploads(request, manifest, workdir)
    run_root.mkdir(parents=True, exist_ok=True)
    meta = {"run_id": run_id, "analysis_id": analysis_id, "display_name": manifest.get("display_name"),
            "requested_by": user, "started": datetime.now().isoformat(timespec="seconds")}
    (run_root / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    _jobs[run_id] = "running"

    def work():
        try:
            result = runner.run_analysis(str(folder), files, answers, out_root=run_root)
            _jobs[run_id] = result["status"]
        except Exception as exc:  # recorded for the run history
            _jobs[run_id] = "failed"
            (run_root / "error.txt").write_text(str(exc), encoding="utf-8")
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    threading.Thread(target=work, daemon=True).start()
    return {"run_id": run_id}


def _run_info(run_root: Path) -> dict:
    info = json.loads((run_root / "meta.json").read_text(encoding="utf-8"))
    logs = list(run_root.glob("*/run_log.json"))
    if logs:
        log = json.loads(logs[0].read_text(encoding="utf-8"))
        info.update({k: log.get(k) for k in ("status", "finished", "summary", "outputs", "usage", "duration_seconds")})
        info["output_check"] = log.get("output_check")
        info["input_check"] = log.get("input_check")
    else:
        info["status"] = _jobs.get(run_root.name, "failed" if (run_root / "error.txt").exists() else "running")
    return info


@app.get("/api/runs")
def list_runs(user: str = Depends(current_user)):
    if not config.RUNS_DIR.is_dir():
        return []
    roots = [p for p in config.RUNS_DIR.iterdir() if (p / "meta.json").is_file()]
    runs = [_run_info(p) for p in roots]
    return sorted(runs, key=lambda r: r.get("started", ""), reverse=True)


@app.get("/api/runs/{run_id}")
def get_run(run_id: str, user: str = Depends(current_user)):
    root = config.RUNS_DIR / run_id
    if not RUN_ID_RE.match(run_id) or not (root / "meta.json").is_file():
        raise HTTPException(status_code=404, detail="Unknown run.")
    return _run_info(root)


@app.get("/api/runs/{run_id}/files/{name}")
def download(run_id: str, name: str, user: str = Depends(current_user)):
    root = config.RUNS_DIR / run_id
    if not RUN_ID_RE.match(run_id) or name not in config.OUTPUT_FILES.values():
        raise HTTPException(status_code=404, detail="Unknown file.")
    matches = list(root.glob(f"*/{name}"))
    if not matches:
        raise HTTPException(status_code=404, detail="File not found.")
    return FileResponse(matches[0], filename=name)


# ---------- page ----------

@app.get("/")
def page(user: str = Depends(current_user)):
    return FileResponse(STATIC / "index.html")


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})
