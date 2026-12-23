# Platform web app

The page people use to run analyses, and the API behind it. It uses the
engine in `engine/` for file checks and runs.

## What works now

- Analysis catalogue, built from each analysis's `manifest.yaml`.
- Upload forms generated from each analysis's declared inputs and questions.
- File checks: required files, formats, columns, numbers, dates and date
  range. Uploaded files are deleted straight after the check.
- Knowledge base: each analysis's methodology.
- Run history, with downloads of each run's outputs.
- Account audit page (planned feature, description only).

**Running an analysis** switches on by itself once `ANTHROPIC_API_KEY` is set.
Until then the Run button is disabled and the API answers that it is not connected.

## Run it on your computer

```
pip install -r requirements.txt
python app/run_local.py
```

Then open http://localhost:8000. Sign-in is simulated as dev@databeat.io.

## Preview link

`python tools/build_preview.py` writes `dist/preview.html`: the same page with
the analyses' settings built in, for a shareable preview without the engine.
In the preview, file checks are a lighter version run in the browser (CSV only).

## Sign-in (decided in Step 4)

The app never handles passwords. In production it sits behind a sign-in
gateway that only lets databeat.io Google accounts through, such as Google
Cloud IAP or Cloudflare Access, and reads the signed-in email from the header
the gateway adds (`app/auth.py`). Anyone else gets "Not signed in" or "Only
@databeat.io accounts can use this platform".

Important: the app must only be reachable through that gateway, otherwise the
header could be faked.

## Hosting (decided in Step 4)

`Dockerfile` packages the app as a container that runs on most hosts. Settings
are environment variables:

| Variable | Purpose | Default |
|---|---|---|
| `AUTH_MODE` | `proxy` in production, `dev` on your computer | `proxy` |
| `ALLOWED_DOMAIN` | Email domain allowed in | `databeat.io` |
| `ANTHROPIC_API_KEY` | Switches on analysis runs | not set |
| `SHOW_EXAMPLES` | List the demo analysis | `1` (`0` in the container) |
| `MAX_UPLOAD_MB` | Largest upload per file | `50` |

Run outputs are saved in `runs/`. On a host whose disk is temporary, this moves
to storage chosen in Step 4.
