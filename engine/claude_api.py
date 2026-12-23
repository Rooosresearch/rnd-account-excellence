"""Everything that talks to the Claude API: publishing analyses as skills,
uploading input files, running the analysis and collecting its outputs.

Needs an API key in the ANTHROPIC_API_KEY environment variable (Step 0).
"""
import json
from pathlib import Path

from . import bundle, config

REGISTRY = config.STATE_DIR / "skill_registry.json"
CODE_EXECUTION_TOOL = {"type": "code_execution_20250825", "name": "code_execution"}


def make_client():
    import anthropic
    return anthropic.Anthropic()  # reads ANTHROPIC_API_KEY


# ---------- Publishing analyses as skills ----------

def _load_registry() -> dict:
    if REGISTRY.is_file():
        return json.loads(REGISTRY.read_text(encoding="utf-8"))
    return {}


def _save_registry(registry: dict):
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(registry, indent=2), encoding="utf-8")


def _find_skill(client, analysis_id: str):
    for skill in client.skills.list(source="custom"):
        if skill.display_name == analysis_id:
            return skill
    return None


def publish(client, folder: Path, log=print) -> dict:
    """Uploads the analysis as a skill, or a new version if it changed. Returns its registry entry."""
    from anthropic.lib import files_from_dir

    analysis_id = folder.name
    bundle_dir = bundle.build(folder)
    digest = bundle.fingerprint(bundle_dir)
    registry = _load_registry()
    entry = registry.get(analysis_id)

    if entry and entry.get("fingerprint") == digest:
        log(f"Analysis '{analysis_id}' unchanged since last publish (version {entry['version_id']}).")
        return entry

    files = files_from_dir(bundle_dir)
    skill_id = entry["skill_id"] if entry else None
    if not skill_id:
        existing = _find_skill(client, analysis_id)
        skill_id = existing.id if existing else None

    if skill_id:
        version = client.skills.versions.create(skill_id=skill_id, files=files)
        version_id = version.id
        log(f"Published new version of '{analysis_id}': {version_id}")
    else:
        skill = client.skills.create(display_name=analysis_id, files=files)
        skill_id, version_id = skill.id, skill.latest_version_id
        log(f"Published '{analysis_id}' for the first time: {skill_id} ({version_id})")

    entry = {"skill_id": skill_id, "version_id": version_id, "fingerprint": digest}
    registry[analysis_id] = entry
    _save_registry(registry)
    return entry


# ---------- Running an analysis ----------

def upload_inputs(client, files: dict) -> dict:
    """Uploads each input file; returns input ID -> file ID. Files expire automatically."""
    uploaded = {}
    for input_id, path in files.items():
        meta = client.files.upload(file=Path(path), expires_in_seconds=config.INPUT_FILE_EXPIRY_SECONDS)
        uploaded[input_id] = meta.id
    return uploaded


def delete_files(client, file_ids, log=print):
    for file_id in file_ids:
        try:
            client.files.delete(file_id)
        except Exception as exc:  # already expired or deleted
            log(f"Could not delete uploaded file {file_id}: {exc}")


def _add_usage(total: dict, usage):
    if usage is None:
        return
    for key in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"):
        total[key] = total.get(key, 0) + (getattr(usage, key, None) or 0)


def _output_file_ids(message) -> list:
    """File IDs of files Claude saved to $OUTPUT_DIR during this message."""
    ids = []
    for block in message.content:
        if getattr(block, "type", None) != "bash_code_execution_tool_result":
            continue
        result = block.content
        if getattr(result, "type", None) != "bash_code_execution_result":
            continue
        for item in result.content or []:
            file_id = getattr(item, "file_id", None)
            if file_id:
                ids.append(file_id)
    return ids


def run(client, model: str, skill: dict, instructions: str, file_ids: dict, log=print) -> dict:
    """Runs the analysis until Claude finishes. Returns messages' text, output file IDs and usage."""
    container = {"skills": [{"type": "custom", "skill_id": skill["skill_id"], "version": skill["version_id"]}]}
    content = [{"type": "text", "text": instructions}]
    content += [{"type": "container_upload", "file_id": fid} for fid in file_ids.values()]
    messages = [{"role": "user", "content": content}]

    usage, outputs, texts = {}, [], []
    container_id, stop_reason = None, None
    for turn in range(config.MAX_CONTINUATIONS + 1):
        if container_id:
            container["id"] = container_id
        with client.messages.stream(
            model=model,
            max_tokens=config.MAX_TOKENS,
            container=container,
            messages=messages,
            tools=[CODE_EXECUTION_TOOL],
        ) as stream:
            message = stream.get_final_message()

        _add_usage(usage, message.usage)
        outputs += _output_file_ids(message)
        texts += [b.text for b in message.content if getattr(b, "type", None) == "text"]
        container_id = message.container.id if message.container else container_id
        stop_reason = message.stop_reason
        log(f"Turn {turn + 1}: stop_reason={stop_reason}, output files so far={len(outputs)}")

        if stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": message.content})

    return {
        "stop_reason": stop_reason,
        "container_id": container_id,
        "output_file_ids": outputs,
        "final_text": texts[-1] if texts else "",
        "usage": usage,
    }


def download_outputs(client, file_ids: list, out_dir: Path) -> list:
    """Downloads output files. If a name appears more than once, the latest copy wins."""
    out_dir.mkdir(parents=True, exist_ok=True)
    saved = {}
    for file_id in file_ids:
        meta = client.files.retrieve_metadata(file_id)
        client.files.download(file_id).write_to_file(out_dir / meta.filename)
        saved[meta.filename] = file_id
    return sorted(saved)


def estimate_cost(model: str, usage: dict):
    prices = config.PRICES_PER_MTOK.get(model)
    if not prices:
        return None
    return round(
        usage.get("input_tokens", 0) / 1e6 * prices["input"]
        + usage.get("output_tokens", 0) / 1e6 * prices["output"]
        + usage.get("cache_creation_input_tokens", 0) / 1e6 * prices.get("cache_write", prices["input"])
        + usage.get("cache_read_input_tokens", 0) / 1e6 * prices.get("cache_read", prices["input"]),
        4,
    )
