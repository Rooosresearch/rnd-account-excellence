"""The run instructions sent with every analysis.

Analysis-specific instructions live in each analysis's SKILL.md. This file only
adds what every run needs: which files are which, the requester's answers, and
where outputs must be saved so the engine can collect them.
"""


def run_instructions(manifest: dict, files: dict, answers: dict, output_names: list) -> str:
    analysis_id = manifest["id"]
    specs = {s.get("id"): s for s in manifest.get("inputs") or []}

    file_lines = "\n".join(
        f"- {input_id}: `{name}` ({specs.get(input_id, {}).get('label', '')})"
        for input_id, name in files.items()
    )
    questions = {q.get("id"): q.get("question") for q in manifest.get("context_questions") or []}
    context_lines = "\n".join(
        f"- {questions.get(key, key)} {value}" for key, value in answers.items() if str(value).strip()
    ) or "- None provided."
    outputs = ", ".join(f"`{name}`" for name in output_names)

    return f"""You are running a DataBeat R&D analysis for an account team.

Analysis: {manifest.get('display_name', analysis_id)} (skill `{analysis_id}`, version {manifest.get('version', '')}).
Follow the `{analysis_id}` skill's SKILL.md exactly, including the working rules and standard data checks in its reference/report_standards.md.

Input files (uploaded to your container; locate them by file name):
{file_lines}

Context from the requester:
{context_lines}

Requirements for this run:
1. Do every calculation in Python on the uploaded files. Never estimate a figure.
2. Build the final outputs in a working folder such as /tmp/outputs. As the last step, copy all of them to the top level of $OUTPUT_DIR in one command and list $OUTPUT_DIR, for example:
   cp /tmp/outputs/* "$OUTPUT_DIR/" && ls "$OUTPUT_DIR"
   Use exactly these file names: {outputs}. Files saved anywhere else are lost.
3. findings.json must follow reference/findings_schema.json, with "analysis_id": "{analysis_id}" and "analysis_version": "{manifest.get('version', '')}".
4. If a required input or column is missing, or the data cannot support a reliable conclusion, still produce findings.json describing the problem under data_issues, and a short report.docx explaining why the analysis could not be completed.
5. You have no internet access and cannot install packages; use the preinstalled libraries.
6. When finished, reply with a two- to three-sentence summary of the headline result."""
