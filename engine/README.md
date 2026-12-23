# Analysis engine

The engine runs any analysis in `analyses/` through the Claude API. The
platform will call the same code later; for now it runs from the command line.

## What a run does

1. **Checks the inputs** (local, no API): every required file is present, in
   CSV or Excel, with the expected columns, valid numbers and dates, and enough
   days of data. Required context answers are present. Problems stop the run.
2. **Builds the analysis bundle**: the analysis folder without its samples,
   plus the shared rules from `analyses/_shared/`.
3. **Publishes the analysis** to the Claude API as a skill, or as a new version
   if it changed since the last run. Unchanged analyses are not re-uploaded.
4. **Uploads the input files** (set to expire after 24 hours), runs the
   analysis with code execution, and continues automatically if a long run pauses.
5. **Downloads the outputs** (`report.docx`, `findings.json`, `workbook.xlsx`
   where applicable), checks them, deletes the uploaded inputs, and writes
   `run_log.json` with status, token usage and duration.

## Commands

```
pip install -r requirements.txt

# Check inputs and build the bundle only (no API key needed)
python tools/run_analysis.py examples/demo-fill-rate-check --use-samples \
    --context reporting_currency=USD --dry-run

# Full run (needs ANTHROPIC_API_KEY)
export ANTHROPIC_API_KEY=...
python tools/run_analysis.py examples/demo-fill-rate-check --use-samples \
    --context reporting_currency=USD

# A real analysis with real files
python tools/run_analysis.py <analysis-id> \
    --input <input_id>=path/to/file.csv --context <question_id>=<answer>

# Offline test of the whole engine with a simulated API
python tests/test_engine_offline.py
```

Outputs go to `runs/<analysis-id>_<timestamp>/`. That folder is excluded from
Git because it can contain client data.

## First live test (once API access is set up)

1. Set `ANTHROPIC_API_KEY` to a key from the Console organisation linked to the
   Team plan.
2. Run the demo analysis with `--use-samples` (command above).
3. Compare its `report.docx` and `findings.json` with
   `examples/demo-fill-rate-check/samples/notes.md`: the run passes if it
   flags only SSP C with the expected figures.
4. Note the token usage in `run_log.json`. To get a cost estimate in the log,
   fill in `PRICES_PER_MTOK` in `engine/config.py` from Anthropic's pricing page.

## Settings (`engine/config.py`)

- Model for `opus` and `sonnet` in manifests (override with `RND_MODEL_OPUS`,
  `RND_MODEL_SONNET`).
- Maximum tokens per request and continuation limit.
- Input file expiry time.
- Prices for cost estimates.

## Notes for Step 0

- Published analyses are visible to every API key in the same Console
  workspace. Use a workspace dedicated to this platform.
- `state/skill_registry.json` records which skill and version each analysis is
  published as. It is local and excluded from Git; if it is lost, the engine
  finds published analyses by name.
