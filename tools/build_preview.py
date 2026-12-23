#!/usr/bin/env python3
"""Builds a standalone version of the platform page (no engine needed).

Embeds the analyses' public settings and methodologies into app/static/index.html.

    python tools/build_preview.py            # writes dist/preview.html
    python tools/build_preview.py --site     # writes docs/index.html for GitHub Pages

The standalone page lists the analyses and runs file checks in the visitor's
browser; it never sends files anywhere. Running analyses needs the full app.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from engine import catalog  # noqa: E402

folders = catalog.analysis_dirs() + catalog.analysis_dirs(REPO / "examples")
analyses, methods = [], {}
keys = ["id", "display_name", "version", "status", "summary", "applies_to", "area",
        "inputs", "context_questions", "model", "estimated_runtime_minutes", "audit_signals"]
for folder in folders:
    manifest = catalog.load_manifest(folder)
    item = {k: manifest.get(k) for k in keys}
    item["outputs"] = catalog.output_names(manifest)
    analyses.append(item)
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    methods[item["id"]] = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.S)

data = {"status": {"user": "preview", "engine": "preview", "api_connected": False, "analyses": len(analyses)},
        "analyses": analyses, "methodology": methods}
blob = json.dumps(data).replace("</", "<\\/")
page = (REPO / "app" / "static" / "index.html").read_text(encoding="utf-8")
assert "/*PREVIEW_DATA*/null" in page
site = "--site" in sys.argv
out = REPO / ("docs/index.html" if site else "dist/preview.html")
out.parent.mkdir(exist_ok=True)
if site:
    (out.parent / ".nojekyll").write_text("", encoding="utf-8")  # serve files as-is
out.write_text(page.replace("/*PREVIEW_DATA*/null", blob), encoding="utf-8")
print(f"Wrote {out} with {len(analyses)} analysis(es)")
