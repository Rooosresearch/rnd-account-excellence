"""Runs one analysis end to end:

1. check the input files and context answers (local, no API)
2. build the analysis bundle (local)
3. publish the analysis to the Claude API if it changed
4. upload the input files, run the analysis, download the outputs
5. check the outputs, write a run log, delete the uploaded inputs

With dry_run=True only steps 1-2 run, so everything up to the API call can be
tested without an API key.
"""
import json
import time
import uuid
from datetime import datetime
from pathlib import Path

from . import bundle, catalog, config, input_check, output_check, prompts


def sample_inputs(folder: Path, manifest: dict) -> dict:
    """Maps each input ID to the sample file whose name starts with that ID."""
    found = {}
    sample_dir = folder / "samples" / "input"
    for spec in manifest.get("inputs") or []:
        matches = sorted(p for p in sample_dir.glob(f"{spec['id']}*") if p.is_file())
        if matches:
            found[spec["id"]] = str(matches[0])
    return found


def run_analysis(analysis: str, files: dict, answers: dict, out_root: Path = None,
                 dry_run: bool = False, log=print) -> dict:
    folder = catalog.resolve(analysis)
    manifest = catalog.load_manifest(folder)
    analysis_id = manifest.get("id", folder.name)
    stamp = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"
    out_dir = Path(out_root or config.RUNS_DIR) / f"{analysis_id}_{stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    run_log = {"analysis_id": analysis_id, "analysis_version": manifest.get("version"),
               "started": datetime.now().isoformat(timespec="seconds"), "dry_run": dry_run,
               "inputs": {k: Path(v).name for k, v in files.items()}, "status": "started"}

    def finish(status, **extra):
        run_log.update(status=status, finished=datetime.now().isoformat(timespec="seconds"), **extra)
        (out_dir / "run_log.json").write_text(json.dumps(run_log, indent=2, default=str), encoding="utf-8")
        run_log["output_dir"] = str(out_dir)
        return run_log

    # 1. Inputs and context
    checks = input_check.check_all(manifest, files)
    context_errors = input_check.check_context(manifest, answers)
    run_log["input_check"] = checks
    for item in checks["inputs"]:
        for msg in item["errors"]:
            log(f"  ERROR    {item['input_id']}: {msg}")
        for msg in item["warnings"]:
            log(f"  WARNING  {item['input_id']}: {msg}")
    for msg in checks["errors"] + context_errors:
        log(f"  ERROR    {msg}")
    if not checks["ok"] or context_errors:
        return finish("input_check_failed", context_errors=context_errors)
    log("Input check passed.")

    # 2. Bundle and instructions
    bundle_dir = bundle.build(folder)
    expected = catalog.output_names(manifest)
    instructions = prompts.run_instructions(
        manifest, {k: Path(v).name for k, v in files.items()}, answers, expected)
    run_log["bundle_files"] = bundle.list_files(bundle_dir)
    run_log["model"] = config.MODELS.get(manifest.get("model", "opus"))
    if dry_run:
        (out_dir / "run_instructions.txt").write_text(instructions, encoding="utf-8")
        log(f"Dry run: bundle has {len(run_log['bundle_files'])} files; instructions saved.")
        return finish("dry_run_ok")

    # 3-5. Claude API
    from . import claude_api
    client, uploaded = None, {}
    started = time.monotonic()
    try:
        client = claude_api.make_client()
        skill = claude_api.publish(client, folder, log=log)
        run_log["skill"] = {"skill_id": skill["skill_id"], "version_id": skill["version_id"]}
        uploaded = claude_api.upload_inputs(client, files)
        result = claude_api.run(client, run_log["model"], skill, instructions, uploaded, log=log)
        saved = claude_api.download_outputs(client, result["output_file_ids"], out_dir)
        checks_out = output_check.check_outputs(out_dir, manifest, expected)
        for msg in checks_out["errors"]:
            log(f"  ERROR    {msg}")
        for msg in checks_out["warnings"]:
            log(f"  WARNING  {msg}")
        return finish(
            "completed" if checks_out["ok"] else "completed_with_errors",
            stop_reason=result["stop_reason"],
            container_id=result["container_id"],
            outputs=saved,
            output_check={k: v for k, v in checks_out.items() if k != "findings"},
            summary=result["final_text"],
            usage=result["usage"],
            estimated_cost_usd=claude_api.estimate_cost(run_log["model"], result["usage"]),
            duration_seconds=round(time.monotonic() - started, 1),
        )
    except Exception as exc:
        log(f"Run failed: {exc}")
        return finish("failed", error=str(exc), duration_seconds=round(time.monotonic() - started, 1))
    finally:
        if client and uploaded:
            claude_api.delete_files(client, uploaded.values(), log=log)
