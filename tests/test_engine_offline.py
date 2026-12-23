"""Offline test of the full engine path with a fake Claude API client.

Checks publishing, upload, the pause_turn loop, output collection, output checks
and cleanup, without an API key. Run: python tests/test_engine_offline.py
"""
import contextlib
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from engine import claude_api, runner  # noqa: E402

DEMO = REPO / "examples" / "demo-fill-rate-check"

FINDINGS = {
    "analysis_id": "demo-fill-rate-check", "analysis_version": "0.1",
    "period": {"start": "2026-11-01", "end": "2026-11-28"}, "currency": "USD",
    "headline": "SSP C fill rate fell 17.7 points.",
    "key_metrics": [{"name": "Overall fill rate", "value": 54.7, "unit": "%"}],
    "findings": [{"id": "F1", "title": "SSP C fill drop", "severity": "high", "evidence": "58.2% -> 40.5%"}],
    "recommendations": [{"id": "R1", "action": "Review SSP C floors", "based_on": ["F1"], "priority": "high"}],
    "data_issues": [],
}


class FakeClient:
    def __init__(self):
        self.calls = []
        self.uploaded, self.deleted = {}, []
        self.turn = 0
        outputs = {"file_out_report": ("report.docx", b"PK fake docx"),
                   "file_out_findings": ("findings.json", json.dumps(FINDINGS).encode())}
        self.outputs = outputs

        fake = self

        class Skills:
            versions = NS(create=lambda skill_id, files: fake._log("version", NS(id="skver_2")))

            def list(self, source=None):
                return []

            def create(self, display_name, files):
                fake.calls.append(("create_skill", display_name, len(files)))
                return NS(id="skill_1", latest_version_id="skver_1")

        class Files:
            def upload(self, file, expires_in_seconds):
                fid = f"file_in_{len(fake.uploaded)}"
                fake.uploaded[fid] = Path(file).name
                return NS(id=fid)

            def delete(self, file_id):
                fake.deleted.append(file_id)

            def retrieve_metadata(self, file_id):
                return NS(filename=fake.outputs[file_id][0])

            def download(self, file_id):
                data = fake.outputs[file_id][1]
                return NS(write_to_file=lambda path: Path(path).write_bytes(data))

        class Messages:
            @contextlib.contextmanager
            def stream(self, **kwargs):
                fake.calls.append(("stream", kwargs.get("container", {}).get("id"), len(kwargs["messages"])))
                fake.turn += 1
                if fake.turn == 1:
                    content = [NS(type="text", text="Working...")]
                    stop = "pause_turn"
                else:
                    result = NS(type="bash_code_execution_result",
                                content=[NS(type="bash_code_execution_output", file_id=f) for f in fake.outputs])
                    content = [NS(type="bash_code_execution_tool_result", content=result),
                               NS(type="text", text="SSP C fill rate fell 17.7 points.")]
                    stop = "end_turn"
                msg = NS(content=content, stop_reason=stop, container=NS(id="cntr_1"),
                         usage=NS(input_tokens=1000, output_tokens=500,
                                  cache_creation_input_tokens=0, cache_read_input_tokens=200))
                yield NS(get_final_message=lambda: msg)

        self.skills = Skills()
        self.files = Files()
        self.messages = Messages()

    def _log(self, name, value):
        self.calls.append((name,))
        return value


def main():
    tmp = Path(tempfile.mkdtemp())
    claude_api.REGISTRY = tmp / "skill_registry.json"
    fake = FakeClient()
    claude_api.make_client = lambda: fake

    files = {"ssp_report": str(DEMO / "samples" / "input" / "ssp_report.csv")}
    result = runner.run_analysis(str(DEMO), files, {"reporting_currency": "USD"}, out_root=tmp, log=lambda *_: None)

    assert result["status"] == "completed", result
    assert result["outputs"] == ["findings.json", "report.docx"], result["outputs"]
    assert result["usage"] == {"input_tokens": 2000, "output_tokens": 1000,
                               "cache_creation_input_tokens": 0, "cache_read_input_tokens": 400}
    streams = [c for c in fake.calls if c[0] == "stream"]
    assert len(streams) == 2 and streams[1][1] == "cntr_1" and streams[1][2] == 2, streams
    assert fake.deleted == list(fake.uploaded), "uploaded inputs were not deleted"
    assert json.loads(claude_api.REGISTRY.read_text())["demo-fill-rate-check"]["version_id"] == "skver_1"

    # Second run: analysis unchanged, so it must not be published again.
    fake.turn = 0
    result2 = runner.run_analysis(str(DEMO), files, {"reporting_currency": "USD"}, out_root=tmp, log=lambda *_: None)
    assert result2["status"] == "completed"
    assert sum(1 for c in fake.calls if c[0] == "create_skill") == 1

    print("Offline engine test passed: publish, upload, pause_turn continuation, "
          "output download, output check, re-publish skip and cleanup.")


if __name__ == "__main__":
    main()
