# R&D Account Excellence platform

Internal DataBeat platform for running account analyses and audits with Claude.

## Contents

- `analyses/`: the analysis methodologies, one folder per analysis, all in a
  common format. Start with `analyses/README.md`.
- `engine/`: runs an analysis through the Claude API: input checks, publishing,
  running, collecting outputs. See `engine/README.md`.
- `examples/demo-fill-rate-check/`: a small test analysis with synthetic data,
  used to test the engine.
- `tools/validate_analysis.py`: checks that an analysis folder follows the format.
- `tools/run_analysis.py`: runs an analysis from the command line.
- `app/`: the web app (catalogue, upload forms, file checks, run history). See `app/README.md`.
- `tests/`: offline tests of the engine and the app with a simulated API.
- `Dockerfile`: packages the app for whichever host is chosen in Step 4.

## Public demo site (temporary)

`docs/index.html` is a standalone version of the platform page, served by
GitHub Pages. It shows the analysis library, the account audit planner and the
methodologies, and runs file checks in the visitor's browser only (files are
never uploaded). It cannot run analyses. Rebuild it after changing analyses or
the page: `python tools/build_preview.py --site`.

**Temporary arrangement:** the site and this repository are public while they
hold no client data and no real methodologies. Before adding real analyses,
client data or an API key, move back to a private repository and a signed-in
setup.

## Setup

```
pip install -r requirements.txt
```

## Status

Draft. Template, engine and web app skeleton are built; live analysis runs wait for API access
(Step 0). See the project progress tracker for the current plan.
