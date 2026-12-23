"""Offline test of the web app: file check, a full run with a simulated Claude API,
run history and output download. Run: python tests/test_app_offline.py
"""
import os
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))
os.environ.update(AUTH_MODE="dev", ANTHROPIC_API_KEY="test-key")

from fastapi.testclient import TestClient  # noqa: E402

from engine import claude_api, config  # noqa: E402
from test_engine_offline import FakeClient  # noqa: E402
from app.main import app  # noqa: E402

tmp = Path(tempfile.mkdtemp())
config.RUNS_DIR = tmp / "runs"
claude_api.REGISTRY = tmp / "registry.json"
claude_api.make_client = lambda: FakeClient()

client = TestClient(app)
sample = REPO / "examples/demo-fill-rate-check/samples/input/ssp_report.csv"
files = {"file_ssp_report": ("ssp_report.csv", sample.read_bytes(), "text/csv")}
form = {"context": '{"reporting_currency": "USD"}'}

r = client.post("/api/analyses/demo-fill-rate-check/check", files=files, data=form).json()
assert r["ok"], r

run_id = client.post("/api/analyses/demo-fill-rate-check/run", files=files, data=form).json()["run_id"]
for _ in range(50):
    info = client.get(f"/api/runs/{run_id}").json()
    if info["status"] not in ("running", "started"):
        break
    time.sleep(0.2)
assert info["status"] == "completed", info
assert info["requested_by"] == "dev@databeat.io"
assert client.get("/api/runs").json()[0]["run_id"] == run_id
doc = client.get(f"/api/runs/{run_id}/files/report.docx")
assert doc.status_code == 200 and doc.content == b"PK fake docx"
assert client.get(f"/api/runs/{run_id}/files/secret.txt").status_code == 404
print("Offline app test passed: check, run, run history and download.")
