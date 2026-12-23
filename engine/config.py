"""Settings for the analysis engine. Adjust here rather than in the code."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ANALYSES_DIR = REPO / "analyses"
SHARED_DIR = ANALYSES_DIR / "_shared"
STATE_DIR = REPO / "state"          # local record of published analyses (not committed)
RUNS_DIR = REPO / "runs"            # run outputs (not committed: may contain client data)

# Model used for each value of `model` in an analysis manifest.
MODELS = {
    "opus": os.environ.get("RND_MODEL_OPUS", "claude-opus-5-6"),
    "sonnet": os.environ.get("RND_MODEL_SONNET", "claude-sonnet-5-6"),
}

MAX_TOKENS = 32000                  # per request; long runs continue across requests
MAX_CONTINUATIONS = 20              # safety limit on pause_turn continuations

# Uploaded input files expire automatically after this time, in case a run is
# interrupted before the engine deletes them.
INPUT_FILE_EXPIRY_SECONDS = 24 * 60 * 60

# Optional cost estimate in the run log: USD per million tokens for each model.
# Fill in from https://platform.claude.com/docs/en/about-claude/pricing.
# Left empty, the log reports token counts only.
PRICES_PER_MTOK = {
    # "claude-opus-5-6": {"input": 0.0, "output": 0.0, "cache_write": 0.0, "cache_read": 0.0},
}

# Output file names every analysis produces (workbook only if the manifest lists one).
OUTPUT_FILES = {"report": "report.docx", "findings": "findings.json", "workbook": "workbook.xlsx"}

# Share of values in a typed column that must parse for the column to pass.
MIN_PARSE_SHARE = 0.95
