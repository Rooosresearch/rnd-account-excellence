"""Start the platform on this computer for development: http://localhost:8000

Sign-in is simulated (AUTH_MODE=dev). Analyses run only if ANTHROPIC_API_KEY is set.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("AUTH_MODE", "dev")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.environ.get("PORT", "8000")))
