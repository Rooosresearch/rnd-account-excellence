#!/usr/bin/env python3
"""Run an analysis from the command line.

Examples:
    # Check inputs and build the bundle only (no API key needed)
    python tools/run_analysis.py examples/demo-fill-rate-check --use-samples \
        --context reporting_currency=USD --dry-run

    # Full run through the Claude API (needs ANTHROPIC_API_KEY)
    python tools/run_analysis.py <analysis-id> \
        --input ssp_report=path/to/report.csv --context reporting_currency=USD
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine import catalog, runner  # noqa: E402


def pairs(values, label):
    result = {}
    for item in values or []:
        if "=" not in item:
            sys.exit(f"--{label} must look like key=value, got '{item}'")
        key, value = item.split("=", 1)
        result[key.strip()] = value.strip()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("analysis", help="analysis ID (in analyses/) or path to an analysis folder")
    parser.add_argument("--input", action="append", metavar="INPUT_ID=PATH", help="an input file; repeat for each")
    parser.add_argument("--context", action="append", metavar="QUESTION_ID=ANSWER", help="a context answer; repeat for each")
    parser.add_argument("--use-samples", action="store_true", help="use the analysis's sample input files")
    parser.add_argument("--dry-run", action="store_true", help="check inputs and build the bundle without calling the API")
    parser.add_argument("--out", help="folder for run outputs (default: runs/)")
    args = parser.parse_args()

    folder = catalog.resolve(args.analysis)
    manifest = catalog.load_manifest(folder)
    files = runner.sample_inputs(folder, manifest) if args.use_samples else {}
    files.update(pairs(args.input, "input"))

    result = runner.run_analysis(str(folder), files, pairs(args.context, "context"),
                                 out_root=Path(args.out) if args.out else None, dry_run=args.dry_run)
    print(f"\nStatus: {result['status']}\nRun folder: {result['output_dir']}")
    if result.get("summary"):
        print(f"Summary: {result['summary']}")
    if result.get("usage"):
        print(f"Tokens: {result['usage']}")
    sys.exit(0 if result["status"] in ("completed", "dry_run_ok") else 1)


if __name__ == "__main__":
    main()
